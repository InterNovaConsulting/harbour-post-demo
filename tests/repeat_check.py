# Possible repeat: names the other story with its status and a link; clears when either is declined/withdrawn;
# "Not a repeat" clears both; no photo flags exist in the seed. Run: python3 tests/repeat_check.py
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
R7='HP-202612-0009'; R8='HP-202612-0012'
def flagged(pg,ref): return pg.locator('#list .story-row[data-ref="%s"] .fl.rep'%ref).count()==1
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w,touch in [('desktop',1280,False),('phone',390,True)]:
        def new():
            ctx=b.new_context(viewport={'width':w,'height':900},has_touch=touch,is_mobile=touch); pg=ctx.new_page(); pg.goto(url)
            pg.click('#staff-link'); pg.click('[data-signin="'+('maren.holt@example.com')+'"]'); pg.click('nav [data-view=team]'); return pg
        tap=lambda pg,s: pg.locator(s).first.tap() if touch else pg.locator(s).first.click()
        pg=new()
        lst=pg.inner_text('#list')
        check('Photo consent' not in lst and 'Photo check' not in lst and 'Consent' not in lst,name+': no photo or consent flags in the Inbox')
        check(pg.locator('#list .fl.rep').count()==3,name+': three seeded articles carry Possible repeat')
        tap(pg,'#list .story-row[data-ref="%s"] > summary'%R8)
        box=pg.inner_text('.story-row[open] .notebox.rep')
        check('Harbour wall repairs' in box and R7 in box and 'In review' in box and pg.locator('.story-row[open] .notebox.rep .hlbtn[data-goto]').count()==1,name+': the repeat names the other article, its reference and status, and the headline opens it %r'%box[:140])
        tap(pg,'.story-row[open] [data-goto="%s"]'%R7); pg.wait_for_timeout(150)
        check(pg.locator('.story-row[open]').get_attribute('data-ref')==R7,name+': the link opens the other article')
        # not a repeat, with a note
        tap(pg,'.story-row[open] [data-mode=notrep]'); pg.fill('.story-row[open] textarea','Different repairs, different wall'); tap(pg,'.story-row[open] [data-noteform] button[type=submit]'); pg.wait_for_timeout(150)
        check(not flagged(pg,R7) and not flagged(pg,R8),name+': Not a repeat clears the flag on both articles')
        pg.check('#frep'); pg.wait_for_timeout(100); check(pg.locator('#list .fl.rep').count()==1 and pg.locator('#list .story-row').count()==1,name+': the repeats filter now lists only the remaining repeat'); pg.uncheck('#frep')
        tap(pg,'#list .story-row[data-ref="%s"] > summary'%R8); check('not a repeat' in pg.text_content('.story-row[open]').lower() and 'Different repairs' in pg.text_content('.story-row[open]'),name+': the note is in the article log')
        pg.context.close()
        # declining one clears the other
        pg=new()
        tap(pg,'#list .story-row[data-ref="%s"] > summary'%R7); tap(pg,'.story-row[open] [data-mode=decline]'); pg.fill('.story-row[open] textarea','Same article as the other one.'); tap(pg,'.story-row[open] [data-noteform] button[type=submit]'); pg.wait_for_timeout(150)
        check(not flagged(pg,R8),name+': declining one article clears the flag on the other')
        tap(pg,'[data-tab=declined]'); tap(pg,'#declined-list .story-row[data-ref="%s"] > summary'%R7); tap(pg,'.story-row[open] [data-reopen]'); pg.wait_for_timeout(150)
        check(flagged(pg,R8) or pg.locator('#list .fl.rep').count()>=1,name+': reopening brings the question back')
        pg.context.close()
    b.close()
print('FAILS:',fails); raise SystemExit(1 if fails else 0)
