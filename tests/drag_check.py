# Drag and drop ordering on the issue board: mouse drag, section change, menu, keyboard, locked state, touch.
# Run: python3 tests/drag_check.py
import sys, os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
LIB,LIFE,TEA,BIN='HP-202612-0005','HP-202612-0001','HP-202612-0007','HP-202612-0006'
def board(pg):
    return pg.evaluate("(()=>{const out=[];let c=null;document.querySelectorAll('#list-iss>*').forEach(e=>{if(e.classList.contains('secname'))c=e.dataset.cat;else out.push([c,e.dataset.ref.slice(-4)])});return out})()")
def secs(pg): return [(c,r) for c,r in board(pg)]
def open_board(pg):
    pg.goto(url); pg.click('#staff-link'); pg.click('[data-signin="'+('maren.holt@example.com')+'"]')
    pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); pg.wait_for_timeout(150)
def box(pg,sel): return pg.locator(sel).first.bounding_box()
def mouse_drag(pg,ref,to_ref,above=True):
    g=box(pg,'.drow[data-ref="%s"] .grip'%ref); t=box(pg,'.drow[data-ref="%s"]'%to_ref)
    y=t['y']-6 if above else t['y']+t['height']+4
    pg.mouse.move(g['x']+20,g['y']+22); pg.mouse.down()
    pg.mouse.move(g['x']+20,g['y']+60,steps=4); pg.mouse.move(g['x']+30,(g['y']+y)/2,steps=6)
    pg.mouse.move(g['x']+30,y,steps=6)
    return y
def touch_drag(pg,cdp,ref,to_ref,above=True):
    g=box(pg,'.drow[data-ref="%s"] .grip'%ref); t=box(pg,'.drow[data-ref="%s"]'%to_ref)
    y=t['y']-6 if above else t['y']+t['height']+4; x=g['x']+20; y0=g['y']+22
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y0}]})
    n=12
    for i in range(1,n+1): cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y0+(y-y0)*i/n}]}); pg.wait_for_timeout(15)
    return cdp
