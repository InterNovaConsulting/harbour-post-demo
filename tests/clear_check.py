# Toasts for every change, messages cleared on role switch and tab change, items that open their target, category wording, phone tagline.
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
E_={'E':'maren.holt@example.com','K':'jonas.pike@client.example.com','A':'ilse.verhoeven@example.com'}
def sign(pg,k):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="%s"]'%E_[k]); pg.wait_for_timeout(80)
def toast_on(pg): return 'show' in (pg.get_attribute('#toast','class') or '')
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1280,'height':900}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(url)
    # error summary item takes the user to the field; cleared on role switch
    pg.click('#send'); pg.wait_for_timeout(150)
    pg.click('#summary li a >> nth=0'); check(pg.evaluate("document.activeElement.id").startswith('f-'),'an error in the summary takes the user to its field')
    sign(pg,'E'); pg.click('#switch-role'); pg.click('#staff-link') if False else None
    pg.click('[data-signin="aoife.bell@example.com"]'); pg.wait_for_timeout(100)
    check(pg.locator('#summary:not(.hidden)').count()==0 and pg.locator('#view-form .fe:not(.hidden):not(:empty)').count()==0,'the error summary is gone after a role switch')
    # approver toasts
    sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(100)
    sign(pg,'K'); pg.click('nav [data-view=client]'); pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>{d.open=true})")
    pg.locator('#client-list [data-ok]').first.click(); pg.wait_for_timeout(100)
    check(toast_on(pg) and 'Approved' in pg.inner_text('#toast'),'Approve shows a toast')
    pg.locator('#client-list [data-ask]').first.click(); pg.fill('#client-list form textarea','Shorter'); pg.click('#client-list form button[type=submit]'); pg.wait_for_timeout(100)
    check(toast_on(pg) and 'Changes requested' in pg.inner_text('#toast'),'Request changes shows a toast')
    check(pg.locator('#client-issue button:has-text("Request changes to the newsletter")').count()==1 and pg.locator('#client-list [data-ask]').count()>=1 and pg.locator('#client-list details.crow:not([open]) [data-ask]').count()==0,'the newsletter action is Request changes to the newsletter, only once at the bottom')
    # no two pills in the editor row
    sign(pg,'E'); check(not toast_on(pg),'a toast clears on role switch'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]')
    check(pg.locator('#issue-body .story-row > summary .chip').evaluate_all("els=>Math.max(...els.map(e=>e.parentElement.querySelectorAll('.chip').length))")==1,'one status pill per row, never Accepted and Approved together')
    check('Select a category' not in pg.inner_text('#issue-body'),'Select a category is not shown as data or a group heading')
    # not a repeat toast
    pg.click('nav [data-view=team]'); pg.check('#frep'); pg.wait_for_timeout(100)
    pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(100)
    pg.click('.story-row[open] [data-mode=notrep]'); pg.fill('.story-row[open] textarea','Different'); pg.click('.story-row[open] [data-noteform] button[type=submit]'); pg.wait_for_timeout(150)
    check(toast_on(pg) and 'not repeats' in pg.inner_text('#toast'),'Not a repeat shows a toast')
    pg.click('[data-tab=declined]'); check(not toast_on(pg),'the toast clears when the list changes')
    # one open row at a time
    pg.click('[data-tab=inbox]'); pg.uncheck('#frep'); pg.wait_for_timeout(100)
    pg.locator('#list .story-row > summary').nth(0).click(); pg.locator('#list .story-row > summary').nth(1).click(); pg.wait_for_timeout(100)
    check(pg.locator('#list .story-row[open]').count()==1,'only one row is open at a time')
    # QA round 2
    sign(pg,'E'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(100)
    pg.locator('#list .story-row[data-ref="HP-202612-0008"] > summary').click(); pg.wait_for_timeout(100)
    pg.evaluate("document.querySelector('.story-row[open] [id^=ds-]').value=''"); pg.click('.story-row[open] [data-accept]'); pg.wait_for_timeout(100)
    pg.select_option('.story-row[open] [id^=ds-]','Events'); pg.wait_for_timeout(100)
    check(pg.input_value('.story-row[open] [id^=ds-]')=='Events' and pg.locator('.story-row[open] p.err').count()==0,'a category chosen after the error is kept and the error goes')
    pg.click('.story-row[open] [data-accept]'); pg.wait_for_timeout(100)
    check(pg.locator('#list .story-row[data-ref="HP-202612-0008"]').count()==0,'Accept works first time once a category is chosen')
    # approver changes are their own status
    sign(pg,'E'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(100)
    check(pg.locator('#needs .tile:has-text("Approver changes") .blk').inner_text().strip()=='1' and 'approver change' in pg.inner_text('#teamsum') and '1 approver changes' not in pg.inner_text('#teamsum'),'approver changes are a separate tile and summary item, with correct grammar')
    pg.select_option('#fs','Approver changes'); pg.wait_for_timeout(100); pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(100)
    row_t=pg.inner_text('.story-row[open]')
    check('Locked while waiting for approval' not in row_t and row_t.count('Shorter')==1,'a held article has no stale locked box and shows the approver note once')
    pg.click('.story-row[open] [data-sendback]'); pg.wait_for_timeout(100)
    check(pg.locator('.story-row[open] textarea').count()==1,'Send back to approver with no edit asks what changed')
    pg.click('.story-row[open] form button[type=submit]'); pg.wait_for_timeout(100)
    check('Enter what you changed.' in pg.inner_text('.story-row[open]'),'an empty reply is refused with Enter what you changed.')
    # edit panels carry every field
    sign(pg,'A'); pg.click('nav [data-view=admin]'); pg.evaluate("document.querySelectorAll('#a-body details.igroup').forEach(d=>d.open=true)"); pg.click('#a-body [data-edit^="issues:"] >> nth=0'); pg.wait_for_timeout(150)
    check(pg.locator('#a-body #ei-name').count()==1,'Maintain newsletters Edit includes the name')
    pg.click('[data-usersub]:visible'); pg.click('#u-body [data-uedit] >> nth=1'); pg.wait_for_timeout(150)
    check(pg.locator('#ue-name').count()==1 and pg.locator('#ue-email').count()==1 and pg.locator('#f-urole input[data-urole]').count()>=1,'Maintain users Edit includes name, email and roles')
    n_rows=pg.locator('#u-body tbody > tr:not(.panelrow)').count()
    check(pg.locator('#u-body [data-uedit]').count()>=n_rows-1,'every Maintain users row has Edit')
    pg.click('[data-at=issues]') if pg.locator('[data-at=issues]').count() else None
    # Demo tools start at the real date
    real=pg.evaluate("(()=>{const d=new Date();return d.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})})()")
    pg2=b.new_page(viewport={'width':1280,'height':900}); pg2.goto(url.split('?')[0]); v=pg2.input_value('#today')
    check(v==real.replace('Sept','Sep'),'Pretend today starts at the real date %s %s'%(v,real))
    # phone
    ph=b.new_page(viewport={'width':390,'height':844}); ph.goto(url)
    r=ph.evaluate("(()=>{const t=document.querySelector('.tagline'),rg=document.createRange();rg.selectNodeContents(t);return [rg.getBoundingClientRect().right,innerWidth,t.getBoundingClientRect().height]})()")
    check(r[0]<=r[1]-20 and r[2]<30,'phone tagline keeps 20px on the right and does not wrap %s'%r)
    check(not errs,'no page errors %s'%errs[:2])
print('FAILS:',fails); raise SystemExit(1 if fails else 0)
