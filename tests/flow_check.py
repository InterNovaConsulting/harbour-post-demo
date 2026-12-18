# Hand-offs between roles at 1280: Contributor -> Editor, Editor -> Approver, Approver -> Editor (and back), Editor -> Contributor.
import os, re
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
NAMES={'Maren Holt':'maren.holt@example.com','Jonas Pike':'jonas.pike@client.example.com','Aoife Bell':'aoife.bell@example.com'}
def sign(pg,name):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="%s"]'%NAMES[name]); pg.wait_for_timeout(80)
def tile(pg,label):
    t=pg.locator('#needs .tile',has_text=label)
    return int(t.first.locator('.blk').inner_text().strip()) if t.count() else None
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1280,'height':900}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(url)
    # 1. Contributor -> Editor
    pg.fill('#f-name','Aoife Bell'); pg.fill('#f-email','aoife.bell@example.com'); pg.fill('#f-title','Pier lights come on'); pg.fill('#f-story',' '.join(['pier']*50)); pg.check('#f-reread') if pg.locator('#f-reread').is_visible() else None; pg.click('#send'); pg.wait_for_function("document.body.innerText.includes('Article sent')",timeout=8000)
    check(pg.locator('#view-thanks').is_visible(),'Contributor: the article is sent')
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]')
    print('DBG',tile(pg,'New'),'Pier lights come on' in pg.inner_text('#list')); check('Pier lights come on' in pg.inner_text('#list') and tile(pg,'New')==4,'Contributor -> Editor: the new article shows in the Inbox and the New tile reads 4')
    # 2. Editor -> Approver
    pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(120)
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]')
    n0=pg.locator('#client-list details.crow').count()
    check(n0>=1 and pg.locator('#client-list [data-ok]').count()==n0,'Editor -> Approver: the Approver sees %d articles to approve'%n0)
    # 3. Approver -> Editor
    first=pg.locator('#client-list details.crow').first; title=first.locator('summary strong').inner_text()
    pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>{d.open=true})")
    pg.locator('#client-list [data-ask]').first.click(); pg.fill('#client-list form textarea','Please shorten the first paragraph'); pg.click('#client-list form button[type=submit]'); pg.wait_for_timeout(100)
    check('Approver changes' in pg.inner_text('#client-list'),'Approver: the change request is recorded')
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(100)
    row=pg.locator('#list .story-row',has_text=title)
    sm=pg.inner_text('#teamsum')
    check(row.count()==1 and 'Approver changes' in row.first.locator(':scope > summary').inner_text(),'Approver -> Editor: the article is in the Inbox with the Approver changes pill')
    check(tile(pg,'Changes requested') is None and tile(pg,'Approver changes')==1 and re.search(r'\d+ articles? in the inbox: .*1 article with changes requested, 1 article with approver changes',sm) is not None,'three tiles, the approver request is in Approver changes, the summary counts articles: %s'%sm[:130])
    cnt=[tile(pg,'New'),tile(pg,'In review'),tile(pg,'Approver changes'),pg.locator('#list .story-row > summary .chip:has-text("Changes requested")').count()]; tot=int(re.search(r'(\d+) articles? in the inbox',sm).group(1))
    check(sum(x or 0 for x in cnt)==tot==pg.locator('#list .story-row').count(),'the tiles add up to the inbox count %s = %d'%(cnt,tot))
    row.first.locator(':scope > summary').click(); pg.wait_for_timeout(100); op=pg.locator('#list .story-row[open]').first.inner_text()
    check('Please shorten the first paragraph' in op and pg.locator('#list .story-row[open] [data-edittext]').count()>=1 and pg.locator('#list .story-row[open] [data-sendback]').count()==1 and pg.locator('#list .story-row[open] [data-mode=pull-changes]').inner_text()=='Request changes','the opened row shows the approver note, Edit article, Send back to approver and Request changes')
    pg.locator('#list .story-row[open] [data-edittext]').first.click(); pg.wait_for_timeout(100)
    ta=pg.locator('#list .story-row[open] form[data-editform] textarea').first; ta.fill(' '.join(['shorter']*60)); pg.click('#list .story-row[open] form[data-editform] button[type=submit]'); pg.wait_for_timeout(150)
    pg.locator('#list .story-row',has_text=title).first.locator(':scope > summary').click() if pg.locator('#list .story-row[open]').count()==0 else None
    pg.click('#list .story-row[open] [data-sendback]'); pg.wait_for_timeout(120)
    check(pg.locator('#list .story-row',has_text=title).count()==0 and tile(pg,'Approver changes')==0,'Editor: after Send back to approver it leaves the Inbox')
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>{d.open=true})")
    r2=pg.locator('#client-list details.crow',has_text=title)
    check(r2.count()==1 and r2.locator('[data-ok]').count()==1,'Editor -> Approver: the Approver sees it again and can approve')
    r2.locator('[data-ok]').click(); pg.wait_for_timeout(100)
    check('Approved' in pg.locator('#client-list details.crow',has_text=title).first.inner_text(),'the Approver approves it')
    # 4. Editor -> Contributor: a second change request is passed on to the writer
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>{d.open=true})")
    t2=pg.locator('#client-list details.crow',has=pg.locator('[data-ask]')).first.locator('summary strong').inner_text()
    pg.locator('#client-list [data-ask]').first.click(); pg.fill('#client-list form textarea','Add the date and time'); pg.click('#client-list form button[type=submit]'); pg.wait_for_timeout(100)
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]')
    ref2=pg.evaluate("t=>window.__demo.getSubs().filter(s=>s.title===t)[0].ref",t2); pg.locator('#list .story-row[data-ref="%s"] > summary'%ref2).click(); pg.wait_for_timeout(100)
    pg.click('#list .story-row[open] [data-mode=pull-changes]'); pg.fill('#list .story-row[open] form textarea','Please add the date and time'); pg.click('#list .story-row[open] form button[type=submit]'); pg.wait_for_timeout(150)
    r3=pg.locator('#list .story-row[data-ref="%s"]'%ref2)
    check(r3.count()==1 and 'Changes requested' in r3.first.locator(':scope > summary').inner_text() and 'Please add the date and time' in pg.evaluate("window.__demo.getSubs().filter(s=>s.title===%r)[0].writerNote"%t2),'Editor -> Contributor: the article goes to the writer with the note (status Changes requested, writer note kept)')
    order=['form','mine','team','newsletters','client','reports','admin']
    for nm in ['Aoife Bell','Maren Holt','Jonas Pike']:
        sign(pg,nm); v=[x.get_attribute('data-view') for x in pg.query_selector_all('nav [data-view]') if x.is_visible()]
        check(v==sorted(v,key=order.index),'tab order for %s: work sections, then Reports, then Admin last %s'%(nm,v))
    pg.click('#switch-role'); pg.click('[data-signin="noor.haddad@example.com"]'); v=[x.get_attribute('data-view') for x in pg.query_selector_all('nav [data-view]') if x.is_visible()]
    check(v==sorted(v,key=order.index) and v[-1]=='admin' and v[-2]=='reports','tab order for Admin and Editor: Reports then Admin last %s'%v)
    check(not errs,'no page errors %s'%errs[:2])
    b.close()
print('FAILS:',fails)
