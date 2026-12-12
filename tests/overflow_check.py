# Opens every story detail and every view at 1280, 1024 and 390. Fails if any pill, flag, badge or note is wider than its box,
# or if any element sticks out of its card. Run: python3 tests/overflow_check.py
import os,sys
from playwright.sync_api import sync_playwright
url='file://'+os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs','index.html'))
SCAN='''()=>{const bad=[];
 const boxes=document.querySelectorAll('.chip,.pill,.flag-s,.notebox,.tab,.btn,.ph-icon,.pillgap,.kpi .blk,.errbox,.summary');
 boxes.forEach(e=>{if(!e.offsetParent)return;if(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline')bad.push('text wider than box: '+e.className+' '+(e.textContent||'').trim().slice(0,40))});
 document.querySelectorAll('.card,.story-row,.inner,.notebox,article,details.photo,.sec').forEach(c=>{if(!c.offsetParent)return;const cr=c.getBoundingClientRect();
  c.querySelectorAll('*').forEach(e=>{if(!e.offsetParent||e.closest('select,.vh,.sr'))return;const r=e.getBoundingClientRect();if(r.width&&r.right>cr.right+1&&getComputedStyle(c).overflow==='visible'&&r.left<cr.right)bad.push('sticks out of '+(c.className||c.tagName)+': '+e.tagName+'.'+e.className+' '+(e.textContent||'').trim().slice(0,30))})});
 if(document.documentElement.scrollWidth>window.innerWidth+1)bad.push('page scrolls sideways');
 return [...new Set(bad)].slice(0,8)}'''
fails=[]
def sign(pg,who):
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who',who); pg.evaluate("document.querySelector('#demo-tools').open=false")
with sync_playwright() as p:
    b=p.chromium.launch(args=['--lang=en-GB'])
    for w in (1280,1024,390):
        pg=b.new_page(viewport={'width':w,'height':900},locale='en-GB'); pg.goto(url); pg.wait_for_timeout(300)
        sign(pg,'Ilse Verhoeven'); pg.click('nav [data-view=client]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'client preview',r))
        sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(200)
        r=pg.evaluate(SCAN)
        if r: fails.append((w,'client',r))
        pg.locator('#client-list [data-ask]').first.click(); pg.click('#client-list form button[type=submit]'); r=pg.evaluate(SCAN)
        if r: fails.append((w,'client ask form with error',r))
        pg.fill('#client-list form textarea','Please shorten the first paragraph and check the spelling of every name in the second photo caption.'); pg.click('#client-list form button[type=submit]'); pg.locator('#client-list [data-ok]').first.click(); r=pg.evaluate(SCAN)
        if r: fails.append((w,'client after answers',r))
        sign(pg,'Ilse Verhoeven')
        pg.click('nav [data-view=team]'); pg.click('[data-tab=all]')
        refs=pg.evaluate("[...document.querySelectorAll('.story-row')].map(r=>r.dataset.ref)")
        pg.evaluate("document.querySelector('#others-box')&&(document.querySelector('#others-box').open=true)")
        refs=pg.evaluate("[...document.querySelectorAll('.story-row')].map(r=>r.dataset.ref)")
        for ref in refs:
            pg.evaluate("r=>{document.querySelectorAll('.story-row').forEach(x=>x.open=false);const d=document.querySelector('.story-row[data-ref=\"'+r+'\"]');d.open=true}",ref)
            pg.wait_for_timeout(80)
            r=pg.evaluate(SCAN)
            if r: fails.append((w,'story '+ref,r))
        for v in ['reports','admin']:
            pg.click('nav [data-view=%s]'%v)
            tabs=pg.evaluate("[...document.querySelectorAll('#view-%s .tabs .tab')].map(b=>b.dataset.rt||b.dataset.at)"%v)
            for t in tabs:
                pg.click('#view-%s [data-%s=%s]'%(v,'rt' if v=='reports' else 'at',t)); pg.wait_for_timeout(60)
                pg.evaluate("document.querySelector('#checks-box')&&(document.querySelector('#checks-box').open=true)")
                r=pg.evaluate(SCAN)
                if r: fails.append((w,v+' '+t,r))
        pg.close()
    b.close()
for f in fails: print('FAIL',f)
print('overflow check:','FAILED' if fails else 'all passed')
sys.exit(1 if fails else 0)
