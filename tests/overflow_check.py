# Opens every story detail and every view at 1280, 1024 and 390. Fails if any pill, flag, badge or note is wider than its box,
# or if any element sticks out of its card. Run: python3 tests/overflow_check.py
import os,sys
from playwright.sync_api import sync_playwright
url='file://'+os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs','index.html'))+'?today=2026-12-12'
SCAN='''()=>{const bad=[];
 const boxes=document.querySelectorAll('.chip,.pill,.flag-s,.notebox,.tab,.btn,.ph-icon,.pillgap,.kpi .blk,.errbox,.summary');
 boxes.forEach(e=>{if(!e.offsetParent)return;if(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline')bad.push('text wider than box: '+e.className+' '+(e.textContent||'').trim().slice(0,40))});
 document.querySelectorAll('.card,.story-row,.inner,.notebox,article,details.photo,.sec').forEach(c=>{if(!c.offsetParent)return;const cr=c.getBoundingClientRect();
  c.querySelectorAll('*').forEach(e=>{if(!e.offsetParent||e.closest('select,.vh,.sr'))return;const r=e.getBoundingClientRect();if(r.width&&r.right>cr.right+1&&getComputedStyle(c).overflow==='visible'&&r.left<cr.right)bad.push('sticks out of '+(c.className||c.tagName)+': '+e.tagName+'.'+e.className+' '+(e.textContent||'').trim().slice(0,30))})});
 if(document.documentElement.scrollWidth>window.innerWidth+1)bad.push('page scrolls sideways');
 return [...new Set(bad)].slice(0,8)}'''
fails=[]
NAMES={'Ilse Verhoeven':'ilse.verhoeven@example.com','Maren Holt':'maren.holt@example.com','Jonas Pike':'jonas.pike@client.example.com','Priya Nair':'priya.nair@example.com','Noor Haddad':'noor.haddad@example.com'}
def sign(pg,who):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="'+(NAMES[who])+'"]')

