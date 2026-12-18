# Final fixes: error prefix, over-space message, withdraw from approval from client, published date, stage pill, invite roles.
# Run: python3 tests/fixes_check.py
import sys, os, re
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def sign(pg,email):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="'+(email)+'"]')
MAREN='maren.holt@example.com'; JONAS='jonas.pike@client.example.com'; ILSE='ilse.verhoeven@example.com'
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':900}); pg.goto(url)
        # 1. one Problem prefix everywhere on the form
        pg.click('#send'); pg.wait_for_timeout(200)
        t=pg.inner_text('#form'); check('Problem' not in t and 'Fix:' not in t and 'Action needed' in t,name+': form errors have no prefix and a plain heading')
        e=pg.inner_text('#e-email'); check('Problem' not in e and 'Enter your email address' in e,name+': email error reads once: %r'%e)
        sign(pg,ILSE); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.click('[data-add=invite]'); pg.click('#f-invite button[type=submit]')
        check(pg.inner_text('#u-body').count('Problem')==0 and 'Select at least one role.' in pg.inner_text('#u-body'),name+': invite errors, including no role ticked')
        # 6. invite with two roles
        pg.fill('#u-name','Tess Orr'); pg.fill('#u-email','tess.orr@example.com'); pg.check('input[name=irole][value="Editor"]'); pg.check('input[name=irole][value="Admin"]'); pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(150)
        sent='Invite sent to' in pg.inner_text('#toast'); pg.click('[data-uedit="tess.orr@example.com"]'); check(pg.locator('[data-urole="tess.orr@example.com"]:checked').count()==2 and sent,name+': invite with two ticked roles gives a person with both')
        pg.click('[data-add=invite]'); check(pg.locator('#f-invite select').count()==0 and pg.locator('#f-invite input[name=irole]').count()==3,name+': invite form has role checkboxes, no dropdown')
        # 5. stage pill agrees with the risk sentence
        sign(pg,MAREN); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]')
        card=pg.inner_text('#issue-body .issuebox'); check('Open' in card and 'pages to fill' in card and 'Ready to send' not in card,name+': pages empty: pill says Open next to the risk sentence')
        pg.click('.drow[data-ref="HP-202612-0001"] .story-row summary'); pg.wait_for_timeout(150)
        # 2. over-space confirmation: set planned space to 6 pages for one story
        row='#issue-body .story-row[data-ref="HP-202612-0001"]'
        pg.fill(row+' [data-pg]','3'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)
        st=pg.inner_text('#toast'); check('Saved: planned space 3 pages.' in st and 'over its' not in st,name+': save with room left has no warning (%s)'%st.split('\n')[-3:])
        pg.fill(row+' [data-pg]','6'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)
        st=pg.inner_text('#toast'); check('Saved: planned space 6 pages. January is now 3 pages over its 6 pages.' in st,name+': over-space warning names the change and the excess')
        check('Ready to send' not in pg.inner_text('#issue-body .issuebox'),name+': over space is not Ready to send')
        pg.fill(row+' [data-pg]','1.5'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)
        pg.fill(row+' [data-pg]','2.5'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)  # 2.5+... total 6 pages exactly?
        card=pg.inner_text('#issue-body .issuebox')
        # 3. withdraw from approval from client
        pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
        card=pg.inner_text('#issue-body .issuebox'); check('Waiting for approval' in card and pg.locator('[data-tb]').count()==1,name+': waiting for approval: a Withdraw from approval button is on the card')
        pg.click('.drow >> nth=0 >> summary') if pg.locator('.drow summary').count() else None
        pg.click('[data-tb]'); pg.click('#f-takeback button[type=submit]'); pg.wait_for_timeout(100)
        check('enter a reason' in pg.inner_text('#f-takeback').lower() and pg.locator('#f-takeback .err').count()==1,name+': withdraw from approval needs a reason')
        pg.fill('#tb-reason','Fixing a photo caption'); pg.click('#f-takeback button[type=submit]'); pg.wait_for_timeout(150)
        card=pg.inner_text('#issue-body .issuebox')
        check('Open' in card or 'Ready to send' in card,name+': taken back: pill goes back to Open or Ready to send')
        check('Withdrawn from approval by Maren Holt on 12 Dec 2026: “Fixing a photo caption”' in card,name+': the card logs who, when and why')
        check(pg.locator('[data-tb]').count()==0 and pg.locator('.grip').count()==4,name+': grips and editing are back')
        pg.click('[data-sendiss]'); pg.wait_for_timeout(100)
        pg.click('.drow[data-ref="HP-202612-0001"] .story-row summary') if pg.locator('.drow[data-ref="HP-202612-0001"] .story-row[open]').count()==0 else None
        check('Withdraw it from approval' not in pg.inner_text('#issue-body') and 'Waiting for approval' in pg.inner_text('#issue-body'),name+': the lock shows as the state only, with no explanation line')
        # 4. published issue
        pg.click('[data-ntab=pub]'); pg.click('details[data-nrow=dec-2026] > summary'); pg.wait_for_timeout(150)
        card=pg.inner_text('#issue-body .issuebox'); check('Published 2 Dec 2026' in card and 'Publish date' not in card and 'Planned publish date' not in card,name+': published newsletter shows the real date only')
        pg.click('[data-ntab=up]'); pg.click('details[data-nrow=feb-2027] > summary'); pg.wait_for_timeout(150)
        check('Publish 2 Feb' in pg.inner_text('#issue-body .issuebox'),name+': an unpublished newsletter says Publish and the day, not Published')
        pg.close()
    b.close()
print('FAILS:',fails); sys.exit(1 if fails else 0)
