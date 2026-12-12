# Clicks through the demo page with Playwright. Run: python3 tests/browser_check.py
import sys, os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
shots=os.path.join(root,'screenshots')
errs=[]; fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def shot(pg,name,full=True): pass  # screenshots are taken from a fresh state by tests/screenshots.py
def photos_n(pg,n,text=None):
    pg.wait_for_function("(a)=>{const p=document.querySelectorAll('.photo');return p.length==a[0]&&(!a[1]||p[p.length-1].textContent.includes(a[1]))}",arg=[n,text])
def fill_good(pg):
    pg.fill('#f-name','Test Person'); pg.fill('#f-email','x@example.com'); pg.fill('#f-title','Pier lights')
    pg.fill('#f-story',' '.join(['word']*50))
def fix_photo(pg,i,cap='Lights on the pier',nm='Ann, Bo Lee'):
    d=pg.locator('.photo').nth(i)
    if not d.get_attribute('open')!=None: d.locator('summary').click()
    d.locator('input[data-cap]').fill(cap); d.locator('input[data-cr]').fill('Ann Lee'); d.locator('input[data-nm]').fill(nm)
    if d.locator('[data-consent]').is_visible(): d.locator('[data-consent]').check()
MEASURE='''()=>{
 const r=e=>e.getBoundingClientRect(), R=x=>Math.round(x*2)/2, out={above:[],below:[],label:[],field:[],hint:[]};
 const secs=[...document.querySelectorAll('#form .sec')].slice(0,3);
 secs.forEach((sec,i)=>{const h=sec.querySelector(':scope>h2');const nxt=h.nextElementSibling;out.below.push(R(r(nxt).top-r(h).bottom));
   if(i>0)out.above.push(R(r(sec).top-r(secs[i-1]).bottom));});
 document.querySelectorAll('#form .field>label').forEach(l=>{out.label.push(R(r(l.nextElementSibling).top-r(l).bottom))});
 document.querySelectorAll('#form .field>.hint').forEach(h=>{const inp=h.parentNode.querySelector('input,textarea,select');out.hint.push(R(r(inp).top-r(h).bottom))});
 const t=document.querySelector('#f-title').closest('.field'),st=document.querySelector('#f-story').closest('.field');out.field.push(R(r(st).top-r(t).bottom));
 const f1=document.querySelector('#f-file').closest('.field'),ph=document.querySelector('#photos');
 return out}'''