with sync_playwright() as p:
    b=p.chromium.launch(args=['--lang=en-GB'])
    for w in (1280,1024,390):
        pg=b.new_page(viewport={'width':w,'height':900},locale='en-GB'); pg.goto(url); pg.wait_for_timeout(300)
        r=pg.evaluate(SCAN)
        if r: fails.append((w,'form signed out',r))
        pg.goto(url+'#team'); pg.reload(); pg.wait_for_timeout(100); r=pg.evaluate(SCAN)
        if r: fails.append((w,'no access',r))
        pg.click('#staff-link'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'sign in',r))
        sign(pg,'Ilse Verhoeven'); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'users and access',r))
        pg.click('[data-uedit="maren.holt@example.com"]'); pg.click('[data-uremove="maren.holt@example.com"]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'users remove confirm',r))
        pg.click('[data-uremove-no]'); pg.click('[data-add=invite]'); pg.fill('#u-email','bad'); pg.click('#f-invite button[type=submit]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'users invite errors',r))
        pg.click('[data-add=invite]'); pg.click('[data-uedit="maren.holt@example.com"]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'users edit panel open',r))
        sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(200)
        r=pg.evaluate(SCAN)
        if r: fails.append((w,'client',r))
        sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(200)
        pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)"); pg.wait_for_timeout(60); pg.locator('#client-list [data-ask]').first.click(); pg.click('#client-list form button[type=submit]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver ask form with error',r))
        pg.fill('#client-list form textarea','Please shorten the first paragraph and check the spelling of every name in the second photo caption.'); pg.click('#client-list form button[type=submit]'); pg.locator('#client-list [data-ok]').first.click(); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver after answers',r))
        sign(pg,'Noor Haddad')
        pg.click('nav [data-view=team]')
        def scan_rows(label):
            refs=pg.evaluate("[...document.querySelectorAll('.story-row')].filter(r=>r.offsetParent).map(r=>r.dataset.ref)")
            for ref in refs:
                pg.evaluate("r=>{document.querySelectorAll('.story-row').forEach(x=>x.open=false);const d=document.querySelector('.story-row[data-ref=\"'+r+'\"]');d.open=true}",ref)
                pg.wait_for_timeout(60)
                for mode in ([None,'changes','decline'] if pg.locator('.story-row[open] [data-mode=changes]').count() else [None]):
                    if mode:
                        pg.click('.story-row[open] [data-mode=%s]'%mode); pg.click('.story-row[open] form button[type=submit]'); pg.wait_for_timeout(40)
                    r=pg.evaluate(SCAN)
                    if r: fails.append((w,label+' '+ref+' '+str(mode),r))
                    if mode:
                        pg.click('.story-row[open] [data-cancel-note]')
        r=pg.evaluate(SCAN)
        if r: fails.append((w,'team',r))
        scan_rows('inbox')
        pg.click('[data-tab=declined]'); scan_rows('declined')
        pg.click('nav [data-view=newsletters]')
        for iss in ['dec-2026','jan-2027','feb-2027']:
            t={'dec-2026':'pub','jan-2027':'cur','feb-2027':'up'}[iss]; pg.click('[data-ntab=%s]'%t)
            if t!='cur': r=pg.evaluate(SCAN); fails.extend([(w,'newsletter list '+t,r)] if r else []); pg.click('[data-nopen=%s]'%iss)
            r=pg.evaluate(SCAN)
            if r: fails.append((w,'newsletter '+iss,r))
            pg.click('[data-prev=%s]'%iss); pg.wait_for_timeout(60); r=pg.evaluate(SCAN)
            if r: fails.append((w,'newsletter preview '+iss,r))
            pg.click('[data-prev=%s]'%iss)
            scan_rows('board '+iss)
        pg.click('[data-ntab=cur]'); (pg.click('[data-sendiss]') if pg.locator('[data-sendiss]').count() else None); r=pg.evaluate(SCAN)
        if r: fails.append((w,'newsletter sent for approval',r))
        sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(100)
        pg.click('#np-details summary'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver newsletter approval with preview',r))
        pg.click('[data-iss-ask]'); pg.click('#f-issue-ask button[type=submit]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver newsletter change with error',r))
        pg.fill('#ia-text','Please move the crossing article to the front and check the spelling of every name.'); pg.click('#f-issue-ask button[type=submit]')
        sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'newsletter with approver change note',r))
        pg.click('.grip'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'board with move menu open',r))
        pg.keyboard.press('Escape')
        pg.click('[data-sendiss]'); sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver newsletter with approval disabled',r))
        for _ in range(8):
            if pg.locator('#client-list [data-ok]:not([disabled])').count()==0: break
            pg.evaluate("document.querySelector('#client-list [data-ok]:not([disabled])').closest('details').open=true"); pg.locator('#client-list [data-ok]:not([disabled])').first.click()
        for _ in range(4):
            if pg.locator('#client-list [data-undo]:not([disabled])').count()==0: break
            pg.evaluate("document.querySelector('#client-list [data-undo]:not([disabled])').closest('details').open=true"); pg.locator('#client-list [data-undo]:not([disabled])').first.click()
            pg.evaluate("document.querySelector('#client-list [data-ok]:not([disabled])').closest('details').open=true"); pg.locator('#client-list [data-ok]:not([disabled])').first.click()
        (pg.click('[data-iss-ok]') if pg.locator('[data-iss-ok]:not([disabled])').count() else None); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver newsletter approved',r))
        sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=up]'); r=pg.evaluate(SCAN); pg.click('[data-nopen=jan-2027]'); r=r or pg.evaluate(SCAN)
        if r: fails.append((w,'newsletter approved and locked',r))
        pg.click('[data-publish]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'publish confirm',r))
        pg.click('[data-pubgo]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'newsletter published',r))
        sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.click('#pub-list summary'); pg.locator('#pub-list [data-openpub]').first.click(); r=pg.evaluate(SCAN)
        if r: fails.append((w,'approver published list open',r))
        sign(pg,'Maren Holt')
        pg.click('nav [data-view=team]'); pg.click('[data-tab=inbox]'); pg.select_option('#fs','Changes requested'); opn=pg.evaluate("document.querySelector('[data-writer]')")
        pg.evaluate("document.querySelector('.story-row[data-ref=\"HP-202612-0011\"]').open=true"); pg.click('[data-writer]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'writer page',r))
        pg.evaluate("location.hash='#team'"); pg.wait_for_timeout(150)
        sign(pg,'Noor Haddad')
        for v in ['reports','admin']:
            pg.click('nav [data-view=%s]'%v)
            tabs=pg.evaluate("[...document.querySelectorAll('#view-%s .tabs .tab')].map(b=>b.dataset.rt||b.dataset.at)"%v)
            for t in tabs:
                pg.click('#view-%s [data-%s=%s]'%(v,'rt' if v=='reports' else 'at',t)); pg.wait_for_timeout(60)
                pg.evaluate("document.querySelector('#checks-box')&&(document.querySelector('#checks-box').open=true)")
                r=pg.evaluate(SCAN)
                if r: fails.append((w,v+' '+t,r))
                if v=='admin' and t!='checks':
                    pg.click('#view-admin [data-add]'); r=pg.evaluate(SCAN)
                    if r: fails.append((w,'admin '+t+' add form open',r))
                    pg.click('#view-admin [data-addcancel]'); pg.click('#view-admin [data-edit]'); r=pg.evaluate(SCAN)
                    if r: fails.append((w,'admin '+t+' edit panel open',r))
        pg.close()
    b.close()
for f in fails: print('FAIL',f)
print('overflow check:','FAILED' if fails else 'all passed')
sys.exit(1 if fails else 0)
