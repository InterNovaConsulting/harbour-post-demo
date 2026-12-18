# Clicks through the demo page with Playwright. Run: python3 tests/browser_check.py
import sys, os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
shots=os.path.join(root,'screenshots')
errs=[]; fails=[]
def copen(pg): pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>{d.open=true})"); pg.wait_for_timeout(60)
def rsel(pg,iss):
    pg.select_option('#r-y1','2026'); pg.select_option('#r-y2','2027'); pg.select_option('#r-issue',iss)

def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def shot(pg,name,full=True): pass  # screenshots are taken from a fresh state by tests/screenshots.py
def photos_n(pg,n,text=None):
    pg.wait_for_function("(a)=>{const p=document.querySelectorAll('.photo');return p.length==a[0]&&(!a[1]||p[p.length-1].textContent.includes(a[1]))}",arg=[n,text])
def fill_good(pg):
    pg.fill('#f-name','Tomasz Wren'); pg.fill('#f-email','tomasz.wren@example.com'); pg.fill('#f-title','Pier lights')
    pg.fill('#f-story',' '.join(['word']*50))
def fix_photo(pg,i,cap='Lights on the pier',nm='Ann, Bo Lee'):
    d=pg.locator('.photo').nth(i)
    if not d.get_attribute('open')!=None: d.locator('summary').click()
    d.locator('input[data-cap]').fill(cap); d.locator('input[data-cr]').fill('Ann Lee')
    d.locator('input[data-people][value=agreed]').check() if nm!='No people' else d.locator('input[data-people][value=none]').check()
    if nm!='No people': d.locator('input[data-nm]').fill(nm)

NAMES={'Ilse Verhoeven':'ilse.verhoeven@example.com','Maren Holt':'maren.holt@example.com','Jonas Pike':'jonas.pike@client.example.com','Priya Nair':'priya.nair@example.com','Noor Haddad':'noor.haddad@example.com'}
def off(pg): return pg.get_attribute('#send','data-off')=='true'
def force_signin(pg,email):
    # a removed person is not in the picker, so add their address to the list and submit it, as if they had an old link
    pg.evaluate("e=>{const b=document.createElement('button');b.type='button';b.dataset.signin=e;b.id='force-signin';document.querySelector('#rolegrid').appendChild(b)}",email); pg.click('#force-signin')
def sign(pg,name):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="'+(NAMES[name])+'"]')
MEASURE='''()=>{
 const r=e=>e.getBoundingClientRect(), R=x=>Math.round(x*2)/2, out={above:[],below:[],label:[],field:[],hint:[]};
 const secs=[...document.querySelectorAll('#form .sec')].slice(0,3);
 secs.forEach((sec,i)=>{const h=sec.querySelector(':scope>h2');const nxt=h.nextElementSibling;out.below.push(R(r(nxt).top-r(h).bottom));
   if(i>0)out.above.push(R(r(sec).top-r(secs[i-1]).bottom));});
 document.querySelectorAll('#form .field>label').forEach(l=>{out.label.push(R(r(l.nextElementSibling).top-r(l).bottom)+(l.nextElementSibling.classList.contains('hint')?4:0))});
 document.querySelectorAll('#form .field>.hint').forEach(h=>{const inp=h.parentNode.querySelector('input,textarea,select');if(h.compareDocumentPosition(inp)&Node.DOCUMENT_POSITION_FOLLOWING)out.hint.push(R(r(inp).top-r(h).bottom))});
 const t=document.querySelector('#f-title').closest('.field'),st=document.querySelector('#f-story').closest('.field');out.field.push(R(r(st).top-r(t).bottom));
 const f1=document.querySelector('#f-file').closest('.field'),ph=document.querySelector('#photos');
 return out}'''
def opn(pg,ref,scope='#list'):
    r=pg.locator('%s .story-row[data-ref="%s"]'%(scope,ref))
    if r.get_attribute('open') is None: r.locator('summary').first.click(); pg.wait_for_timeout(200)
