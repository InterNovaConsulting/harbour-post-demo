# Retakes all 12 screenshots, each from a freshly loaded page (seed data only). Run: python3 tests/screenshots.py
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
out=os.path.join(root,'screenshots')
def tool(pg,k):
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]'%k); pg.evaluate("document.querySelector('#demo-tools').open=false")
def wait(pg,n): pg.wait_for_function("n=>document.querySelectorAll('.photo').length==n&&[...document.querySelectorAll('.photo')].every(p=>p.querySelector('.pill'))",arg=n)
def fresh(b,vw,vh):
    pg=b.new_page(viewport={'width':vw,'height':vh},locale='en-GB'); pg.goto(url); pg.wait_for_timeout(300); return pg
def snap(pg,name):
    pg.evaluate("document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0); pg.screenshot(path=os.path.join(out,name),full_page=True); pg.close()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--lang=en-GB'])
    for tag,vw,vh in [('desktop',1280,900),('phone',390,844)]:
        snap(fresh(b,vw,vh),tag+'-form-empty.png')
        pg=fresh(b,vw,vh)
        for k,n in [('sharp',1),('blur',2),('tiny',3)]: tool(pg,k); wait(pg,n)
        open('/tmp/x.heic','wb').write(b'\x00\x00\x00\x18ftypheic'+b'\0'*20); pg.set_input_files('#f-file','/tmp/x.heic'); wait(pg,4)
        snap(pg,tag+'-form-errors.png')
        pg=fresh(b,vw,vh)
        pg.fill('#f-name','Maren Holt'); pg.fill('#f-email','maren.holt@example.com'); pg.fill('#f-title','Quay railings repainted'); pg.fill('#f-story','Volunteers repainted the quay railings on a sunny weekend. About thirty neighbours turned up on Saturday morning with brushes, ladders and flasks of tea. By lunchtime the whole eastern stretch was finished, and the harbour master thanked everyone. A second session is planned for the western railings in the spring.')
        tool(pg,'sharp'); wait(pg,1)
        d=pg.locator('.photo').first
        if d.get_attribute('open') is None: d.locator('summary').click()
        d.locator('input[data-cap]').fill('Volunteers painting the railings'); d.locator('input[data-cr]').fill('Maren Holt'); d.locator('input[data-nm]').fill('Maren Holt, Ravi Shah'); d.locator('[data-consent]').check(); pg.check('#f-reread')
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#f-story').scrollTop=0;document.activeElement&&document.activeElement.blur()"); pg.mouse.move(0,0)
        pg.screenshot(path=os.path.join(out,tag+'-form-ready.png'),full_page=True)
        pg.click('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(300)
        snap(pg,tag+'-thanks.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=team]'); pg.wait_for_timeout(200); snap(pg,tag+'-team.png')
        for nm,tab,ref in [('repeat','New','HP-202612-0008'),('consent','New','HP-202612-0006'),('review','In review','HP-202612-0003')]:
            pg=fresh(b,vw,vh); pg.click('nav [data-view=team]'); pg.click('[data-tab="%s"]'%tab); pg.click('.story-row[data-ref="%s"] summary'%ref); pg.wait_for_timeout(300); snap(pg,tag+'-team-detail-'+nm+'.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=team]'); pg.click('[data-tab=Selected]'); pg.click('.story-row summary'); pg.wait_for_timeout(300); snap(pg,tag+'-team-detail.png')
        pg=fresh(b,vw,vh); pg.goto(url+'#client'); pg.reload(); pg.wait_for_timeout(300); snap(pg,tag+'-client.png')
        pg=fresh(b,vw,vh); pg.goto(url+'#client'); pg.reload(); pg.wait_for_timeout(300)
        pg.locator('#client-list [data-ok]').first.click(); pg.locator('#client-list [data-ask]').first.click(); pg.fill('#client-list form textarea','Please shorten the second paragraph.'); pg.click('#client-list form button[type=submit]'); pg.wait_for_timeout(200); snap(pg,tag+'-client-approved.png')
        pg=fresh(b,vw,vh); pg.goto(url+'#client'); pg.reload(); pg.wait_for_timeout(300); pg.locator('#client-list [data-ask]').first.click(); pg.wait_for_timeout(200); snap(pg,tag+'-client-ask.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=client]'); pg.wait_for_timeout(200); snap(pg,tag+'-client-preview.png')
        pg=fresh(b,vw,vh); pg.goto(url+'#client'); pg.reload(); pg.wait_for_timeout(200)
        for q in ['#client-list [data-ok] >> nth=0','#client-list [data-ok] >> nth=0']: pg.click(q)
        pg.click('#who') if False else None
        pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.click('nav [data-view=team]'); pg.click('[data-tab=Selected]'); pg.click('.story-row summary >> nth=0'); pg.wait_for_timeout(300); snap(pg,tag+'-team-client-answer.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=reports]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-planning.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=reports]'); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-deadline.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=reports]'); pg.click('[data-rt=consent]'); pg.wait_for_timeout(200); snap(pg,tag+'-reports-consent.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=admin]'); pg.wait_for_timeout(200); snap(pg,tag+'-admin-issues.png')
        pg=fresh(b,vw,vh); pg.click('nav [data-view=admin]'); pg.click('[data-at=checks]'); pg.wait_for_timeout(200); snap(pg,tag+'-admin-checks.png')
    b.close()
print('ok')
