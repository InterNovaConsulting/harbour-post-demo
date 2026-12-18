# Crawl: click every visible button and link for each role at 1280 and fail on any that does nothing visible.
import sys
from playwright.sync_api import sync_playwright
import pathlib
U=(pathlib.Path(__file__).resolve().parent.parent/'docs'/'index.html').as_uri()
ROLES=[('Contributor','aoife.bell@example.com'),('Editor','maren.holt@example.com'),('Approver','jonas.pike@client.example.com'),('Admin','ilse.verhoeven@example.com')]
SNAP="""()=>JSON.stringify([document.body.innerText,[...document.querySelectorAll('details')].map(d=>d.open),document.activeElement&&(document.activeElement.id||document.activeElement.tagName),scrollY,location.href,[...document.querySelectorAll('input,select,textarea')].map(e=>e.type==='checkbox'||e.type==='radio'?e.checked:e.value),[...document.querySelectorAll('[aria-pressed],[aria-expanded],[aria-current]')].map(e=>e.getAttribute('aria-pressed')+e.getAttribute('aria-expanded')+e.getAttribute('aria-current')),document.querySelectorAll('.hidden').length])"""
LIST="""()=>{const out=[];const els=[...document.querySelectorAll('main button, main a[href], main summary, header button, header a[href], nav button, footer a[href], footer summary')].filter(e=>e.offsetParent!==null&&!e.disabled&&!e.closest('.hidden')&&e.getAttribute('aria-current')!=='page'&&e.getAttribute('aria-pressed')!=='true');
els.forEach((e,i)=>{const a=e.tagName==='A'?e.getAttribute('href')||'':'';if(/^(https?:|mailto:|tel:)/.test(a))return;out.push([i,(e.textContent||e.getAttribute('aria-label')||'').trim().slice(0,30),e.id||e.className.toString().slice(0,30)])});return out}"""
CLICK="""(i)=>{const els=[...document.querySelectorAll('main button, main a[href], main summary, header button, header a[href], nav button, footer a[href], footer summary')].filter(e=>e.offsetParent!==null&&!e.disabled&&!e.closest('.hidden')&&e.getAttribute('aria-current')!=='page'&&e.getAttribute('aria-pressed')!=='true');const e=els[i];e.scrollIntoView({block:'center'});return !!e}"""
ROWS="""()=>[...document.querySelectorAll('tbody tr, .chkrow, .pubrow, .nrow, li, .rowlist > *, details > summary')].filter(r=>r.offsetParent).map(r=>{const b=[...r.querySelectorAll('button,a[href]')].filter(x=>x.offsetParent&&!x.classList.contains('chkx')&&!x.closest('form,.decide,.editpanel,.confirmrow')&&x.closest('summary,tr,li,.chkrow,.pubrow,.nrow')===r);return [r.className.toString().slice(0,20),b.length,b.map(x=>x.textContent.trim().slice(0,20))]}).filter(x=>x[1]>1)"""
dead=[]; total=0
with sync_playwright() as p:
    b=p.chromium.launch()
    for role,email in ROLES:
        ctx=b.new_context(viewport={'width':1280,'height':900}); pg=ctx.new_page()
        mode=['base']
        def fresh(view=None):
            pg.goto(U); pg.click('#staff-link'); pg.click('[data-signin="%s"]'%email)
            if view: pg.click('nav [data-view=%s]'%view); pg.wait_for_timeout(80)
            if view and mode[0]=='open':
                sm=pg.locator('main details.story-row:visible > summary, main details.crow:visible > summary, main .igroup:visible > summary').first
                if sm.count(): sm.click(); pg.wait_for_timeout(120)
        fresh(); views=[v.get_attribute('data-view') for v in pg.query_selector_all('nav [data-view]') if v.is_visible()]
        for mode[0] in ['base','open']:
         for view in views:
             fresh(view); items=pg.evaluate(LIST)
             for rw in pg.evaluate(ROWS): dead.append((role,view,'more than one action in a row',str(rw)[:60]))
             for idx,label,ident in items:
                 fresh(view)
                 try:
                     pg.evaluate(CLICK,idx)
                     els=pg.evaluate("(i)=>{const els=[...document.querySelectorAll('main button, main a[href], main summary, header button, header a[href], nav button, footer a[href], footer summary')].filter(e=>e.offsetParent!==null&&!e.disabled&&!e.closest('.hidden')&&e.getAttribute('aria-current')!=='page'&&e.getAttribute('aria-pressed')!=='true');return els[i]?els[i].outerHTML.slice(0,80):''}",idx)
                     before=pg.evaluate(SNAP); pg.locator('main button, main a[href], main summary, header button, header a[href], nav button, footer a[href], footer summary').filter(has_not=pg.locator('.__none')).evaluate_all("(els,i)=>{const v=els.filter(e=>e.offsetParent!==null&&!e.disabled&&!e.closest('.hidden')&&e.getAttribute('aria-current')!=='page'&&e.getAttribute('aria-pressed')!=='true');v[i].click()}",idx)
                     pg.wait_for_timeout(120); after=pg.evaluate(SNAP); total+=1
                     for rw in pg.evaluate(ROWS): dead.append((role,view+'/'+label,'more than one action in a row',str(rw)[:60]))
                     if before==after: dead.append((role,view+'/'+mode[0],label,ident))
                 except Exception as ex:
                     dead.append((role,view,label,'error '+str(ex)[:60]))
        ctx.close()
    b.close()
print('clicked',total)
for d in dead: print('DEAD',d)
print('FAILS:',['%s/%s/%s'%(d[0],d[1],d[2]) for d in dead])
raise SystemExit(1 if dead else 0)