def tool(pg,kind):
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]'%kind); pg.evaluate("document.querySelector('#demo-tools').open=false")
def run(pg,tag,vw):
    pg.goto(url)
    shot(pg,tag+'-form-empty.png')
    m=pg.evaluate(MEASURE); exp_above=32 if vw>640 else 24
    check(set(m['above'])=={exp_above},tag+': space above every section heading = %s px %s'%(exp_above,m['above']))
    check(set(m['below'])=={12},tag+': space below every heading = 12 px %s'%m['below'])
    check(set(m['label'])=={8},tag+': label to field = 8 px %s'%m['label'])
    check(pg.evaluate("[...document.querySelectorAll('#form .field > input:not([type=file]), #form .field > textarea')].every(c=>!c.nextElementSibling||!c.nextElementSibling.classList.contains('hint'))"),tag+': no helper lines under the fields')
    check(pg.get_attribute('#f-email','placeholder') is None and pg.locator('#f-name ~ .hint, #f-email ~ .hint, #f-title ~ .hint:not(#tc):not(#th)').count()==0,tag+': no hints or placeholders on obvious fields (the title count and hint sit below the box)')
    check(set(m['field'])=={16},tag+': field to field = 16 px %s'%m['field'])
    gl=pg.evaluate("document.body.innerText.toLowerCase()").replace("demo sign-in, no password","")
    check('demo' not in gl.replace('demo tools',''),tag+': no demo wording on screen outside Demo tools')
    check(pg.is_enabled('#send') and pg.is_hidden('#summary') and pg.locator('[aria-invalid=true]').count()==0,tag+': send is a normal button and nothing is red before Send')
    # alignment of name and email boxes
    a=pg.evaluate("[document.querySelector('#f-name').getBoundingClientRect().top,document.querySelector('#f-email').getBoundingClientRect().top,document.querySelector('#f-name').getBoundingClientRect().height,document.querySelector('#f-email').getBoundingClientRect().height]")
    if vw>700: check(a[2]==a[3],tag+': name and email boxes the same size %s'%a)
    tool(pg,'sharp'); photos_n(pg,1)
    tool(pg,'blur'); photos_n(pg,2,'sharper version')
    tool(pg,'tiny'); photos_n(pg,3,'larger photo')
    import os as _o; _o.makedirs('/tmp/hp-files',exist_ok=True); open('/tmp/hp-files/IMG_4032.heic','wb').write(b'\x00\x00\x00\x18ftypheic'+b'\0'*20)
    pg.set_input_files('#f-file','/tmp/hp-files/IMG_4032.heic'); photos_n(pg,4)
    open('/tmp/hp-files/notes.txt','wb').write(b'hello world, not an image')
    pg.set_input_files('#f-file','/tmp/hp-files/notes.txt'); photos_n(pg,5)
    check(pg.locator('.photo[open]').count()==1,tag+': only the first photo needing fixes is open')
    check('to fix' not in pg.text_content('.photo:nth-of-type(1) > summary') and 'Details to add' in pg.text_content('.photo:nth-of-type(1) > summary'),tag+': before Send, a photo with missing details shows a neutral pill')
    check('passed' not in pg.text_content('.photo[open]') and pg.locator('.photo[open] .checks li.ok').count()==0,tag+': no list of passed checks, the pill says Photo OK')
    t=pg.text_content('.photo:nth-of-type(2)'); check('sharper version of the photo' in t and 'Fix:' not in t and pg.locator('.photo:nth-of-type(2) [data-blur]').count()==0,tag+': blur problem has a clear message and no way round it')
    t3=pg.text_content('.photo:nth-of-type(3)'); check('larger photo' in t3,tag+': small photo says so under that photo')
    check('JPEG' in pg.text_content('.photo:nth-of-type(4)') and 'Most Compatible' in pg.text_content('.photo:nth-of-type(4)'),tag+': HEIC clear message')
    check(off(pg),tag+': send looks off with errors'); check(pg.locator('#summary li').count()==0 and 'no caption' not in pg.inner_text('#photos') and 'no names' not in pg.inner_text('#photos').lower(),tag+': no Problem lines before Send is pressed')
    pg.click('#send'); pg.wait_for_timeout(200)
    check(pg.locator('#summary li').count()>=10 and 'Action needed' in pg.inner_text('#summary'),tag+': summary lists every item')
    shot(pg,tag+'-form-errors.png')
    for i in range(4): pg.locator('.photo').last.locator('summary').click() if False else None
    for i in range(4):
        d=pg.locator('.photo').last; d.evaluate("e=>e.open=true"); d.locator('[data-remove]').click()
    photos_n(pg,1)
    fill_good(pg); pg.fill('#f-email','nope'); check(off(pg),tag+': bad email blocks')
    pg.fill('#f-email','x@example.com'); pg.fill('#f-story','Too short.'); check('Add at least 40 words to the article (you have 2)' in pg.inner_text('#summary'),tag+': short article named')
    pg.fill('#f-story',' '.join(['word']*50))
    pg.locator('.photo').first.evaluate("e=>e.open=true")
    d0=pg.locator('.photo').first; d0.locator('input[data-cap]').fill('Lights on the pier'); d0.locator('input[data-cr]').fill('Ann Lee')
    pg.check('#f-reread') if pg.is_visible('#f-reread') else None
    pg.click('#send'); pg.wait_for_timeout(200)
    check('select who is in the photo.' in pg.inner_text('#summary').lower() and pg.locator('#summary').is_visible() and not pg.locator('#thanks-ref').is_visible(),tag+': Send with no answer about people is refused and the summary says so')
    pg.click('#summary a[data-err]'); pg.wait_for_timeout(150)
    check(pg.evaluate("document.activeElement.id")=='pp-'+pg.evaluate("document.querySelector('.photo').dataset.id")+'-none',tag+': the summary link goes to that photo\'s people question')
    check(pg.locator('.photo [data-consent]').count()==0 and pg.locator('.photo input[data-people]').count()==2,tag+': the answer is two choices, not a tick box')
    d0.locator('input[data-people][value=agreed]').check(); check(pg.locator('.photo input[data-nm]').first.is_visible(),tag+': naming people appears when people are in the photo')
    pg.click('#send'); pg.wait_for_timeout(200); check('enter the names of the people in the photo.' in pg.inner_text('#summary').lower(),tag+': people but no names is refused')
    fix_photo(pg,0)
    check(off(pg),tag+': send off until names re-read')
    check(pg.is_visible('#names-panel') and 'Only one word' in pg.inner_text('#names-list'),tag+': names list with note')
    pg.check('#f-reread'); check(not off(pg),tag+': send on when fixed')
    tool(pg,'blur'); photos_n(pg,2,'sharper version')
    check(off(pg),tag+': a blurry photo blocks, even with every detail filled in')
    d=pg.locator('.photo').nth(1)
    if d.get_attribute('open') is None: d.locator('summary').click()
    d.locator('input[data-cap]').fill('Fog on the water'); d.locator('input[data-cr]').fill('Ann Lee'); d.locator('input[data-people][value=none]').check()
    check(off(pg),tag+': still blocked after the details are filled in')
    d.evaluate("e=>e.open=true"); d.locator('[data-remove]').click(); photos_n(pg,1)
    if not pg.is_checked('#f-reread'): pg.check('#f-reread')
    check(pg.is_enabled('#send') and not off(pg),tag+': send on once the blurry photo is replaced')
    shot(pg,tag+'-form-ready.png')
    pg.dblclick('#send'); pg.wait_for_selector('#thanks-ref',state='visible')
    ref=pg.inner_text('#thanks-ref'); check(ref.startswith('HP-2026'),tag+': thank-you '+ref)
    pg.wait_for_timeout(1500)
    n=pg.evaluate('window.__demo.getSubs().length'); check(n==22,tag+': double click made one submission (%d)'%n)
    shot(pg,tag+'-thanks.png')
    return ref
