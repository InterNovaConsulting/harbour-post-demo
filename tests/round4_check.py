# QA round 4: future publish date stays Upcoming, field errors sit under their fields and the summary links to them, article refs follow the sent date, Expand all, Declined year filter.
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
E_={'E':'maren.holt@example.com','K':'jonas.pike@client.example.com','A':'ilse.verhoeven@example.com','W':'aoife.bell@example.com'}
def sign(pg,k):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="%s"]'%E_[k]); pg.wait_for_timeout(80)
def under(pg,fid,txt,name):
    ok=pg.evaluate("([i,t])=>{const f=document.getElementById(i),p=document.querySelector('p.err[data-for=\"'+i+'\"]');return !!f&&!!p&&p.textContent===t&&f.getAttribute('aria-invalid')==='true'&&(f.nextElementSibling===p||(f.closest('fieldset,div')&&f.closest('fieldset,div').contains(p)))}",[fid,txt])
    check(ok,'%s: %r sits under %s with the field marked'%(name,txt,fid))
    check(pg.evaluate("(i)=>{const a=document.querySelector('.summary a[data-errgo=\"'+i+'\"]');return !!a}",fid),'%s: the summary links to %s'%(name,fid))
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,vp in [('desktop',{'width':1280,'height':900}),('phone',{'width':390,'height':844})]:
        pg=b.new_page(viewport=vp); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(url+'?today=2026-12-12')
        # 1 a future publish date keeps the newsletter under Upcoming
        pg.evaluate("(()=>{const D=window.__demo.getData();const i=D.issues.find(x=>x.id==='jan-2027');i.state='Approved';i.approvedOn='2026-12-11T10:00:00Z';i.publishDate='2026-12-12'})()")
        sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(100)
        pg.click('[data-publish]'); pg.fill('#pub-date','2 Jan 2027'); pg.click('[data-pubgo]'); pg.wait_for_timeout(120)
        pg.click('[data-ntab=up]'); pg.wait_for_timeout(100); t=pg.inner_text('#issue-body')
        check('January 2027' in t and 'Approved' in t and 'Publish 2 Jan 2027' in t,'%s: a future publish date keeps the newsletter under Upcoming as Approved %r'%(name,t[:200]))
        pg.click('[data-ntab=pub]'); pg.wait_for_timeout(100)
        check('January 2027' not in pg.inner_text('#issue-body'),'%s: it is not under Past'%name)
        # 3 checks: longest above the shortest
        sign(pg,'A'); pg.click('nav [data-view=admin]'); pg.click('[data-at=checks]'); pg.click('[data-chkedit="Article length"]'); pg.fill('#s-minw','500'); pg.fill('#s-maxw','100'); pg.click('#f-chk button[type=submit]'); pg.wait_for_timeout(100)
        under(pg,'s-maxw','Enter a longest length above the shortest.',name)
        check(pg.locator('#a-body table').count()==1,'%s: Maintain checks is a table'%name)
        # 4 invite roles
        pg.click('#view-admin [data-usersub]'); pg.click('[data-add=invite]'); pg.fill('#u-name','Test Person'); pg.fill('#u-email','test.person@example.com'); pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(100)
        check(pg.locator('#f-invite p.err[data-for=u-roles]').count()==1 and pg.locator('#f-invite .summary a[data-errgo=u-roles]').count()==1,'%s: the roles error is under Roles and linked'%name)
        pg.click('#f-invite .summary a[data-errgo=u-roles]'); check(pg.evaluate("document.activeElement.id")=='u-roles','%s: the link goes to Roles'%name)
        # 2 contributor page word count
        sign(pg,'E'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(100)
        pg.evaluate("(()=>{const s=window.__demo.getSubs().find(x=>x.ref.endsWith('0003'));s.status='Changes requested';s.writerNote='Please shorten'})()")
        pg.evaluate("window.location.hash='#team'"); pg.click('nav [data-view=newsletters]'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(100)
        pg.select_option('#fs','Changes requested'); row=pg.locator('#list .story-row',has_text='Changes requested').first
        if row.count():
            row.locator('summary').first.click(); pg.click('[data-writer]'); pg.wait_for_timeout(100)
            pg.fill('#w-story','Too short.'); pg.fill('#w-note','Shortened'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(100)
            check(pg.locator('#f-writer p.err[data-for=w-story]').count()==1 and pg.locator('#f-writer .summary a[data-errgo=w-story]').count()==1,'%s: the word count error sits under Your article and the summary links to it'%name)
        else: check(False,'%s: no Changes requested article to test the contributor page'%name)
        # 5 refs follow the sent date
        refs=pg.evaluate("window.__demo.getSubs().map(s=>[s.ref,s.submitted])")
        check(all(r[0].startswith('HP-'+r[1][:4]+r[1][5:7]+'-') for r in refs),'%s: article numbers use the sent year and month'%name)
        # 8 Expand all
        sign(pg,'A'); pg.click('nav [data-view=admin]'); pg.locator('[data-at=issues]:visible').first.click(); pg.wait_for_timeout(100)
        check(pg.locator('#a-body .expandrow').count()==1,'%s: Expand all on Maintain newsletters'%name)
        pg.click('#a-body .expandrow button'); pg.wait_for_timeout(80)
        check(pg.locator('#a-body details.igroup:not([open])').count()==0 and pg.inner_text('#a-body .expandrow')=='Collapse all','%s: Expand all opens every section and the link becomes Collapse all'%name)
        sign(pg,'E')
        # 20 Declined year filter
        pg.click('nav [data-view=team]'); pg.click('[data-tab=declined]'); pg.wait_for_timeout(100)
        check(pg.locator('#declined-list #yfa-dec').count()==1,'%s: Declined has a year filter'%name)
        check(not errs,'%s: no page errors %s'%(name,errs)); pg.close()
    b.close()
print('FAILS:',fails); raise SystemExit(1 if fails else 0)