def msg(pg): return pg.inner_text('#toast')
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':1280,'height':2200}); open_board(pg)
    check(pg.locator('.drow .grip').count()==4 and pg.locator('.drow .grip[aria-label*="Drag"]').count()==4,'every article row has a grip with a drag label')
    check(pg.locator('#view-team .storyform .pos,#view-team .storyform [data-up]').count()==0,'Article details has no position or arrows')
    start=board(pg); check([r for _,r in start]==['0005','0001','0007','0006'],'start order %s'%start)
    # drag across sections: Lifeboat (Events) to above the library (Community news)
    mouse_drag(pg,LIFE,LIB,above=False)
    check(pg.locator('.dropline').count()==1,'a drop line shows while dragging')
    check(pg.locator('.drow[data-ref="%s"]'%LIFE).evaluate("e=>e.classList.contains('dragging')"),'the dragged row is dimmed')
    pg.mouse.up(); pg.wait_for_timeout(200)
    bd=board(pg)
    check(bd[:2]==[['Community news','0005'],['Community news','0001']],'drag across sections: it joins Community news after the library %s'%bd)
    check("Moved \u201cLifeboat open day raises record funds\u201d to 2nd in Community news." in msg(pg),'drop saves at once and says so: %s'%msg(pg))
    check(pg.locator('.dropline').count()==0,'drop line is gone after the drop')
    check(pg.evaluate("document.activeElement.dataset.grip")==LIFE,'focus returns to the grip')
    # drag within a section: Lifeboat above the library
    mouse_drag(pg,LIFE,LIB,above=True); pg.mouse.up(); pg.wait_for_timeout(200)
    bd=board(pg); check(bd[:2]==[['Community news','0001'],['Community news','0005']],'drag within a section reorders it %s'%bd)
    check("to 1st in Community news." in msg(pg),'message: %s'%msg(pg))
    # menu fallback
    pg.click('.drow[data-ref="%s"] .grip'%LIFE); pg.wait_for_timeout(100)
    items=[x.strip() for x in pg.locator('.gmenu button').all_inner_texts()]
    check(items==['Move down','Move to category…'],'menu shows only what applies for the first article %s'%items)
    check(pg.evaluate("document.activeElement.textContent")=='Move down' and pg.get_attribute('.drow[data-ref="%s"] .grip'%LIFE,'aria-expanded')=='true','menu opens with focus inside and aria-expanded')
    pg.click('.gmenu [data-gdown]'); pg.wait_for_timeout(150)
    check(board(pg)[:2]==[['Community news','0005'],['Community news','0001']] and 'to 2nd in Community news.' in msg(pg),'menu: Move down')
    pg.click('.drow[data-ref="%s"] .grip'%LIFE); items=[x.strip() for x in pg.locator('.gmenu button').all_inner_texts()]
    check(items==['Move up','Move to category…'],'menu for the last article offers Move up and Move to category %s'%items)
    pg.click('.gmenu [data-gsecs]'); sec=[x.strip() for x in pg.locator('.gmenu button').all_inner_texts()]
    check(sec[:-1]==['Community news','Events','Clubs and groups','Notices'] and sec[-1]=='Back' and pg.locator('.gmenu [data-gsec][aria-current=true]').inner_text().strip()=='Community news','section list offers every category and marks the current one %s'%sec)
    pg.click('.gmenu [data-gsec="Events"]'); pg.wait_for_timeout(150)
    check(['Events','0001'] in board(pg) and "to 1st in Events." in msg(pg),'menu: Move to category Events %s'%msg(pg))
    pg.click('.drow[data-ref="%s"] .grip'%TEA); pg.keyboard.press('Escape'); check(pg.locator('.gmenu').count()==0 and pg.evaluate("document.activeElement.dataset.grip")==TEA,'Escape closes the menu and keeps focus on the grip')
    pg.click('.drow[data-ref="%s"] .grip'%LIFE); pg.click('.gmenu [data-gsecs]'); pg.click('.gmenu [data-gsec="Community news"]'); pg.wait_for_timeout(150)
    # keyboard arrows
    pg.focus('.drow[data-ref="%s"] .grip'%LIFE); pg.keyboard.press('ArrowUp'); pg.wait_for_timeout(150)
    check(board(pg)[:2]==[['Community news','0001'],['Community news','0005']] and pg.evaluate("document.activeElement.dataset.grip")==LIFE,'ArrowUp moves it up and keeps focus %s'%board(pg))
    pg.keyboard.press('ArrowUp'); check(board(pg)[0][1]=='0001' and 'is first in Community news' in pg.inner_text('#issue-body [role=status]'),'ArrowUp at the top says it is first and does nothing else')
    pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(150)
    check(board(pg)[:2]==[['Community news','0005'],['Community news','0001']] and 'to 2nd in Community news.' in msg(pg),'ArrowDown moves it down')
    # the order survives a reload of the tab and shows in the preview order
    pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.wait_for_timeout(100)
    check(board(pg)[:2]==[['Community news','0005'],['Community news','0001']],'order is kept after changing tab')
    # locked state
    pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
    if pg.locator('[data-sendiss]').count()==0 or pg.locator('.grip').count()==0:
        check(pg.locator('.grip').count()==0,'locked: no grips once the newsletter is waiting for approval')
        check('Order locked' not in pg.inner_text('#issue-body') and pg.locator('.grip').count()==0,'locked: no grips and no sentence about the order')
        check(pg.locator('.drow').count()==4,'locked: rows still listed')
    else:
        check(False,'send for approval did not lock %s'%pg.inner_text('#issue-body .issuebox')[:200])
    pg.close()
    # approved and published also lock
    pg=b.new_page(viewport={'width':1280,'height':2200}); pg.goto(url); pg.click('#staff-link'); pg.click('[data-signin="'+('maren.holt@example.com')+'"]')
    pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=pub]'); pg.click('details[data-nrow=dec-2026] > summary'); pg.wait_for_timeout(150)
    check(pg.locator('.grip').count()==0 and 'locked' not in pg.inner_text('#issue-body').lower(),'published newsletter: no grips, no locked sentence'); pg.close()
    # touch drag at 390 wide
    ctx=b.new_context(viewport={'width':390,'height':3200},has_touch=True,is_mobile=True,device_scale_factor=2); pg=ctx.new_page(); open_board(pg)
    cdp=ctx.new_cdp_session(pg)
    check(pg.locator('.grip').first.evaluate("e=>getComputedStyle(e).touchAction")=='none' and pg.locator('.grip').first.bounding_box()['width']>=40,'phone: grip is at least 40px wide and does not scroll the page')
    check(pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth"),'phone: board does not scroll sideways')
    touch_drag(pg,cdp,LIFE,LIB,above=False)
    check(pg.locator('.dropline').count()==1,'phone: drop line shows under a finger drag')
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); pg.wait_for_timeout(250)
    bd=board(pg); check(bd[:2]==[['Community news','0005'],['Community news','0001']] and "to 2nd in Community news." in msg(pg),'phone: a finger drag across sections works %s'%bd)
    touch_drag(pg,cdp,LIFE,LIB,above=True); cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); pg.wait_for_timeout(250)
    check(board(pg)[:2]==[['Community news','0001'],['Community news','0005']],'phone: a finger drag within a section works')
    g=box(pg,'.drow[data-ref="%s"] .grip'%LIFE); pg.touchscreen.tap(g['x']+20,g['y']+22); pg.wait_for_timeout(150)
    check(pg.locator('.gmenu').count()==1 and pg.locator('.gmenu button').first.bounding_box()['height']>=44,'phone: tapping the grip opens the menu with big targets')
    b.close()
print('FAILS:',fails); sys.exit(1 if fails else 0)