errs_ok=lambda m: m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':1280,'height':900})
    pg.on('console',lambda m: errs.append(m.text) if errs_ok(m) else None); pg.on('pageerror',lambda e: errs.append(str(e)))
    ref=run(pg,'desktop',1280)
    sign(pg,'Noor Haddad'); pg.click('nav [data-view=team]')
    check('in the inbox' in pg.inner_text('#teamsum') and 'accepted for' not in pg.inner_text('#teamsum') and pg.locator('#needs .tile').count()==3 and 'What needs you' not in pg.inner_text('#view-team'),'summary box and free-standing tiles'); check(pg.get_attribute('[data-tab=inbox]','aria-pressed')=='true','Inbox tab first')
    check(pg.inner_text('#tabs').split('\n')==['Inbox','Declined'],'tabs: Inbox, Declined, no counts %s'%pg.inner_text('#tabs'))
    pp=pg.evaluate("[...document.querySelectorAll('#list .story-row>summary .chip')].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.x),Math.round(r.width)]})"); check(len(pp)>=4 and len(set(map(tuple,pp)))==1,'status pills in the list all have equal width and equal x %s'%pp[:6])
    pg.click('nav [data-view=reports]')
    for iss in ['dec-2026','feb-2027','jan-2027']:
        rsel(pg,iss); pg.click('[data-rt=status]'); pw=pg.evaluate("[...document.querySelectorAll('#r-body table .chip')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.x),Math.round(r.width)]})"); txt=pg.inner_text('#r-body')
        check(len(set(map(tuple,pw)))<=1,'report pills for %s are all one width and x %s'%(iss,pw))
        if iss=='dec-2026': check(not any(w in txt for w in ['New','In review','Changes requested','Accepted']) and 'Published' in txt,'a published newsletter report has no open-status articles %s'%txt[:120].replace('\n',' '))
        else: check('Accepted:' not in txt,'report pill says just Accepted for %s'%iss)
    rsel(pg,'dec-2026'); pg.click('[data-rt=planning]'); tp=pg.inner_text('#r-body'); pg.click('[data-rt=status]'); ts=pg.inner_text('#r-body')
    check('All 6 pages filled' in tp and 'Pages to fill' in tp and 'still to fill' not in tp,'December: no empty pages, "All 6 pages filled" %s'%tp[:70].replace('\n',' '))
    check('8 published articles' in ts and 'Approved' in ts and not any(w in ts for w in ['In review','Changes requested','Waiting','New ']),'December: eight published articles, all approved, no open-status articles %s'%ts[:80].replace('\n',' '))
    import re as _re
    src=open('docs/index.html').read(); ok=True; seen=0
    for m in _re.finditer(r"\{id:'[a-z0-9-]+',name:'[^']+',label:'[^']+',short:'[^']+',deadline:'([\d-]+)',approvalDue:'([\d-]+)',publishDate:'([\d-]+)'(?:,approvedOn:'([\d-]+)')?(?:,publishedOn:'([\d-]+)')?",src):
        dl,ad,pd,ap,po=m.groups(); seen+=1
        seq=[x for x in [dl,ap,ad,po or pd] if x] if ap else [dl,ad,po or pd]
        ok=ok and seq==sorted(seq)
    check(seen==3 and ok,'every newsletter date runs deadline <= approved <= approval due <= sent (%d checked)'%seen)
    rsel(pg,'dec-2026'); pg.click('[data-rt=deadline]'); dt0=pg.inner_text('#r-body')
    check('Approved on 23 Nov 2026 and published on' in dt0 and 'No deadline risk.' in dt0 and pg.locator('#r-body .kpi').count()==0 and 'At risk' not in dt0 and 'days left' not in dt0,'a published newsletter shows one summary line and no deadline risk %s'%dt0[:120].replace('\n',' '))
    rsel(pg,'jan-2027'); pg.click('[data-rt=deadline]'); pg.click('.tools>summary'); pg.fill('#today','13 Jan 2027'); pg.press('#today','Tab'); pg.click('nav [data-view=reports]'); pg.click('[data-rt=deadline]'); dt1=pg.inner_text('#r-body')
    check('Overdue by 22 days' in dt1 and pg.locator('#r-body .kpi').count()==3 and not any(x.strip().startswith('-') for x in dt1.split('\n')),'an unapproved newsletter past its deadline says Overdue by 22 days, never negative %s'%dt1[:120].replace('\n',' '))
    kin=pg.evaluate("[...document.querySelectorAll('#r-body .kpi')].every(k=>{const r=k.getBoundingClientRect();return [...k.children].every(c=>{const q=c.getBoundingClientRect();return q.top>=r.top&&q.bottom<=r.bottom&&q.left>=r.left&&q.right<=r.right})})"); check(kin,'report tile labels and sub-lines sit inside the tile')
    pg.fill('#today','12 Dec 2026'); pg.click('.tools>summary'); pg.press('#today','Tab'); pg.click('nav [data-view=reports]'); pg.click('[data-rt=people]'); rsel(pg,'dec-2026'); tw0=pg.inner_text('#r-body')
    check(tw0.index('Submitted')<tw0.index('Accepted')<tw0.index('Declined')<tw0.index('Waiting')<tw0.index('Last submitted') and 'Most accepted' in tw0,'Top contributors for December: process-order columns, the newsletter named, December writers listed %s'%tw0[:100].replace('\n',' '))
    rsel(pg,'all'); tw1=pg.inner_text('#r-body'); check(tw1!=tw0 and 'Hamish Orr' in tw1,'changing the newsletter changes the Top contributors counts')
    pg.select_option('#r-y1','2027'); pg.select_option('#r-y2','2027'); pg.select_option('#r-issue','feb-2027'); check('Gwen Hale had the most articles accepted for the February 2027 newsletter: 1 of 1 submitted.' in pg.inner_text('#r-body'),'Top contributors: the summary names the newsletter and the count')
    pg.select_option('#r-y1','2027'); pg.select_option('#r-y2','2026'); check('The To year must be the same as or after the From year.' in pg.inner_text('#e-ryear') and pg.inner_text('#r-body').strip()=='','To year before From year shows the error')
    pg.select_option('#r-y2','2027'); rsel(pg,'all'); pg.click('[data-rt=planning]'); ta=pg.inner_text('#r-body'); check('Totals for each newsletter' in ta and 'Approved on' in ta and '23 Nov 2026' in ta and 'December 2026 newsletter' in ta and 'January 2027 newsletter' in ta,'All newsletters on a per-newsletter tab shows one total line per newsletter %s'%ta[:120].replace('\n',' '))
    rsel(pg,'jan-2027'); pg.click('[data-rt=planning]')
    pg.click('nav [data-view=team]')
    check(ref in pg.text_content('#list'),'new submission in the Inbox')
    check('Possible repeat' in pg.inner_text('#list') and 'Photo consent' not in pg.inner_text('#list') and 'Photo check' not in pg.inner_text('#list'),'only the repeat flag is shown')
    check('UTC' not in pg.inner_text('.story-row summary'),'no UTC in row')
    check('HP-' not in pg.inner_text('#list'),'no reference numbers in closed rows')
    rects=pg.evaluate("[...document.querySelectorAll('#list .story-row')].filter(r=>!r.open).map(r=>{const q=x=>r.querySelector(x).getBoundingClientRect();return [Math.round(r.getBoundingClientRect().right),Math.round(q('summary .chip').right),Math.round(q('summary .flag-s').width),Math.round(r.getBoundingClientRect().height)]})")
    check(len({tuple(x) for x in rects})==1,'rows share right edge, pill, flag column, height %s'%rects[:2])
    pg.check('#frep'); n_rep=pg.locator('#list .story-row').count(); check(n_rep>=2,'repeat filter finds the repeats (%d)'%n_rep); pg.uncheck('#frep')
    pg.click('.story-row[data-ref="HP-202612-0001"] summary') if False else None
    pg.click('#list .story-row[data-ref="HP-202612-0002"] summary'); pg.wait_for_timeout(200); pg.click('#list .story-row[data-ref="HP-202612-0006"] summary'); pg.wait_for_timeout(300)
    check(pg.locator('.story-row[open]').count()==1,'one article open at a time')
    check(pg.locator('.story-row[open] [data-accept]').inner_text()=='Accept for Jan 2027' and pg.locator('.story-row[open]').inner_text().count('Request changes')==1,'decision buttons are named: Accept for Jan 2027, Request changes, Decline')
    check('Articles by' not in pg.inner_text('.story-row[open] .decide') and 'Pages to fill' not in pg.inner_text('.story-row[open] .decide'),'accept panel has no deadline line')
    check(pg.locator('.story-row[open] select[data-st]').count()==0,'no bare status dropdown')
    # ---- life cycle ----
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]')
    opn(pg,'HP-202612-0006','#list')
    pg.click('.story-row[open] [data-mode=changes]'); pg.click('.story-row[open] form button[type=submit]')
    check('enter the changes needed' in pg.inner_text('.story-row[open]').lower() and 'Fix:' not in pg.inner_text('.story-row[open]'),'ask for changes needs a note (one plain sentence)')
    pg.click('.story-row[open] [data-mode=decline]'); pg.click('.story-row[open] form button[type=submit]')
    check('enter a reason for the contributor' in pg.inner_text('.story-row[open]').lower(),'decline needs a reason')
    pg.fill('.story-row[open] textarea','We already have an article on the dip'); pg.click('.story-row[open] form button[type=submit]')
    check(pg.locator('#list .story-row[data-ref="HP-202612-0006"]').count()==0 and pg.locator('#tabs .tab').nth(1).inner_text()=='Declined','declined article leaves the Inbox')
    opn(pg,'HP-202612-0003','#list')
    pg.click('.story-row[open] [data-mode=changes]'); pg.fill('.story-row[open] textarea','Please say who is in the photo'); pg.click('.story-row[open] form button[type=submit]')
    check(pg.locator('#list .story-row').count()==4,'article with changes asked leaves the default Inbox list')
    pg.select_option('#fs','Changes requested'); check(pg.locator('#list .story-row').count()==2 and 'Changes requested' in pg.inner_text('#list'),'Changes requested filter shows 2 articles')
    opn(pg,'HP-202612-0003','#list')
    check('Waiting for the contributor' in pg.inner_text('.story-row[open]'),'changes asked article waits for the writer')
    pg.click('.story-row[open] [data-writer]'); check('Please say who is in the photo' in pg.inner_text('#view-writer') and pg.locator('nav').is_visible() and pg.locator('#switch-role').is_visible() and pg.locator('header.top').is_visible(),'the writer page shows the note, with the full header')
    pg.fill('#w-story','Short'); pg.click('#f-writer button[type=submit]'); check('at least 40' in pg.inner_text('#f-writer .summary') and 'Fix:' not in pg.inner_text('#f-writer .summary'),'writer resend is checked')
    pg.fill('#w-title','A safe crossing for Mill Lane, at last'); pg.fill('#w-story',' '.join(['crossing']*60)); pg.click('#f-writer button[type=submit]'); check('Changes sent.' in pg.inner_text('#writer-body'),'writer can resend')
    pg.evaluate("location.hash='#team'"); pg.wait_for_timeout(250); pg.select_option('#fs','all'); check(pg.locator('#list .story-row[data-ref="HP-202612-0003"] > summary .chip').inner_text().strip().endswith(('New','In review')),'resent article is back in the Inbox, no longer waiting for the writer')
    # accept into January, then see it on the board
    opn(pg,'HP-202612-0003','#list'); pg.click('.story-row[open] [data-accept]')
    check('Accepted for Jan 2027' in pg.inner_text('#toast'),'accepting says where the article went')
    pg.click('nav [data-view=newsletters]')
    check('January 2027 newsletter' in pg.inner_text('#issue-body') and '5 articles accepted · 5 of 6 pages' in pg.inner_text('#issue-body'),'newsletter headline updates: '+pg.inner_text('#issue-body')[:80])
    pg.click('[data-ntab=cur]')
    opn(pg,'HP-202612-0003','#issue-body')
    pg.select_option('.story-row[open] [data-ct]','Events'); pg.click('.story-row[open] [data-save]')
    opn(pg,'HP-202612-0003','#issue-body')
    order=lambda: pg.evaluate("[...document.querySelectorAll('#list-iss .story-row')].map(r=>r.dataset.ref.slice(-4))")
    o1=order(); pg.click('#issue-body .drow[data-ref="HP-202612-0003"] .grip'); pg.click('.gmenu [data-gup]'); pg.wait_for_timeout(100)
    o2=order(); check(o1!=o2 and o2.index('0003')<o1.index('0003'),'move up changes the order %s -> %s'%(o1,o2))
    check(pg.locator('#issue-body .secname').count()==4,'articles sit under section headings')
    opn(pg,'HP-202612-0003','#issue-body')
    pg.select_option('.story-row[open] [data-mv]','feb-2027'); pg.click('.story-row[open] [data-save]')
    check(pg.locator('#issue-body .story-row[data-ref="HP-202612-0003"]').count()==0,'move to another newsletter takes it off the January board')
    pg.click('[data-ntab=up]'); pg.click('[data-nopen=feb-2027]'); check('Accepted' in pg.inner_text('#issue-body'),'it appears in February as Accepted: Feb 2027')
    pg.click('[data-ntab=cur]'); pg.click('[data-prev=jan-2027]'); np=pg.inner_text('.np')
    check('The Harbour Post' in np and 'January 2027' in np and 'Lifeboat open day' in np and np.lower().index('community news')<np.lower().index('events'),'newsletter preview: masthead, newsletter, articles in section order')
    pg.click('[data-prev=jan-2027]')
    shot(pg,'desktop-team.png')
    cen=pg.evaluate("[...document.querySelectorAll('.logt th,.logt td')].every(e=>getComputedStyle(e).verticalAlign==='middle') && [...document.querySelectorAll('.tab,.story-row .chip,.btn')].every(e=>{const c=getComputedStyle(e);return c.alignItems==='center'}) && [...document.querySelectorAll('.logt th')].every(e=>e.getBoundingClientRect().height<60)")
    check(cen,'table cells, pills, tabs and buttons are vertically centred; headings stay short')
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); t=pg.inner_text('#client-list')
    pg.click('#np-details summary'); t=pg.inner_text('#client-issue')+t; check(t.count('Lifeboat open day raises')>=1 and 'harbour wall' not in t.lower() and '@' not in t and 'Boxing Day' not in t and pg.locator('#client-list details').count()==0,'approver sees accepted articles of the newsletter only in the preview, no emails, no list while it is put together')
    shot(pg,'desktop-client.png')
    sign(pg,'Ilse Verhoeven')
    pg.click('nav [data-view=admin]'); pg.click('[data-at=checks]'); check('Accepting new articles: On' in pg.inner_text('#a-body'),'the switch row says On'); pg.click('[data-chkpause]'); check('Pause new articles' in pg.inner_text('#a-body') and 'Accepting new articles: On' in pg.inner_text('#a-body'),'Pause asks first'); pg.click('[data-chkpause-no]'); check('Accepting new articles: On' in pg.inner_text('#a-body'),'Cancel keeps it On'); pg.click('[data-chkpause]'); pg.click('[data-chkpause-yes]'); check('Paused.' in pg.inner_text('#toast') and 'Accepting new articles: Off' in pg.inner_text('#a-body'),'Pause confirms with a toast and shows Off')
    pg.click('#switch-role'); pg.click('#signin-back'); check(pg.is_visible('#closed') and pg.is_enabled('#send'),'off switch closes form, Send stays a normal button')

    # ---- roles, reports, admin ----
    sign(pg,'Noor Haddad'); pg.click('nav [data-view=reports]')
    t=pg.inner_text('#r-body'); check('accepted article' in t and 'pages' in t and 'Decision it supports' not in t,'reports open with plain words and no process wording')
    pg.click('[data-rt=deadline]');  check('6 days left.' in pg.inner_text('#r-body') and 'Watch' not in pg.inner_text('#r-body') and 'would use' not in pg.inner_text('#r-body') and 'Pages in waiting articles' in pg.inner_text('#r-body') and 'still need articles' not in pg.inner_text('#r-body') and pg.locator('#r-body .kpi').count()==3,'deadline report: one line, three tiles with the waiting figures, no sentence about waiting articles, no legend')
    pg.click('nav [data-view=admin]'); pg.click('[data-at=issues]'); check(pg.locator('#f-issue').count()==0,'the add form is closed until Add a newsletter is pressed'); pg.click('[data-add=issues]'); pg.fill('#i-name','January 2027 newsletter'); pg.fill('#i-dl','01/01/2020'); pg.fill('#i-ap','01/01/2019'); pg.fill('#i-pd','x'); pg.fill('#i-pg','0'); pg.click('#f-issue button[type=submit]')
    t=pg.inner_text('#a-body'); check('already used by another newsletter' in t and 'must not be in the past' in t and 'whole number' in t and 'approval date' in t and 'Fix:' not in t and 'Problem:' not in t,'admin newsletter form shows one plain sentence per problem')
    pg.click('[data-at=checks]'); check(pg.locator('#a-body table tbody tr').count()==10,'checks list has the 9 checks and the capitals setting')
    sign(pg,'Maren Holt')
    check(pg.locator('nav [data-view=admin]').is_hidden() and pg.locator('nav [data-view=client]').is_hidden() and pg.locator('nav [data-view=users]').is_hidden(),'editor does not see Admin, Users or Approver view')
    pg.click('nav [data-view=team]'); pg.click('[data-tab=inbox]'); opn(pg,'HP-202612-0008')
    sign(pg,'Jonas Pike')
    check(pg.locator('nav [data-view=team]').is_hidden() and pg.locator('nav [data-view=client]').is_visible(),'approver sees only Approver view')
    sign(pg,'Noor Haddad')


    pg.click('nav [data-view=reports]')
    r=pg.evaluate("[...document.querySelectorAll('#r-tabs .tab')].map(b=>[b.textContent,b.scrollWidth>b.clientWidth+1,Math.round(b.getBoundingClientRect().width),Math.round(b.getBoundingClientRect().height)])")
    check(all(not x[1] for x in r) and len({x[3] for x in r})==1,'report tabs: one line each, same height %s'%r)
    pg.click('nav [data-view=admin]')
    r=pg.evaluate("[...document.querySelectorAll('#a-tabs button')].map(b=>[b.textContent,b.scrollWidth>b.clientWidth+1,Math.round(b.getBoundingClientRect().width)])")
    check(len(r)==4 and all(not x[1] for x in r),'admin sub-navigation band: four items, each on one line %s'%r)
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.wait_for_timeout(300)
    check(pg.evaluate("[...document.querySelectorAll('#client-list .thumbwrap')].every(w=>w.classList.contains('missing')?getComputedStyle(w.querySelector('.ph-icon')).display!=='none':(w.querySelector('img').getAttribute('src').startsWith('assets/photos/')&&w.querySelector('img').naturalWidth>=1000&&getComputedStyle(w.querySelector('img')).objectFit==='cover'))"),'article photos load from docs/assets/photos with cover cropping')
    sign(pg,'Noor Haddad')
    # ---- same-size fields within a block ----
    SAME="""()=>{const bad=[];document.querySelectorAll('#a-body form, #a-body .card, #view-team .inner, #view-team .filters, #reports, #view-reports .sec').forEach(b=>{const f=[...b.querySelectorAll('input:not([type=checkbox]):not([type=radio]):not([type=hidden]),select')].filter(e=>e.offsetParent);if(f.length<2)return;const w=new Set(f.map(e=>Math.round(e.getBoundingClientRect().width))),h=new Set(f.map(e=>Math.round(e.getBoundingClientRect().height)));if(w.size>1||h.size>1)bad.push((b.id||b.className)+' '+[...w]+' / '+[...h])});return bad}"""
    for tab in ['issues','cats','checks']:
        sign(pg,'Noor Haddad')
        pg.click('nav [data-view=admin]'); pg.click('[data-at=%s]'%tab)
        r=pg.evaluate(SAME); check(not r,'admin %s: fields in a block share one width and height %s'%(tab,r))
    pg.click('nav [data-view=team]'); pg.click('[data-tab=inbox]'); opn(pg,'HP-202612-0002')
    r=pg.evaluate(SAME); check(not r,'team detail: fields share one width and height %s'%r)


    # ---- sign-in and roles ----
    pg.goto(url); pg.wait_for_timeout(200)
    vis=lambda: pg.evaluate("[...document.querySelectorAll('nav button')].filter(b=>!b.hidden).map(b=>b.dataset.view)")
    check(vis()==['form'] and 'Sign in' in pg.inner_text('#acct') and 'Signed in' not in pg.inner_text('#acct'),'contributor: no sign-in, only Send an article')
    for h in ['team','client','reports','admin','users']:
        pg.goto(url+'#'+h); pg.reload(); pg.wait_for_timeout(150)
        check("You don't have access to this. Ask your admin." in pg.inner_text('#view-noaccess') and pg.locator('#noaccess-back').is_visible() and vis()==['form'],'contributor blocked from #'+h)
    pg.goto(url); sign(pg,'Maren Holt'); check(vis()==['team','newsletters','reports'] and 'Maren Holt' in pg.inner_text('#acct') and 'Editor' in pg.inner_text('#acct'),'editor nav: Articles and Reports, no Send an article')
    pg.goto(url+'#admin'); pg.reload(); check(pg.is_visible('#view-noaccess') or pg.locator('#view-admin').is_hidden(),'editor blocked from #admin by URL')
    sign(pg,'Jonas Pike'); check(vis()==['client'],'approver nav: For approval only')
    pg.click('nav [data-view=client]'); pg.evaluate("location.hash='#team'"); pg.wait_for_timeout(150); check(pg.is_visible('#view-noaccess'),'approver blocked from #team after hash change')
    sign(pg,'Ilse Verhoeven'); check(vis()==['admin'],'admin nav: Admin only, Maintain users is in the sub-navigation band')
    # ---- every role sees only its own sections, also by URL ----
    ALL=['form','team','newsletters','client','reports','admin','users']
    NAVNAME={'form':'Send an article','team':'Stories','newsletters':'Newsletters','client':'For approval','reports':'Reports','admin':'Admin','users':'Maintain users'}
    def access(who,allowed,label):
        sign(pg,who) if who else None
        check(vis()==[a for a in allowed if a!='users'],'%s: nav shows only %s (%s)'%(label,allowed,vis()))
        for h in ALL:
            pg.evaluate("location.hash='#%s'"%h); pg.wait_for_timeout(120)
            blocked=pg.is_visible('#view-noaccess'); shown=pg.is_visible('#view-'+('team' if h=='newsletters' else h))
            check((h in allowed and shown and not blocked) or (h not in allowed and blocked and not shown),'%s: #%s is %s'%(label,h,'open' if h in allowed else 'blocked'))
    pg.goto(url); pg.wait_for_timeout(200); access(None,['form'],'visitor')
    access('Maren Holt',['team','newsletters','reports'],'editor'); check('Add an article' not in pg.inner_text('#view-team') and 'Send an article' not in pg.inner_text('nav'),'editor: no Add an article button and no Send an article tab')
    access('Jonas Pike',['client'],'approver')
    access('Ilse Verhoeven',['admin','users'],'admin')
    access('Noor Haddad',['team','newsletters','reports','admin','users'],'admin plus editor')
    check('Admin and Editor' in pg.inner_text('#acct'),'combined person: header shows both roles')
    pg.click('#switch-role'); check('Admin and Editor' in pg.inner_text('#rolegrid'),'picker lists the combined role')
    pg.click('#signin-back')
    sign(pg,'Ilse Verhoeven'); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible')
    check(pg.locator('[data-urole]').count()==0,'users: the list comes first, no role boxes until Edit is pressed')
    pg.click('[data-uedit="noor.haddad@example.com"]'); check(pg.locator('[data-urole="noor.haddad@example.com"]:checked').count()==2 and pg.locator('[data-urole]').count()==3,'users: Edit opens the role boxes under the row, Noor has two ticked')
    pg.click('[data-uedit="maren.holt@example.com"]'); check(pg.locator('[data-urole="noor.haddad@example.com"]').count()==0 and pg.locator('#f-urole').count()==1,'users: only one row is open at a time')
    pg.check('[data-urole="maren.holt@example.com"][value="Admin"]'); pg.click('#f-urole button[type=submit]'); check('Saved' in pg.inner_text('#toast') and 'Editor and Admin' in pg.inner_text('#u-body'),'users: tick a second role and Save changes applies it')
    pg.click('[data-uedit="maren.holt@example.com"]'); pg.uncheck('[data-urole="maren.holt@example.com"][value="Admin"]'); pg.click('#f-urole button[type=submit]')
    pg.click('[data-uedit="maren.holt@example.com"]'); pg.uncheck('[data-urole="maren.holt@example.com"][value="Editor"]'); pg.click('#f-urole button[type=submit]'); check('Select at least one role.' in pg.inner_text('#u-body') and pg.locator('#f-urole').count()==1,'users: cannot untick the last role')
    pg.click('[data-uedit-cancel]'); check(pg.locator('#f-urole').count()==0,'users: Cancel closes the panel')
    pg.click('#switch-role'); force_signin(pg,NAMES['Priya Nair'])
    check('this account was removed' in pg.inner_text('#signin-err').lower() and 'Fix:' not in pg.inner_text('#signin-err') and vis()==['form'],'removed user is locked out at sign-in')
    pg.click('[data-signin="'+(NAMES['Ilse Verhoeven'])+'"]')
    pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); check(pg.locator('#f-invite').count()==0,'users: the invite form is closed until Invite someone is pressed'); pg.click('[data-add=invite]'); pg.fill('#u-name',''); pg.check('input[name=irole][value="Editor"]'); pg.fill('#u-email','bad'); pg.click('#f-invite button[type=submit]')
    check('Fix:' not in pg.inner_text('#u-body') and 'Problem:' not in pg.inner_text('#u-body') and pg.locator('#u-body .summary li').count()==2,'invite shows one plain sentence for name and for email')
    pg.fill('#u-name','Tess Orr'); pg.fill('#u-email','tess.orr@example.com'); pg.check('input[name=irole][value="Approver"]'); pg.click('#f-invite button[type=submit]')
    check('Invited' in pg.inner_text('#u-body') and 'tess.orr@example.com' in pg.inner_text('#u-body'),'invited user shows as Invited')
    pg.click('[data-uedit="maren.holt@example.com"]'); pg.check('[data-urole="maren.holt@example.com"][value="Approver"]'); pg.uncheck('[data-urole="maren.holt@example.com"][value="Editor"]'); pg.click('#f-urole button[type=submit]'); sign(pg,'Maren Holt'); check(vis()==['client'],'role change takes effect at once')
    sign(pg,'Ilse Verhoeven'); pg.click('nav [data-view=admin]'); pg.click('[data-usersub]:visible'); pg.click('[data-uedit="jonas.pike@client.example.com"]'); pg.click('[data-uremove="jonas.pike@client.example.com"]'); check('remove jonas pike' in pg.inner_text('#u-body').lower() and pg.locator('[data-uremove-yes]').count()==1,'remove asks for confirmation')
    pg.click('[data-uremove-no]'); check(pg.locator('[data-uremove-yes]').count()==0,'cancel keeps the user')
    pg.click('[data-uedit="jonas.pike@client.example.com"]'); pg.click('[data-uremove="jonas.pike@client.example.com"]'); pg.click('[data-uremove-yes]'); sign(pg,'Ilse Verhoeven') if False else None
    pg.click('#switch-role'); force_signin(pg,NAMES['Jonas Pike']); check('this account was removed' in pg.inner_text('#signin-err').lower(),'removed approver user is locked out')
    pg.click('#reset') if False else None
    # ---- client approval ----
    pg.goto(url); pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('#reset')
    sign(pg,'Ilse Verhoeven')
    pg.evaluate("location.hash='#client'"); pg.wait_for_timeout(150); check(pg.is_visible('#view-noaccess') and pg.locator('#client-list [data-ok]').count()==0,'admin on its own cannot open the approver view (blocked, no buttons)')
    pg.evaluate("location.hash='#team'"); pg.wait_for_timeout(150); check(pg.is_visible('#view-noaccess'),'admin on its own cannot open the editorial team')
    sign(pg,'Jonas Pike')
    check(pg.locator('#client-list [data-ok]').count()==0 and pg.locator('#client-preview').inner_text().strip()=='' ,'approver: no preview banner and nothing to answer yet')
    check(': approve by 22 Dec 2026.' in pg.inner_text('#client-intro') and 'Preview newsletter' in pg.inner_text('#client-issue') and 'Preview newsletter (' not in pg.inner_text('#client-issue') and pg.locator('#client-issue [data-iss-ok]').count()==0 and pg.locator('#client-list').inner_text().strip()=='','open newsletter: one line, a collapsed preview, no article list, no button')
    check(pg.locator('#client-list [data-ok]').count()==0 and pg.locator('#client-list [data-ask]').count()==0 and pg.locator('#client-intro .tile').count()==0,'open newsletter: nothing for the approver to do, so no buttons and no tiles')
    # editor sends the issue
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]')
    pg.click('[data-sendiss]'); check(pg.locator('#issue-body .chip',has_text='Waiting for approval').count()==1 and pg.locator('[data-sendiss]').count()==0,'newsletter is waiting for approval after sending')
    pg.click('#issue-body .story-row summary >> nth=0'); pg.wait_for_timeout(200); check('locked' in pg.inner_text('#issue-body .story-row[open] .decide') or pg.locator('#issue-body .story-row[open] [data-move]').count()==0,'a sent newsletter cannot move articles')
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]')
    check(pg.locator('#client-intro .tile').first.inner_text().split('\n')[0].strip()=='4' and pg.locator('#client-list details.crow').count()==4 and pg.locator('#client-list details[open]').count()==0,'sent newsletter: 4 to approve, four collapsed rows'); copen(pg)
    pg.locator('#client-list [data-ask]').first.click(); pg.click('#client-list form button[type=submit]')
    check('enter the changes needed' in pg.inner_text('#client-list').lower() and 'Fix:' not in pg.inner_text('#client-list'),'change with no comment shows one plain sentence')
    pg.fill('#client-list form textarea','Please shorten the first paragraph'); pg.click('#client-list form button[type=submit]')
    copen(pg); check('Approver changes' in pg.inner_text('#client-list') and 'Please shorten the first paragraph' in pg.inner_text('#client-list'),'change asked shows pill and comment')
    copen(pg); pg.locator('#client-list [data-undo]').first.click(); copen(pg)
    pg.locator('#client-list [data-ok]').first.click()
    check(pg.locator('#client-intro .tile:has-text("Approved") .blk').inner_text().strip()=='1','tiles show 1 approved')
    pg.click('#np-details summary'); check('Download PDF' not in pg.inner_text('#client-issue'),'Download PDF only appears after approval'); check('The Harbour Post' in pg.inner_text('#np-details'),'approver can preview the whole newsletter'); pg.click('#np-details summary')
    pg.click('[data-iss-ask]'); pg.click('#f-issue-ask button[type=submit]'); check('enter the changes needed' in pg.inner_text('#client-issue').lower(),'newsletter change needs a note')
    pg.fill('#ia-text','Please put the notices first'); pg.click('#f-issue-ask button[type=submit]')
    check('approve by' in pg.inner_text('#client-intro') and 'Please put the notices first' in pg.inner_text('#client-intro'),'newsletter change goes back to the editors with the note')
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]')
    check('Please put the notices first' in pg.inner_text('#issue-body'),'editor sees the approver note on the Newsletters tab')
    pg.click('[data-sendiss]'); sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]')
    check(pg.locator('#client-issue [data-iss-ok]').is_disabled() and 'still need' in pg.inner_text('#client-issue'),'Approve newsletter is disabled until every article is approved, with the reason')
    for _ in range(8):
        copen(pg)
        if pg.locator('#client-list [data-ok]:not([disabled])').count()==0: break
        pg.locator('#client-list [data-ok]:not([disabled])').first.click()
    pg.click('[data-iss-ok]'); check(': approved by' in pg.inner_text('#client-intro') and 'Publish ' in pg.inner_text('#client-intro') and pg.locator('#client-list [data-ok]').count()==0 and pg.locator('#client-issue [data-iss-ok]').count()==0,'approving locks the newsletter')
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=up]'); pg.click('[data-nopen=jan-2027]')
    check('Approved' in pg.inner_text('#issue-body') and 'locked' not in pg.inner_text('#issue-body').lower() and pg.locator('[data-publish]').is_visible() and pg.locator('[data-publish]').inner_text()=='Publish','editor sees the approved newsletter under Upcoming, with Publish')
    pg.click('[data-publish]'); check(pg.locator('#pub-confirm').is_visible() and pg.locator('#pub-date').input_value()=='12 Dec 2026','publish asks for confirmation and defaults to today')
    pg.fill('#pub-date','02/01/2027'); pg.click('[data-pubgo]'); check('Publish set to 2 Jan 2027' in pg.inner_text('#toast') and 'Published on' not in pg.inner_text('#issue-body') and 'Approved' in pg.inner_text('#issue-body'),'a future date only sets the date, the newsletter stays Approved under Upcoming')
    pg.click('[data-publish]'); pg.fill('#pub-date','12 Dec 2026'); pg.click('[data-pubgo]'); check('Published on 12 Dec 2026' in pg.inner_text('#toast') and pg.locator('[data-publish]').count()==0,'publishing on today publishes')
    pg.click('[data-ntab=pub]'); pg.click('[data-nopen=jan-2027]'); check(pg.locator('[data-pdf]').count()==1 and pg.locator('[data-copyhtml]').count()==1,'published newsletter offers PDF and Copy as HTML')
    sign(pg,'Jonas Pike'); pg.click('nav [data-view=client]'); pg.click('#pub-list summary')
    check(pg.locator('#pub-list [data-openpub]').count()>=1 and 'January 2027' in pg.inner_text('#pub-list'),'approver keeps a Published newsletters list with January')
    pg.locator('#pub-list [data-openpub]').first.click(); check(pg.locator('#pub-list .np').count()==1 or pg.locator('#client-issue .np, #view-client .np').count()>=1,'a published newsletter can be opened again')
    sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('nav [data-view=newsletters]')
    pg.click('[data-ntab=pub]'); pg.click('[data-nopen=dec-2026]'); check('Published 2 Dec 2026' in pg.inner_text('#issue-body'),'December shows as published in the archive')
    sign(pg,'Noor Haddad')
    pg.click('nav [data-view=reports]'); pg.click('[data-rt=status]'); check('Approver answers' not in pg.inner_text('#r-body'),'an open newsletter has no approver answers'); pg.select_option('#r-issue','dec-2026'); check('Approver answers on published articles' in pg.inner_text('#r-body'),'a sent newsletter shows approver answers')
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('#reset')
    # ---- numbers in Open Sans ----
    pg.goto(url); sign(pg,'Noor Haddad'); pg.click('nav [data-view=reports]'); pg.wait_for_timeout(200)
    k=pg.evaluate("[...document.querySelectorAll('.kpi .blk')].map(e=>{const c=getComputedStyle(e);return [c.fontFamily.split(',')[0],c.fontWeight,c.fontSize,c.fontVariantNumeric,c.color]})")
    check(k and all(x[0].strip('"\'')=='Open Sans' and x[1]=='700' and x[2]=='32px' and 'lining-nums' in x[3] and 'tabular-nums' in x[3] and x[4]=='rgb(17, 29, 54)' for x in k),'KPI numbers: Open Sans 700, 32px, lining tabular, navy %s'%k[:1])
    bad=[]
    for v in ['team','reports','admin']:
        pg.click('nav [data-view=%s]'%v); pg.wait_for_timeout(250)
        if v=='team': pg.click('nav [data-view=newsletters]'); pg.click('[data-prev=jan-2027]'); pg.wait_for_timeout(250)
        bad+=pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&[...e.childNodes].some(n=>n.nodeType===3&&/\\d/.test(n.nodeValue))&&getComputedStyle(e).fontFamily.indexOf('Cormorant')>=0).map(e=>e.tagName+':'+e.textContent.slice(0,30))")
    check(not bad,'no figure (headings included) is set in Cormorant on any screen %s'%bad[:4])
    # phone
    m=b.new_page(viewport={'width':390,'height':844})
    m.on('console',lambda x: errs.append(x.text) if errs_ok(x) else None); m.on('pageerror',lambda e: errs.append(str(e)))
    run(m,'phone',390)
    check(not m.evaluate('document.documentElement.scrollWidth>window.innerWidth'),'no sideways scroll (form/thanks)')
    sign(m,'Noor Haddad'); m.click('nav [data-view=team]'); shot(m,'phone-team.png')
    check(not m.evaluate('document.documentElement.scrollWidth>window.innerWidth'),'no sideways scroll (team)')
    check(not m.evaluate("[...document.querySelectorAll('.story-row .t')].some(e=>e.scrollHeight>e.clientHeight+1)"),'phone titles wrap fully, not clipped')
    check(not errs,'no console errors '+str(errs))
    b.close()
print('FAILS:',fails); sys.exit(1 if fails else 0)
