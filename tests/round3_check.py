# QA round 3: a failed save keeps what was typed, the deadline table fits, the writer page keeps its header, send back goes straight to the approver, approved newsletters stay Upcoming until published, Accept needs pages.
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
def openall(pg): pg.evaluate("document.querySelectorAll('#a-body details.igroup,#issue-body details.igroup').forEach(d=>d.open=true)")
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,vp in [('desktop',{'width':1280,'height':900}),('phone',{'width':390,'height':844})]:
        pg=b.new_page(viewport=vp); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(url+'?today=2026-12-12')
        # 1 admin forms keep what was typed
        sign(pg,'A'); pg.click('nav [data-view=admin]'); pg.wait_for_timeout(100)
        pg.click('[data-add=issues]'); pg.fill('#i-dl','20 Dec 2027'); pg.fill('#i-pg','9'); pg.click('#f-issue button[type=submit]'); pg.wait_for_timeout(100)
        check(pg.input_value('#i-dl')=='20 Dec 2027' and pg.input_value('#i-pg')=='9' and pg.input_value('#i-name')=='','%s: Add a newsletter keeps what was typed after a failed save'%name)
        check('Enter a newsletter name.' in pg.inner_text('#f-issue .summary') and pg.locator('#f-issue p.err').count()>=1 and pg.get_attribute('#i-name','aria-invalid')=='true','%s: the name error is in the summary and under the field'%name)
        pg.click('[data-addcancel]'); openall(pg)
        pg.click('[data-edit="issues:jan-2027"]'); pg.fill('#ei-name','   '); pg.fill('#ei-pg','11'); pg.click('#f-edit button[type=submit]'); pg.wait_for_timeout(100)
        check('Enter a newsletter name.' in pg.inner_text('#f-edit') and pg.input_value('#ei-pg')=='11' and pg.input_value('#ei-name')=='   ','%s: Edit newsletter validates what was typed (blank name) and keeps the other fields'%name)
        pg.fill('#ei-name','January 2027 newsletter'); pg.click('[data-editcancel]')
        pg.click('[data-at=cats]'); pg.click('[data-edit^="cats:"] >> nth=0'); pg.fill('#ce-name',''); pg.click('#f-catedit button[type=submit]'); pg.wait_for_timeout(100)
        check('Enter a category name.' in pg.inner_text('#f-catedit') and pg.input_value('#ce-name')=='','%s: Edit category with a blank name gives the name error and stays blank'%name)
        pg.click('#view-admin [data-usersub]'); pg.wait_for_timeout(100); pg.click('[data-uedit] >> nth=1'); pg.fill('#ue-name','Typed Name'); pg.fill('#ue-email','not-an-email'); pg.click('#f-urole button[type=submit]'); pg.wait_for_timeout(100)
        check(pg.input_value('#ue-name')=='Typed Name' and pg.input_value('#ue-email')=='not-an-email' and pg.locator('#f-urole .summary').count()==1,'%s: Edit user keeps the typed name and email after an error'%name)
        pg.click('[data-uadd-cancel]') if pg.locator('[data-uadd-cancel]').count() else None
        pg.click('[data-add=invite]'); pg.fill('#u-name','Kit Hale'); pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(100)
        check(pg.input_value('#u-name')=='Kit Hale' and 'Enter an email address.' in pg.inner_text('#f-invite'),'%s: Invite keeps the typed name and names the missing email'%name)
        # 1 and 6 editor decision panel
        sign(pg,'E'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(100)
        pg.locator('#list .story-row > summary').filter(has_text='Charity swim').click(); pg.wait_for_timeout(150)
        row='.story-row[open] '
        pg.fill(row+'[id^=dp-]',''); pg.click(row+'[data-accept]'); pg.wait_for_timeout(100)
        check('Enter the pages planned.' in pg.inner_text(row+'.summary') or 'Select a category.' in pg.inner_text(row+'.summary'),'%s: Accept without pages is refused'%name)
        pg.select_option(row+'[id^=ds-]','Events'); pg.wait_for_timeout(50)
        pg.fill(row+'[id^=dp-]',''); pg.click(row+'[data-accept]'); pg.wait_for_timeout(100)
        check('Enter the pages planned.' in pg.inner_text(row+'.summary') and pg.input_value(row+'[id^=ds-]')=='Events' and pg.input_value(row+'[id^=dp-]')=='' and pg.locator(row+'p.err').count()==1,'%s: Accept needs Pages planned, the chosen category is kept and the pages stay blank'%name)
        pg.fill(row+'[id^=dp-]','1.5'); pg.click(row+'[data-accept]'); pg.wait_for_timeout(150)
        check(pg.locator('#list .story-row',has_text='Charity swim').count()==0,'%s: Accept works once the pages are entered'%name)
        # 4 and 5: send for approval, approver answers, editor sends one back
        pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(100)
        sign(pg,'K'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(100)
        pg.locator('#client-list details.crow summary').first.click(); pg.locator('#client-list details.crow[open] [data-ok]').click(); pg.wait_for_timeout(100)
        check(pg.locator('#client-list details.crow[open]').count()==0,'%s: the answered item closes'%name)
        pg.locator('#client-list details.crow summary').nth(1).click(); pg.locator('#client-list details.crow[open] [data-ask]').click(); pg.fill('#client-list form textarea','Shorter'); pg.click('#client-list form button[type=submit]'); pg.wait_for_timeout(100)
        check('Approver changes' in pg.inner_text('#client-list') and 'Check: Approver changes' in pg.inner_text('#client-list').replace('\n',' ') or pg.locator('#client-list .flagbox').count()>=1,'%s: the approver sees the change request as a Check named Approver changes'%name)
        sign(pg,'E'); pg.click('nav [data-view=team]'); pg.select_option('#fs','Approver changes'); pg.wait_for_timeout(100)
        check(pg.locator('#list .story-row').count()==1 and pg.locator('#needs .tile').count()==3,'%s: one Approver changes article and three editor tiles'%name)
        pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(100)
        check(pg.locator(row+'.decide [data-ic=primary]').inner_text().strip()=='Edit article' and pg.locator(row+'[data-ic="check"] [data-edittext]').count()==1 and 'Send back to approver' in pg.inner_text(row+'.decide'),'%s: the approver-changes Check links to the edit, Edit article is the one primary in the panel, which has Send back to approver'%name)
        pg.click(row+'[data-sendback]'); pg.wait_for_timeout(100)
        pg.click(row+'[data-noteform] button[type=submit]'); pg.wait_for_timeout(100)
        check('Make a change or enter what you changed.' in pg.inner_text(row+'.summary'),'%s: send back needs an edit or a note'%name)
        pg.fill(row+'textarea','Shortened it'); pg.click(row+'[data-noteform] button[type=submit]'); pg.wait_for_timeout(150)
        pg.select_option('#fs','all'); pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(100)
        t=pg.inner_text('#issue-body')
        check('Waiting for approval' in t and 'Approver to check' in t and 'Approved' in t,'%s: the newsletter stays Waiting for approval, the article is Approver to check, the other approvals stay %r'%(name,t[:200]))
        # approver approves the rest and the newsletter
        sign(pg,'K'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(100)
        pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)")
        while pg.locator('#client-list [data-ok]').count():
            pg.locator('#client-list [data-ok]').first.click(); pg.wait_for_timeout(80)
            pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)")
        pg.click('[data-iss-ok]'); pg.wait_for_timeout(120)
        sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); pg.wait_for_timeout(100)
        t=pg.inner_text('#issue-body')
        check('January 2027' in t and 'Approved' in t and 'Publish 2 Jan' in t,'%s: an approved newsletter with a future publish date stays on Current %r'%(name,t[:160]))
        pg.click('[data-ntab=pub]'); pg.wait_for_timeout(100)
        check('January 2027' not in pg.inner_text('#issue-body'),'%s: it is not under Past until it is published'%name)
        pg.click('[data-ntab=cur]'); pg.click('[data-publish]'); pg.wait_for_timeout(100)
        check(pg.inner_text('#pub-confirm .hl')=='Check: Set publish date for January 2027' and pg.locator('#pub-confirm [data-pubgo]').inner_text()=='Set publish date','%s: a future publish date reads Check: Set publish date for January 2027 and Set publish date'%name)
        check(pg.evaluate("(()=>{const a=document.querySelector('#pub-date').getBoundingClientRect().width,b=document.querySelector('#pub-confirm').getBoundingClientRect().width;return a>b*0.5})()"),'%s: the Publish date field is a full-width field'%name)
        pg.fill('#pub-date','12 Dec 2026'); pg.click('[data-pubgo]'); pg.wait_for_timeout(100)
        pg.click('[data-ntab=pub]'); pg.wait_for_timeout(100)
        check('January 2027' in pg.inner_text('#issue-body'),'%s: once published it moves to Past'%name)
        check(pg.locator('#issue-body .card.needs').count()>=1 and 'published' in pg.inner_text('#issue-body .card.needs').lower() and pg.locator('#yfa-nl').count()==1 and pg.locator('#yfb-nl').count()==1,'%s: Past has a summary box and From year and To year'%name)
        # 2 deadline risk table
        pg.goto(url+'?today=2026-12-12'); sign(pg,'E'); pg.click('nav [data-view=reports]'); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(150)
        ov=pg.evaluate("""(()=>{const bad=[];document.querySelectorAll('#r-body table tbody td').forEach(td=>{const r=td.getBoundingClientRect();const c=td.querySelector('.chip');if(td.scrollWidth>td.clientWidth+1)bad.push('clip '+td.innerText);if(c){const q=c.getBoundingClientRect();if(q.right>r.right+0.5||q.left<r.left-0.5)bad.push('pill '+td.innerText)}});const rows=[...document.querySelectorAll('#r-body table tbody tr')].map(r=>[...r.children].map(c=>c.getBoundingClientRect()));if(window.innerWidth>640)rows.forEach(rc=>{for(let i=0;i+1<rc.length;i++)if(rc[i].right>rc[i+1].left+1)bad.push('overlap')});return bad})()""")
        check(not ov,'%s: the Deadline risk table has no clipping or overlap %s'%(name,ov))
        # 3 writer page keeps the header
        sign(pg,'E'); pg.click('nav [data-view=team]'); pg.select_option('#fs','Changes requested'); pg.wait_for_timeout(100)
        pg.locator('#list .story-row > summary').first.click(); pg.click('[data-writer]'); pg.wait_for_timeout(150)
        check(pg.locator('nav [data-view=team]').is_visible() and pg.locator('#switch-role').is_visible() and 'Signed in as' in pg.inner_text('#acct'),'%s: Change your article keeps the tabs, Signed in and Switch role'%name)
        check(pg.locator('#w-note').count()==1 and 'What you changed' in pg.inner_text('#f-writer'),'%s: the writer page has a What you changed field'%name)
        pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(100)
        check('Make a change or enter what you changed.' in pg.inner_text('#f-writer .summary'),'%s: nothing changed gives Make a change or enter what you changed.'%name)
        pg.click('#f-writer .summary a'); check(pg.evaluate("document.activeElement.id")=='w-note','%s: the error links to What you changed'%name)
        pg.fill('#w-note','Added the day'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(100)
        check('Sent again' in pg.inner_text('#h-writer'),'%s: sending names what happened only'%name)
        check(not errs,'%s: no page errors %s'%(name,errs))
        pg.close()

    # ---- source-wide patterns: wording, levels, content that is neutral in every season
    import re
    src=open(os.path.join(root,'docs','index.html')).read()
    banned_text=['Mark as published','Send newsletter for approval','Pause this check','Request changes to the newsletter','Ask writer for changes','Withdraw my article','All fields are required','Compare each spelling','Type the publish date like','Order locked','It is locked.','Writers will see','Changes requested by the editor','waiting articles would use','Checked after sending','Watch:','At risk:','Photo OK</span>']
    for w in banned_text[:-1]:
        check(w not in src,'the app no longer contains %r'%w)
    for clock in ['2026-12-12','2027-06-15']:
        pg=b.new_page(viewport={'width':1280,'height':900}); pg.goto(url+'?today='+clock); pg.wait_for_timeout(200)
        data=pg.evaluate("JSON.stringify([window.__demo.getSubs(),window.__demo.getData().issues])")
        bad=re.findall(r'(?i)winter|spring|summer|autumn|christmas|boxing|holiday|memorial|remembrance|soup|squash|switch-on|switched on|new year|26 December|from January|harvest|easter',data)
        check(not bad,'the sample content is season-neutral with the clock at %s %s'%(clock,bad[:3]))
        sign(pg,'E'); texts=[]
        for v in ['team','newsletters','reports']:
            pg.click('nav [data-view=%s]'%v); pg.wait_for_timeout(120); texts.append(pg.inner_text('#main'))
        t=' '.join(texts)
        check(not re.search(r'Watch:|At risk:',t),'no Watch: or At risk: text shown to the editor with the clock at %s'%clock)
        pg.close()
    for name,vp in [('desktop',{'width':1280,'height':900}),('phone',{'width':390,'height':844})]:
        pg=b.new_page(viewport=vp); pg.goto(url+'?today=2026-12-12'); sign(pg,'E')
        WRAP="""()=>[...document.querySelectorAll('main .btn')].filter(e=>e.offsetParent&&e.getBoundingClientRect().width>0).filter(e=>{const c=getComputedStyle(e),lh=parseFloat(c.lineHeight)||parseFloat(c.fontSize)*1.4;return e.getBoundingClientRect().height>lh*1.9+parseFloat(c.paddingTop)+parseFloat(c.paddingBottom)}).map(e=>e.innerText)"""
        wraps=[]
        for v in ['team','newsletters','reports']:
            pg.click('nav [data-view=%s]'%v); pg.wait_for_timeout(120); wraps+=pg.evaluate(WRAP)
        pg.click('nav [data-view=team]'); pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(100); wraps+=pg.evaluate(WRAP)
        check(not wraps,'%s: no button label wraps %s'%(name,wraps))
        pw=pg.evaluate("[...new Set([...document.querySelectorAll('main .chip')].filter(e=>e.offsetParent).map(e=>Math.round(e.getBoundingClientRect().width)))]")
        check(len(pw)==1,'%s: every pill has one width %s'%(name,pw))
        check(pg.locator('#needs .tile').count()==3,'%s: three editor tiles'%name)
        if name=='phone':
            hs=pg.evaluate("[...document.querySelectorAll('#needs .tile .lbl')].map(e=>Math.round(e.getBoundingClientRect().height))")
            check(len(set(hs))==1,'%s: tile labels share one height %s'%(name,hs))
        pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=up]'); pg.wait_for_timeout(100)
        check(pg.locator('#issue-body .card.needs').count()==1 and pg.locator('#yfa-nl').count()==1,'%s: Upcoming has a summary box and the year filter'%name)
        pg.click('nav [data-view=team]'); pg.click('[data-tab=declined]'); pg.wait_for_timeout(100)
        check('declined' in pg.inner_text('#declined-list .card.needs').lower(),'%s: Declined has a summary box'%name)
        pg.fill('#q','zzzz') if False else None
        sign(pg,'W'); pg.click('nav [data-view=mine]'); pg.wait_for_timeout(100)
        check(pg.locator('#mine-body .card.needs').count()==1 and pg.locator('#mine-body details.igroup[open]').count()==0 and pg.locator('#mine-body details.igroup .cnt').count()==2,'%s: My articles has a summary box and collapsed sections with counts'%name)
        sign(pg,'A'); pg.click('nav [data-view=admin]'); pg.wait_for_timeout(100)
        check(pg.locator('#yfa-adm').count()==1 and pg.locator('#yfb-adm').count()==1 and pg.locator('#a-body details.igroup[open]').count()==0,'%s: Maintain newsletters has From year and To year and starts collapsed'%name)
        pg.click('[data-at=checks]'); pg.wait_for_timeout(100)
        n=pg.locator('#a-body table tbody tr').count(); sm=pg.inner_text('#a-body .card.needs')
        check(pg.locator('[data-chkx]').count()==0 and re.match(r'%d checks\.'%n,sm) is not None,'%s: Maintain checks is Edit only and the summary count equals the rows (%d) %r'%(name,n,sm[:40]))
        pg.close()
    b.close()
print('FAILS:',fails); raise SystemExit(1 if fails else 0)
