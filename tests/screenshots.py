# Retakes all 12 screenshots, each from a freshly loaded page (seed data only). Run: python3 tests/screenshots.py
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
out=os.path.join(root,'screenshots')
def tool(pg,k):
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]'%k); pg.evaluate("document.querySelector('#demo-tools').open=false")
def wait(pg,n): pg.wait_for_function("n=>document.querySelectorAll('.photo').length==n&&[...document.querySelectorAll('.photo')].every(p=>p.querySelector('.sttl'))",arg=n)
NAMES={'Aoife Bell (contributor)':'aoife.bell@example.com','Ilse Verhoeven':'ilse.verhoeven@example.com','Maren Holt':'maren.holt@example.com','Jonas Pike':'jonas.pike@client.example.com','Priya Nair':'priya.nair@example.com','Noor Haddad':'noor.haddad@example.com'}
def sign(pg,name):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="'+(NAMES[name])+'"]'); pg.wait_for_timeout(150)
def fresh(b,vw,vh,who=None):
    pg=b.new_page(viewport={'width':vw,'height':vh},locale='en-GB'); pg.goto(url); pg.wait_for_timeout(300)
    if who: sign(pg,who)
    return pg
def snap(pg,name):
    pg.evaluate("document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0); pg.screenshot(path=os.path.join(out,name),full_page=True); pg.close()
import glob
for f in glob.glob(os.path.join(out,'*.png')): os.remove(f)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--lang=en-GB'])
    for tag,vw,vh in [('desktop',1280,900),('phone',390,844)]:
        snap(fresh(b,vw,vh),tag+'-form-empty.png')
        pg=fresh(b,vw,vh)
        for k,n in [('sharp',1),('blur',2),('tiny',3)]: tool(pg,k); wait(pg,n)
        import os as _o; _o.makedirs('/tmp/hp-files',exist_ok=True); open('/tmp/hp-files/IMG_4032.heic','wb').write(b'\x00\x00\x00\x18ftypheic'+b'\0'*20); pg.set_input_files('#f-file','/tmp/hp-files/IMG_4032.heic'); wait(pg,4)
        pg.evaluate("document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0); pg.screenshot(path=os.path.join(out,tag+'-form-photos-added.png'),full_page=True)
        pg.click('#send'); pg.wait_for_timeout(300)
        snap(pg,tag+'-form-errors.png')
        pg=fresh(b,vw,vh)
        pg.fill('#f-name','Tomasz Wren'); pg.fill('#f-email','tomasz.wren@example.com'); pg.fill('#f-title','Quay railings repainted'); pg.fill('#f-story','Volunteers repainted the quay railings on a sunny weekend. About thirty neighbours turned up on Saturday morning with brushes, ladders and flasks of tea. By lunchtime the whole eastern stretch was finished, and the harbour master thanked everyone. A second session is planned for the western railings in the spring.')
        tool(pg,'sharp'); wait(pg,1)
        d=pg.locator('.photo').first
        if d.get_attribute('open') is None: d.locator('summary').click()
        d.locator('input[data-cap]').fill('Volunteers painting the railings'); d.locator('input[data-cr]').fill('Tomasz Wren'); d.locator('input[data-people][value=agreed]').check(); d.locator('input[data-nm]').fill('Tomasz Wren, Ravi Shah'); pg.check('#f-reread')
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#f-story').scrollTop=0;document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0)
        pg.screenshot(path=os.path.join(out,tag+'-form-ready.png'),full_page=True)
        pg.click('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(300)
        snap(pg,tag+'-thanks.png')
        E='Maren Holt'; A='Ilse Verhoeven'; C='Jonas Pike'
        def copen(pg):
            pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)"); pg.wait_for_timeout(80)
        def approve_all(pg):
            copen(pg)
            for _ in range(8):
                if pg.locator('#client-list [data-ok]:not([disabled])').count()==0: break
                pg.locator('#client-list [data-ok]:not([disabled])').first.click()
        def lock_jan(pg):
            pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,C); approve_all(pg); pg.click('[data-iss-ok]'); sign(pg,E); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]')
        def sent_client():
            pg=fresh(b,vw,vh,E); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,C); pg.click('nav [data-view=client]'); pg.wait_for_timeout(200); return pg
        def team(who=E):
            pg=fresh(b,vw,vh,who); pg.click('nav [data-view=team]'); pg.wait_for_timeout(200); return pg
        def op(pg,ref,scope='#list'):
            if scope=='#list' and pg.locator('#list .story-row[data-ref="%s"]'%ref).count()==0 and pg.locator('[data-go=inbox-chg]').count(): pg.click('[data-go=inbox-chg]'); pg.wait_for_timeout(200)
            pg.click('%s .story-row[data-ref="%s"] summary >> nth=0'%(scope,ref)); pg.wait_for_timeout(300)
        snap(team(),tag+'-inbox.png')
        for nm,ref in [('repeat','HP-202612-0012'),('consent','HP-202612-0008'),('review','HP-202612-0003')]:
            pg=team(); op(pg,ref); snap(pg,tag+'-inbox-detail-'+nm+'.png')
        pg=team(); op(pg,'HP-202612-0002'); pg.locator('.story-row[open] .decide').scroll_into_view_if_needed(); snap(pg,tag+'-story-decision.png')
        pg=team(); op(pg,'HP-202612-0002'); pg.click('.story-row[open] [data-mode=changes]'); pg.click('.story-row[open] form button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-story-decision-error.png')
        pg=team(); op(pg,'HP-202612-0002'); pg.select_option('.story-row[open] [data-ai]','feb-2027'); pg.wait_for_timeout(200); snap(pg,tag+'-accept-for-issue.png')
        pg=team(); op(pg,'HP-202612-0011'); snap(pg,tag+'-changes-asked.png')
        pg=team(); pg.click('[data-tab=declined]'); op(pg,'HP-202612-0004','#declined-list'); snap(pg,tag+'-declined.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(200); snap(pg,tag+'-newsletter-board.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); op(pg,'HP-202612-0001','#issue-body'); snap(pg,tag+'-newsletter-board-detail.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('.grip >> nth=1'); pg.wait_for_timeout(200); snap(pg,tag+'-newsletter-board-menu.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(200)
        g=pg.locator('.grip').nth(1); g.scroll_into_view_if_needed(); bx=g.bounding_box(); tb=pg.locator('.drow').nth(0).bounding_box()
        pg.mouse.move(bx['x']+20,bx['y']+22); pg.mouse.down(); pg.mouse.move(bx['x']+25,bx['y']-30,steps=5); pg.mouse.move(bx['x']+25,tb['y']+tb['height']+4 if tb['y']+tb['height']+4<bx['y'] else bx['y']-20,steps=5); pg.wait_for_timeout(100); pg.screenshot(path=os.path.join(out,tag+'-newsletter-board-dragging.png')); pg.mouse.up(); pg.close()
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('.grip >> nth=1'); pg.click('.gmenu [data-gsecs]'); pg.click('.gmenu [data-gsec="Community news"]'); pg.wait_for_timeout(200); pg.evaluate("document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0); pg.screenshot(path=os.path.join(out,tag+'-newsletter-board-moved.png')); pg.close()
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(200); snap(pg,tag+'-newsletter-board-locked.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.click('[data-tb]'); pg.click('#f-takeback button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-take-back-error.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.click('[data-tb]'); pg.fill('#tb-reason','Fixing a photo caption'); pg.click('#f-takeback button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-taken-back.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); op(pg,'HP-202612-0001','#issue-body'); pg.fill('.story-row[open] [data-pg]','6'); pg.click('.story-row[open] [data-save]'); pg.wait_for_timeout(200); snap(pg,tag+'-story-over-space.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-prev=jan-2027]'); pg.wait_for_timeout(300); snap(pg,tag+'-newsletter-preview.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=pub]'); pg.click('details[data-nrow=dec-2026] > summary'); pg.click('[data-prev=dec-2026]'); pg.wait_for_timeout(300); snap(pg,tag+'-published-archive.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(200); snap(pg,tag+'-issue-sent.png')
        pg=team(); op(pg,'HP-202612-0003'); pg.click('.story-row[open] [data-accept]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(250); snap(pg,tag+'-issue-send-blocked.png')
        pg=team(); lock_jan(pg); pg.click('[data-publish]'); pg.wait_for_timeout(250); snap(pg,tag+'-publish-confirm.png')
        pg=team(); lock_jan(pg); pg.click('[data-publish]'); pg.fill('#pub-date','02/01/2027'); pg.click('[data-pubgo]'); pg.wait_for_timeout(250); snap(pg,tag+'-publish-future-warning.png')
        pg=team(); lock_jan(pg); pg.click('[data-publish]'); pg.click('[data-pubgo]'); pg.wait_for_timeout(250); snap(pg,tag+'-issue-published.png')
        pg=team(); lock_jan(pg); pg.click('[data-publish]'); pg.click('[data-pubgo]'); sign(pg,C); pg.click('#pub-list summary'); pg.locator('#pub-list [data-openpub]').first.click(); pg.wait_for_timeout(250); snap(pg,tag+'-client-published-list.png')
        pg=fresh(b,vw,vh,C); pg.wait_for_timeout(300); snap(pg,tag+'-client.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,C); pg.click('[data-cprev]'); pg.wait_for_timeout(300); snap(pg,tag+'-client-issue-approval.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,C); pg.click('[data-iss-ask]'); pg.click('#f-issue-ask button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-client-issue-change-error.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,C); approve_all(pg); pg.click('[data-iss-ok]'); pg.wait_for_timeout(300); snap(pg,tag+'-client-issue-approved.png')
        pg=team(); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,C); approve_all(pg); pg.click('[data-iss-ok]'); sign(pg,E); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(300); snap(pg,tag+'-issue-locked.png')
        pg=sent_client(); copen(pg); pg.locator('#client-list [data-ok]').first.click(); pg.locator('#client-list [data-ask]').first.click(); pg.fill('#client-list form textarea','Please shorten the second paragraph.'); pg.click('#client-list form button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-client-approved.png')
        pg=sent_client(); copen(pg); pg.locator('#client-list [data-ask]').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-client-ask.png')
        pg=fresh(b,vw,vh,A); pg.evaluate("location.hash='#client'"); pg.wait_for_timeout(250); snap(pg,tag+'-no-access-admin-client.png')
        pg=sent_client(); copen(pg); pg.click('#client-list [data-ok] >> nth=0'); pg.click('#client-list [data-ok] >> nth=0')
        sign(pg,E); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('#issue-body .story-row summary >> nth=0'); pg.wait_for_timeout(300); snap(pg,tag+'-team-client-answer.png')
        pg=team(); pg.click('[data-tab=inbox]'); op(pg,'HP-202612-0011'); pg.click('[data-writer]'); pg.wait_for_timeout(200); snap(pg,tag+'-writer-page.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=reports]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-planning.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=reports]'); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-deadline.png')
        pg=team(); op(pg,'HP-202612-0012'); pg.locator('.story-row[open] .notebox.rep').scroll_into_view_if_needed(); snap(pg,tag+'-repeat-detail.png')
        pg=team(); op(pg,'HP-202612-0012'); pg.click('.story-row[open] [data-mode=notrep]'); pg.locator('.story-row[open] [data-noteform]').scroll_into_view_if_needed(); snap(pg,tag+'-not-a-repeat.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.wait_for_timeout(200); snap(pg,tag+'-admin-newsletters.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-expall]'); pg.locator('[data-edit]:visible').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-admin-newsletters-edit.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-add]'); pg.wait_for_timeout(200); snap(pg,tag+'-admin-newsletters-add.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.locator('[data-at=cats]:visible').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-admin-categories.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.locator('[data-at=cats]:visible').first.click(); pg.locator('[data-edit]').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-admin-categories-edit.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.locator('[data-at=checks]:visible').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-admin-checks.png')
        # sign-in, users and access, invite, no access, each role's nav
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=up]'); pg.wait_for_timeout(200); snap(pg,tag+'-newsletters-upcoming.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=pub]'); pg.wait_for_timeout(200); snap(pg,tag+'-newsletters-published.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.locator('[data-at=checks]:visible').first.click(); pg.click('[data-chkedit="Sharpness"]'); pg.wait_for_timeout(200); snap(pg,tag+'-admin-checks-edit.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=team]'); pg.click('[data-tile=decide]') if pg.locator('[data-tile=decide]').count() else None; pg.wait_for_timeout(200); snap(pg,tag+'-tile-selected.png')
        pg=fresh(b,vw,vh); pg.click('#staff-link'); pg.wait_for_timeout(200); snap(pg,tag+'-signin.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.wait_for_timeout(200); snap(pg,tag+'-users.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.click('[data-add=invite]'); pg.fill('#u-email','jonas.pike'); pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-users-invite-errors.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.click('[data-uedit="maren.holt@example.com"]'); pg.wait_for_timeout(200); snap(pg,tag+'-users-edit.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.click('[data-add=invite]'); pg.fill('#u-name','Tess Orr'); pg.fill('#u-email','tess.orr@example.com'); pg.check('input[name=irole][value="Editor"]'); pg.click('#f-invite button[type=submit]'); pg.click('[data-uedit="maren.holt@example.com"]'); pg.click('[data-uremove="maren.holt@example.com"]'); pg.wait_for_timeout(200); snap(pg,tag+'-users-invited-remove.png')
        pg=fresh(b,vw,vh); pg.goto(url+'#team'); pg.reload(); pg.wait_for_timeout(300); snap(pg,tag+'-no-access.png')
        for nm,who in [('contributor',None),('editor',E),('client',C),('admin',A),('admin-editor','Noor Haddad')]:
            pg=fresh(b,vw,vh,who); pg.evaluate("document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0); pg.locator('header.top').screenshot(path=os.path.join(out,tag+'-nav-'+nm+'.png')); pg.close()
        # contributor: confirmation, own stories, expanded row, sent-back edit page
        CB='Aoife Bell (contributor)'
        pg=fresh(b,vw,vh,CB); pg.click('#send'); pg.wait_for_timeout(100); pg.fill('#f-title','Winter walk on the quay'); pg.fill('#f-story',' '.join(['harbour']*45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(1200); snap(pg,tag+'-story-sent.png')
        pg=fresh(b,vw,vh,CB); pg.click('nav [data-view=mine]'); pg.wait_for_timeout(200); snap(pg,tag+'-my-stories.png')
        pg=fresh(b,vw,vh,CB); pg.click('nav [data-view=mine]'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)"); pg.locator('#view-mine .story-row summary').nth(0).click(); pg.wait_for_timeout(200); snap(pg,tag+'-my-stories-open.png')
        pg=fresh(b,vw,vh,CB); pg.click('nav [data-view=mine]'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)"); pg.locator('#view-mine .story-row summary').nth(0).click(); pg.click('[data-mine-edit]'); pg.wait_for_timeout(300); snap(pg,tag+'-writer-edit.png')
        pg=fresh(b,vw,vh,E); pg.click('[data-tab=declined]'); pg.locator('#declined-list .story-row summary').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-declined-reopen.png')
        pg=fresh(b,vw,vh); pg.fill('#f-title','OPEN DAY AT THE LIFEBOAT STATION!!'); pg.fill('#f-story','Work led by Hamesh Orr began on Monday. '+' '.join(['harbour']*30)); tool(pg,'sharp'); wait(pg,1); d=pg.locator('.photo').first
        if d.get_attribute('open') is None: d.locator('summary').click()
        d.locator('input[data-cap]').fill('Hamish Orr lifting the first stone'); pg.wait_for_timeout(200); snap(pg,tag+'-form-writing-checks.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=newsletters]'); pg.locator('#issue-body .story-row>summary').nth(0).click(); pg.click('.story-row[open] [data-edittext]'); pg.fill('.story-row[open] textarea','Updated '+pg.input_value('.story-row[open] textarea').split(' ',1)[1]); pg.locator('.story-row[open] form.editform').scroll_into_view_if_needed(); snap(pg,tag+'-edit-text.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=newsletters]'); pg.locator('#issue-body .story-row>summary').nth(0).click(); pg.click('.story-row[open] [data-edittext]'); pg.fill('.story-row[open] textarea','Updated '+pg.input_value('.story-row[open] textarea').split(' ',1)[1]); pg.click('.story-row[open] form.editform button[type=submit]'); pg.click('.story-row[open] [data-chg=show]'); pg.locator('.story-row[open] .edited').scroll_into_view_if_needed(); snap(pg,tag+'-edit-show-changes.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); pg.locator('#issue-body .story-row>summary').nth(0).click(); pg.locator('.story-row[open] .storyform, .story-row[open] .decide').last.scroll_into_view_if_needed(); snap(pg,tag+'-edit-locked.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=newsletters]'); pg.locator('#issue-body .story-row>summary').nth(3).click(); pg.click('.story-row[open] [data-mode=pull-inbox]'); pg.click('.story-row[open] [data-noteform] button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-issue-take-out.png')
        pg=sent_client(); snap(pg,tag+'-client-sent-collapsed.png')
        pg=sent_client(); pg.locator('#client-list details.crow >> nth=0 >> summary').click(); pg.wait_for_timeout(150); snap(pg,tag+'-client-row-open.png')
        pg=team(); lock_jan(pg); sign(pg,C); pg.click('nav [data-view=client]'); pg.wait_for_timeout(200); snap(pg,tag+'-client-approved-confirmation.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=reports]'); pg.click('[data-rt=status]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-article-progress.png')
        pg=fresh(b,vw,vh,E); pg.click('nav [data-view=reports]'); pg.click('[data-rt=people]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-top-writers.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.locator('[data-at=checks]:visible').first.click(); pg.click('[data-chkedit="Article length"]'); pg.wait_for_timeout(200); snap(pg,tag+'-admin-checks-edit.png')
        pg=fresh(b,vw,vh,A); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.click('details.rolehelp > summary'); pg.wait_for_timeout(200); snap(pg,tag+'-users-role-help.png')
        pg=fresh(b,vw,vh,E); pg.wait_for_timeout(200); snap(pg,tag+'-stories-tiles-filters.png')
        pg=fresh(b,vw,vh,E); pg.fill('#q','harbour'); pg.wait_for_timeout(200); snap(pg,tag+'-stories-filter-active.png')
        pg=team(); op(pg,'HP-202612-0008'); pg.wait_for_timeout(200); snap(pg,tag+'-open-story.png')
        pg=team(); op(pg,'HP-202612-0008'); pg.click('.story-row[open] [data-edittext]'); pg.fill('.story-row[open] textarea','the harbour is calm.It was good ,really  good. '+' '.join(['harbour']*40)); pg.wait_for_timeout(200); snap(pg,tag+'-edit-text-style-hints.png')
        pg=fresh(b,vw,vh); pg.fill('#f-title','Boxing Day Dip: Sign Up Now'); pg.fill('#f-story','the harbour is calm.It was good ,really  good.I think i saw the the boat. '+' '.join(['harbour']*40)); pg.click('#sfix'); pg.wait_for_timeout(200); snap(pg,tag+'-form-style-hints-fixed.png')
        pg=sent_client(); pg.wait_for_timeout(200); snap(pg,tag+'-client-tiles.png')
    b.close()
print('ok')