def tool(pg,kind):
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]'%kind); pg.evaluate("document.querySelector('#demo-tools').open=false")
def run(pg,tag,vw):
    pg.goto(url)
    shot(pg,tag+'-form-empty.png')
    m=pg.evaluate(MEASURE); exp_above=40 if vw>640 else 32
    check(set(m['above'])=={exp_above},tag+': space above every section heading = %s px %s'%(exp_above,m['above']))
    check(set(m['below'])=={12},tag+': space below every heading = 12 px %s'%m['below'])
    check(set(m['label'])=={8},tag+': label to field = 8 px %s'%m['label'])
    check(set(m['hint'])=={8} and len(m['hint'])==1,tag+': only one hint (story text), sitting 8 px above its box %s'%m['hint'])
    check(pg.get_attribute('#f-email','placeholder') is None and pg.locator('#f-name ~ .hint, #f-email ~ .hint, #f-title ~ .hint').count()==0,tag+': no hints or placeholders on obvious fields')
    check(set(m['field'])=={24},tag+': field to field = 24 px %s'%m['field'])
    gl=pg.evaluate("document.body.innerText.toLowerCase()")
    check('demo' not in gl.replace('demo tools',''),tag+': no demo wording on screen outside Demo tools')
    check(pg.is_disabled('#send'),tag+': send starts off')
    # alignment of name and email boxes
    a=pg.evaluate("[document.querySelector('#f-name').getBoundingClientRect().top,document.querySelector('#f-email').getBoundingClientRect().top,document.querySelector('#f-name').getBoundingClientRect().height,document.querySelector('#f-email').getBoundingClientRect().height]")
    if vw>700: check(a[0]==a[1] and a[2]==a[3],tag+': name and email boxes aligned %s'%a)
    tool(pg,'sharp'); photos_n(pg,1)
    tool(pg,'blur'); photos_n(pg,2,'Too blurry')
    tool(pg,'tiny'); photos_n(pg,3,'too small')
    open('/tmp/x.heic','wb').write(b'\x00\x00\x00\x18ftypheic'+b'\0'*20)
    pg.set_input_files('#f-file','/tmp/x.heic'); photos_n(pg,4)
    open('/tmp/x.txt','wb').write(b'hello world, not an image')
    pg.set_input_files('#f-file','/tmp/x.txt'); photos_n(pg,5)
    check(pg.locator('.photo[open]').count()==1,tag+': only the first photo needing fixes is open')
    check(pg.locator('.photo > summary .pill.bad').count()==5,tag+': every photo has a one-line status')
    check('passed' in pg.text_content('.photo[open]') and pg.locator('.photo[open] .checks li.ok').count()==1,tag+': OK checks collapse to one line')
    t=pg.text_content('.photo:nth-of-type(2)'); check('Too blurry' in t and 'Fix:' in t,tag+': blur problem has Fix')
    check('HEIC' in pg.text_content('.photo:nth-of-type(4)') and 'Most Compatible' in pg.text_content('.photo:nth-of-type(4)'),tag+': HEIC clear message')
    check(pg.is_disabled('#send'),tag+': send off with errors')
    check(pg.locator('#summary li').count()==3 and 'Show all' in pg.inner_text('#summary'),tag+': summary shows first 3')
    shot(pg,tag+'-form-errors.png')
    pg.click('#more'); check(pg.locator('#summary li').count()>3,tag+': Show all expands')
    for i in range(4): pg.locator('.photo').last.locator('summary').click() if False else None
    for i in range(4):
        d=pg.locator('.photo').last; d.evaluate("e=>e.open=true"); d.locator('[data-remove]').click()
    photos_n(pg,1)
    fill_good(pg); pg.fill('#f-email','nope'); check(pg.is_disabled('#send'),tag+': bad email blocks')
    pg.fill('#f-email','x@example.com'); pg.fill('#f-story','Too short.'); check('only' in pg.inner_text('#summary'),tag+': short story named')
    pg.fill('#f-story',' '.join(['word']*50))
    pg.locator('.photo').first.evaluate("e=>e.open=true")
    fix_photo(pg,0)
    check(pg.is_disabled('#send'),tag+': send off until names re-read')
    check(pg.is_visible('#names-panel') and 'Only one word' in pg.inner_text('#names-list'),tag+': names list with note')
    pg.check('#f-reread'); check(pg.is_enabled('#send'),tag+': send on when fixed')
    tool(pg,'blur'); photos_n(pg,2,'Too blurry')
    check(pg.is_disabled('#send'),tag+': unconfirmed blur blocks')
    d=pg.locator('.photo').nth(1); 
    if d.get_attribute('open') is None: d.locator('summary').click()
    d.locator('input[data-cap]').fill('Fog on the water'); d.locator('input[data-cr]').fill('Ann Lee'); d.locator('input[data-nm]').fill('No people')
    d.locator('[data-blur]').check(); 
    if not pg.is_checked('#f-reread'): pg.check('#f-reread')
    check(pg.is_enabled('#send'),tag+': send on after blur confirmed')
    check('Flagged for the team' in pg.text_content('.photo:nth-of-type(2)'),tag+': blur flagged')
    shot(pg,tag+'-form-ready.png')
    pg.dblclick('#send'); pg.wait_for_selector('#thanks-ref',state='visible')
    ref=pg.inner_text('#thanks-ref'); check(ref.startswith('HP-2026'),tag+': thank-you '+ref)
    pg.wait_for_timeout(1500)
    n=pg.evaluate('window.__demo.getSubs().length'); check(n==9,tag+': double click made one submission (%d)'%n)
    shot(pg,tag+'-thanks.png')
    return ref
errs_ok=lambda m: m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':1280,'height':900})
    pg.on('console',lambda m: errs.append(m.text) if errs_ok(m) else None); pg.on('pageerror',lambda e: errs.append(str(e)))
    ref=run(pg,'desktop',1280)
    pg.click('nav [data-view=team]')
    check('What needs you' in pg.inner_text('#needs'),'needs box'); check(pg.get_attribute('[data-tab=New]','aria-pressed')=='true','New tab first')
    pg.click('[data-tab=all]')
    check(ref in pg.text_content('#list'),'new submission on dashboard')
    check('Repeat' in pg.inner_text('#list') and 'Photo' in pg.inner_text('#list'),'flags shown')
    check('UTC' not in pg.inner_text('.story-row summary'),'no UTC in row')
    rects=pg.evaluate("[...document.querySelectorAll('.story-row')].filter(r=>!r.open).map(r=>{const q=x=>r.querySelector(x).getBoundingClientRect();return [Math.round(r.getBoundingClientRect().right),Math.round(q('summary .chip').width),Math.round(q('summary .chip').left),Math.round(q('summary .flag-s').left),Math.round(r.querySelector('summary').getBoundingClientRect().height)]})")
    check(len({tuple(x) for x in rects})==1,'rows share right edge, pill, flag column, height')
    pg.click('[data-tab=Selected]'); check(pg.locator('#list>.story-row').count()==2,'Selected tab gives 2')
    pg.click('[data-tab=all]'); pg.evaluate("document.querySelector('#filters-box').open=true"); pg.check('#frep'); check(pg.locator('.story-row').count()==4,'repeat filter gives 4'); pg.uncheck('#frep')
    pg.click('.story-row[data-ref="HP-202612-0001"] summary'); pg.wait_for_timeout(200); pg.click('.story-row[data-ref="HP-202612-0002"] summary'); pg.wait_for_timeout(300)
    check(pg.locator('.story-row[open]').count()==1,'one story open at a time')
    pg.click('.story-row[data-ref="HP-202612-0006"] summary'); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Rhea Lindqvist'); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.select_option('[data-st="HP-202612-0006"]','Selected')
    pg.evaluate("document.querySelector('.story-row[data-ref=HP-202612-0006]').open=true;document.querySelector('.story-row[data-ref=HP-202612-0006] .logbox').open=true")
    t=pg.inner_text('[data-ref="HP-202612-0006"] .logt'); check('Rhea Lindqvist' in t and 'New to Selected' in t and 'When (UTC)' in t,'log table records who and when')
    shot(pg,'desktop-team.png')
    cen=pg.evaluate("[...document.querySelectorAll('.logt th,.logt td')].every(e=>getComputedStyle(e).verticalAlign==='middle') && [...document.querySelectorAll('.tab,.story-row .chip,.btn')].every(e=>{const c=getComputedStyle(e);return c.alignItems==='center'}) && [...document.querySelectorAll('.logt th')].every(e=>e.getBoundingClientRect().height<60)")
    check(cen,'table cells, pills, tabs and buttons are vertically centred; headings stay short')
    pg.click('nav [data-view=client]'); t=pg.inner_text('#client-list')
    check('Boxing Day' in t and 'harbour wall' not in t.lower() and '@' not in t,'client sees selected only, no emails')
    shot(pg,'desktop-client.png')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    pg.click('nav [data-view=admin]'); pg.click('[data-at=checks]'); pg.uncheck('#s-open')
    pg.click('nav [data-view=form]'); check(pg.is_visible('#closed') and pg.is_disabled('#send'),'off switch closes form')

    # ---- roles, reports, admin ----
    pg.click('nav [data-view=reports]')
    t=pg.inner_text('#r-body'); check('selected stor' in t and 'pages' in t and 'Decision it supports' in t,'reports open with plain words and the decision')
    pg.click('[data-rt=deadline]'); check('At risk' in pg.inner_text('#r-body'),'deadline report shows At risk')
    pg.click('[data-rt=consent]'); check('Update' not in pg.inner_text('#r-body') and 'Decision it supports' in pg.inner_text('#r-body'),'consent report opens')
    pg.click('nav [data-view=admin]'); pg.click('[data-at=issues]'); pg.fill('#i-name','January 2027 issue'); pg.fill('#i-dl','01/01/2020'); pg.fill('#i-pg','0'); pg.click('#f-issue button')
    t=pg.inner_text('#a-body'); check('already an issue' in t and 'in the past' in t and 'whole number' in t and 'Fix:' in t,'admin issue form shows plain Fix messages')
    pg.click('[data-at=checks]'); check(pg.locator('#a-body table tbody tr').count()==9,'data checks list has 9 checks')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Sam Calder'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    check(pg.locator('nav [data-view=admin]').is_hidden() and pg.locator('nav [data-view=client]').is_hidden(),'editorial team does not see Admin or Client view')
    pg.click('nav [data-view=team]'); pg.click('[data-tab=all]'); pg.click('.story-row[data-ref="HP-202612-0008"] summary'); pg.wait_for_timeout(200)
    check(pg.evaluate("[...document.querySelectorAll('[data-st=\"HP-202612-0008\"] option')].filter(o=>o.textContent.startsWith('Selected')).every(o=>o.disabled)"),'editorial team cannot set Selected')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Jonas Pike'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    check(pg.locator('nav [data-view=team]').is_hidden() and pg.locator('nav [data-view=client]').is_visible(),'client team sees only Client view')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false")


    pg.click('nav [data-view=reports]')
    r=pg.evaluate("[...document.querySelectorAll('#r-tabs .tab')].map(b=>[b.textContent,b.scrollWidth>b.clientWidth+1,Math.round(b.getBoundingClientRect().width),Math.round(b.getBoundingClientRect().height)])")
    check(all(not x[1] for x in r) and len({x[2] for x in r})==1 and len({x[3] for x in r})==1,'report tabs: one line, equal width and height %s'%r)
    pg.click('nav [data-view=admin]')
    r=pg.evaluate("[...document.querySelectorAll('#a-tabs .tab')].map(b=>[b.textContent,b.scrollWidth>b.clientWidth+1,Math.round(b.getBoundingClientRect().width)])")
    check(all(not x[1] for x in r) and len({x[2] for x in r})==1,'admin tabs: one line, equal width %s'%r)
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Jonas Pike'); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.click('nav [data-view=client]'); pg.wait_for_timeout(300)
    check(pg.evaluate("[...document.querySelectorAll('#client-list .thumbwrap')].every(w=>w.classList.contains('missing')?getComputedStyle(w.querySelector('.ph-icon')).display!=='none':(w.querySelector('img').getAttribute('src').startsWith('assets/photos/')&&w.querySelector('img').naturalWidth>=1000&&getComputedStyle(w.querySelector('img')).objectFit==='cover'))"),'story photos load from docs/assets/photos with cover cropping')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    # ---- same-size fields within a block ----
    SAME="""()=>{const bad=[];document.querySelectorAll('#a-body form, #a-body .card, #view-team .inner, #view-team .filters, #reports, #view-reports .sec').forEach(b=>{const f=[...b.querySelectorAll('input:not([type=checkbox]):not([type=radio]):not([type=hidden]),select')].filter(e=>e.offsetParent);if(f.length<2)return;const w=new Set(f.map(e=>Math.round(e.getBoundingClientRect().width))),h=new Set(f.map(e=>Math.round(e.getBoundingClientRect().height)));if(w.size>1||h.size>1)bad.push((b.id||b.className)+' '+[...w]+' / '+[...h])});return bad}"""
    for tab in ['issues','cats','team','checks']:
        pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false")
        pg.click('nav [data-view=admin]'); pg.click('[data-at=%s]'%tab)
        r=pg.evaluate(SAME); check(not r,'admin %s: fields in a block share one width and height %s'%(tab,r))
    pg.click('nav [data-view=team]'); pg.click('[data-tab=all]'); pg.click('.story-row[data-ref="HP-202612-0001"] summary'); pg.wait_for_timeout(200)
    r=pg.evaluate(SAME); check(not r,'team detail: fields share one width and height %s'%r)

    # ---- client approval ----
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('#reset')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    pg.click('nav [data-view=client]')
    check('Previewing the client view' in pg.inner_text('#client-preview') and pg.locator('#client-list [data-ok]').first.is_disabled() and 'Only the client team can approve' in pg.inner_text('#client-list'),'admin preview: banner, disabled buttons and hint')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Jonas Pike'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    check(pg.locator('#client-list [data-ok]').first.is_enabled() and pg.locator('#client-preview').inner_text().strip()=='' ,'client team: working buttons, no preview banner')
    check('0 of 2 stories approved. 2 waiting.' in pg.inner_text('#client-intro'),'summary starts at 0 of 2')
    pg.locator('#client-list [data-ask]').first.click(); pg.click('#client-list form button[type=submit]')
    check('Please say what should change' in pg.inner_text('#client-list') and 'Fix:' in pg.inner_text('#client-list'),'change with no comment shows Problem and Fix')
    pg.fill('#client-list form textarea','Please shorten the first paragraph'); pg.click('#client-list form button[type=submit]')
    check('Change asked' in pg.inner_text('#client-list') and 'Please shorten the first paragraph' in pg.inner_text('#client-list'),'change asked shows pill and comment')
    pg.locator('#client-list [data-ok]').first.click()
    check('All stories approved' not in pg.inner_text('#client-intro') and '1 of 2 stories approved' in pg.inner_text('#client-intro'),'summary shows 1 of 2 approved')
    pg.locator('#client-list [data-undo]').first.click(); pg.locator('#client-list [data-ok]').first.click()
    check('All stories approved. The editorial team can lay out the issue.' in pg.inner_text('#client-intro'),'all approved message')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.select_option('#who','Ilse Verhoeven'); pg.evaluate("document.querySelector('#demo-tools').open=false")
    pg.click('nav [data-view=team]'); pg.click('[data-tab=Selected]'); check(pg.locator('.story-row .flag-s',has_text='Client approved').count()==2,'editorial rows show Client approved')
    pg.click('.story-row summary >> nth=0'); pg.wait_for_timeout(200); check('Client approved' in pg.inner_text('.story-row[open] .inner'),'editorial detail shows the client answer')
    pg.click('nav [data-view=reports]'); pg.click('[data-rt=status]'); check('Client answers on selected stories' in pg.inner_text('#r-body') and 'Approved' in pg.inner_text('#r-body'),'story progress report shows client answers')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('#reset')
    # phone
    m=b.new_page(viewport={'width':390,'height':844})
    m.on('console',lambda x: errs.append(x.text) if errs_ok(x) else None); m.on('pageerror',lambda e: errs.append(str(e)))
    run(m,'phone',390)
    check(not m.evaluate('document.documentElement.scrollWidth>window.innerWidth'),'no sideways scroll (form/thanks)')
    m.click('nav [data-view=team]'); m.click('[data-tab=all]'); shot(m,'phone-team.png')
    check(not m.evaluate('document.documentElement.scrollWidth>window.innerWidth'),'no sideways scroll (team)')
    check(not m.evaluate("[...document.querySelectorAll('.story-row .t')].some(e=>e.scrollHeight>e.clientHeight+1)"),'phone titles wrap fully, not clipped')
    m.click('nav [data-view=client]'); m.click('nav [data-view=team]'); m.click('[data-tab=Selected]'); m.click('nav [data-view=client]'); shot(m,'phone-client.png')
    check(not errs,'no console errors '+str(errs))
    b.close()
print('FAILS:',fails); sys.exit(1 if fails else 0)
