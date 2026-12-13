# QA checks: fresh-form hidden panels, blockers, spacing, phone rows, nav, headings, users, admin edit.
# Run: python3 tests/qa_check.py
import sys, os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
NAMES={'Ilse Verhoeven':'ilse.verhoeven@example.com','Maren Holt':'maren.holt@example.com','Jonas Pike':'jonas.pike@client.example.com','Noor Haddad':'noor.haddad@example.com'}
def sign(pg,name):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.select_option('#signin-user',NAMES[name]); pg.click('#signin-go')
GAPS='''(sel)=>{const out=[];const kids=[...document.querySelectorAll(sel)].filter(e=>e.offsetParent&&e.getBoundingClientRect().height>0);
 for(let i=1;i<kids.length;i++)out.push(Math.round(kids[i].getBoundingClientRect().top-kids[i-1].getBoundingClientRect().bottom));return out}'''
H2GAP='''(sel)=>[...document.querySelectorAll(sel)].filter(h=>h.offsetParent&&h.nextElementSibling&&h.nextElementSibling.offsetParent).map(h=>Math.round(h.nextElementSibling.getBoundingClientRect().top-h.getBoundingClientRect().bottom))'''
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':900}); pg.goto(url)
        vis=pg.evaluate("[...document.querySelectorAll('#closed,#names-panel,.summary,.errbox')].filter(e=>e.offsetParent!==null&&e.getBoundingClientRect().height>0).map(e=>e.id||e.className)")
        check(vis==[],name+': a fresh form shows no closed notice, names panel, summary or error box %s'%vis)
        sign(pg,'Ilse Verhoeven'); pg.click('nav [data-view=users]'); pg.wait_for_timeout(200)
        g=pg.evaluate(GAPS,'#view-users #u-body>.sec, #view-users #u-body>form')
        check(len(g)>=3 and all(x==24 for x in g),name+': users page, card to card is 24px %s'%g)
        check(pg.locator('#view-users h1').inner_text().strip()!=pg.locator('#view-users h2').first.inner_text().strip(),name+': Users page does not repeat its heading')
        emails=pg.evaluate("[...document.querySelectorAll('#view-users .email')].map(e=>[getComputedStyle(e).whiteSpace,e.title,e.scrollWidth<=e.clientWidth+1||getComputedStyle(e).textOverflow==='ellipsis'])")
        check(emails and all(x[0]=='nowrap' and x[1] and x[2] for x in emails),name+': emails never break mid-address')
        sel=pg.evaluate("[...new Set([...document.querySelectorAll('#view-users select')].filter(e=>e.offsetParent&&e.id!=='signin-user').map(e=>Math.round(e.getBoundingClientRect().width)))]")
        check(len(sel)<=2,name+': role selects share one width %s'%sel)
        if w>600:
            pg.click('nav [data-view=admin]'); pg.wait_for_timeout(200)
            tbl=pg.evaluate("[...document.querySelectorAll('#a-body .logt tbody td:first-child')].filter(e=>e.offsetParent).map(e=>e.scrollHeight<=e.clientHeight*1.6)")
            check(all(tbl) and tbl,name+': admin issue names do not break inside a word')
            check(pg.locator('#f-edit').count()==1,name+': admin can change an issue')
            pg.fill('#e-dl','20/12/2026'); pg.fill('#e-pg','8'); pg.click('#f-edit button[type=submit]')
            check('has been updated' in pg.inner_text('#a-body'),name+': admin edits an issue deadline and pages')
            pg.select_option('#e-iss',index=0); pg.fill('#e-dl','01/01/2020'); pg.click('#f-edit button[type=submit]')
            check('Fix:' in pg.inner_text('#a-body') or 'Problem' in pg.inner_text('#a-body'),name+': a bad issue date shows Problem and Fix')
        # users: last Admin / last client user
        pg.click('nav [data-view=users]'); pg.wait_for_timeout(150)
        pg.click('[data-uremove="jonas.pike@client.example.com"]'); pg.click('[data-uremove-yes="jonas.pike@client.example.com"]'); pg.wait_for_timeout(150)
        check('at least one Client team user' in pg.inner_text('#view-users') and 'Fix:' in pg.inner_text('#view-users'),name+': the last Client team user cannot be removed')
        pg.check('[data-urole="jonas.pike@client.example.com"][value="Editor"]'); pg.wait_for_timeout(100); pg.click('[data-urole="jonas.pike@client.example.com"][value="Client team"]'); pg.wait_for_timeout(150)
        check('at least one Client team user' in pg.inner_text('#view-users'),name+': the last Client team user cannot be demoted')
        # reports spacing
        sign(pg,'Noor Haddad'); pg.click('nav [data-view=reports]'); pg.wait_for_timeout(150); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(150)
        g=pg.evaluate(GAPS,'#r-body>.sec, #r-body>.kpis')
        check(all(x>=24 for x in g),name+': reports blocks are at least 24px apart %s'%g)
        pill=pg.evaluate("(()=>{const c=document.querySelector('#r-body .chiprow');return c?Math.round(c.nextElementSibling.getBoundingClientRect().top-c.getBoundingClientRect().bottom):99})()")
        check(pill>=12,name+': status pill has 12px or more before the next block (%s)'%pill)
        h=pg.evaluate(H2GAP,'#r-body h2')
        check(all(x==12 for x in h),name+': heading to first item is 12px %s'%h)
        fonts=pg.evaluate("[...document.querySelectorAll('h1,h2,h3')].filter(e=>e.offsetParent).filter(e=>[...e.querySelectorAll('*')].some(c=>getComputedStyle(c).fontFamily!==getComputedStyle(e).fontFamily)).map(e=>e.textContent.slice(0,30))")
        check(not fonts,name+': no heading mixes fonts %s'%fonts)
        # team: nav, rows
        sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(200)
        navs=pg.evaluate("[...document.querySelectorAll('nav button')].filter(e=>!e.hidden).map(e=>Math.round(e.getBoundingClientRect().width))")
        if w<600 and len(navs)%2==1: check(navs[-1]>navs[0]*1.5,name+': odd last nav item spans both columns %s'%navs)
        if w<600:
            r=pg.evaluate("""()=>[...document.querySelectorAll('#list .story-row')].slice(0,8).map(r=>{const t=r.querySelector('.t'),by=r.querySelector('.by'),lh=parseFloat(getComputedStyle(t).lineHeight);
              return [Math.round(t.getBoundingClientRect().height/lh)<=2,by.scrollWidth<=by.clientWidth+1,by.getBoundingClientRect().top>=t.getBoundingClientRect().bottom-1,document.documentElement.scrollWidth<=innerWidth]})""")
            check(all(all(x) for x in r),name+': phone rows: title at most 2 lines, meta on its own full line %s'%r[:2])
        # blockers: accept the crossing story (people photo, consent missing) and try to send January
        pg.click('#list .story-row[data-ref="HP-202612-0003"] summary'); pg.wait_for_timeout(150)
        pg.click('.story-row[open] [data-accept]'); pg.wait_for_timeout(150)
        pg.click('[data-tab=issues]'); pg.click('[data-iss=jan-2027]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
        bl=pg.locator('#issue-body .blockers li').count()
        check(bl>=1 and pg.locator('#issue-body .blockers button').count()>=1 and pg.locator('#issue-body .chip',has_text='With the client').count()==0,name+': sending is blocked and each blocker links to its story (%s)'%bl)
        pg.click('#issue-body .blockers button >> nth=0'); pg.wait_for_timeout(250)
        check(pg.locator('.story-row[open]').count()==1,name+': a blocker opens its story')
        # Move up/down show why when disabled
        pg.click('[data-tab=issues]'); pg.click('[data-iss=jan-2027]'); pg.wait_for_timeout(150)
        pg.click('#issue-body .story-row summary >> nth=0'); pg.wait_for_timeout(150)
        check(pg.locator('#issue-body .story-row[open] .storyform button[disabled]').count()==0,name+': the story card has no greyed-out buttons')
        pg.close()
    b.close()

# ---- re-review pass ----
import re
FORMGAP="""(sel)=>{const f=document.querySelector(sel);const k=[...f.children].filter(e=>e.offsetParent!==null&&e.getBoundingClientRect().height>0);
 return k.map((e,i)=>[e.tagName,i?Math.round(e.getBoundingClientRect().top-k[i-1].getBoundingClientRect().bottom):0])}"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':900}); pg.goto(url)
        # photos block spacing
        g=pg.evaluate(FORMGAP,'#form .sec:has(#f-file)')
        check([x[1] for x in g]==[0,12,16,16],name+': Photos block gaps are 12, 16, 16 %s'%g)
        check(pg.locator('#h-form').inner_text()=='Send a story',name+': Send a story page title matches the nav')
        # flags: counts equal rows
        sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(200)
        need=pg.inner_text('#needs') if pg.locator('#needs').count() else pg.inner_text('#view-team')
        rep_rows=pg.locator('#list .story-row .fl.rep').count(); photo_rows=pg.evaluate("[...document.querySelectorAll('#list .story-row')].filter(r=>[...r.querySelectorAll('.flag-s .fl')].some(f=>/Photo|Consent/.test(f.textContent))).length")
        m=re.search(r'(\d+) possible repeats?',need); n=int(m.group(1)) if m else 0
        check(n==rep_rows and n>=1,name+': possible repeats count equals rows with a Repeat flag (%s vs %s)'%(n,rep_rows))
        m=re.search(r'(\d+) stor(?:y|ies) in the Inbox (?:has|have) photos? flagged',need); n2=int(m.group(1)) if m else 0
        check(n2==photo_rows and n2>=1,name+': photo flag count equals rows with a Photo or Consent flag (%s vs %s)'%(n2,photo_rows))
        multi=pg.evaluate("[...document.querySelectorAll('#list .story-row')].filter(r=>r.querySelector('.t').textContent.startsWith('Update on harbour wall')).map(r=>r.querySelector('.flag-s').textContent)")
        check(multi and 'Photo check' in multi[0] and 'Possible repeat' in multi[0],name+': a row with Photo and Repeat shows both flags %s'%multi)
        # no decision wording, no trailing-zero pages, tab names not repeated as h2
        sign(pg,'Noor Haddad')
        for v in ['reports','admin','users','team']:
            pg.click('nav [data-view=%s]'%v if v!='client' else 'nav [data-view=client]'); pg.wait_for_timeout(150)
            t=pg.evaluate("document.querySelector('main').innerText")
            check('Decision it supports' not in t,name+': %s has no process wording'%v)
            check(not re.search(r'\b\d+\.\d*0 pages?\b|\b\d+\.00\b',t),name+': %s shows pages with no trailing zeros'%v)
            h1=pg.evaluate("document.querySelector('main section:not(.hidden) h1, main > :not(.hidden) h1')&&[...document.querySelectorAll('h1')].filter(e=>e.offsetParent)[0].textContent.trim()")
            nav=pg.locator('nav [data-view=%s]'%v).inner_text().strip()
            check(h1==nav,name+': %s nav label equals page title (%s / %s)'%(v,nav,h1))
        pg.click('nav [data-view=reports]')
        for rt in ['planning','status','deadline','consent','people']:
            pg.click('[data-rt=%s]'%rt); pg.wait_for_timeout(100)
            tabs=[x.strip() for x in pg.locator('[data-rt]').all_inner_texts()]
            h2=[x.strip() for x in pg.locator('#r-body h2').all_inner_texts()]
            check(not (set(tabs)&set(h2)),name+': Reports %s card heading does not repeat a tab name %s'%(rt,h2))
        pg.click('nav [data-view=admin]')
        for t in pg.locator('#a-body [data-at]').all():
            t.click(); pg.wait_for_timeout(100)
            tabs=[x.strip() for x in pg.locator('#a-body [data-at]').all_inner_texts()]
            h2=[x.strip() for x in pg.locator('#a-body .needs h2').all_inner_texts()]
            check(not (set(tabs)&set(h2)),name+': Admin card heading does not repeat a tab name %s'%h2)
        # headings with figures are never Cormorant
        bad=[]
        for v in ['team','reports','admin']:
            pg.click('nav [data-view=%s]'%v); pg.wait_for_timeout(150)
            bad+=pg.evaluate("[...document.querySelectorAll('h1,h2,h3')].filter(e=>e.offsetParent&&/\\d/.test(e.textContent)&&getComputedStyle(e).fontFamily.indexOf('Cormorant')>=0).map(e=>e.textContent.slice(0,30))")
        check(not bad,name+': no heading with a figure is set in Cormorant %s'%bad)
        # form column gaps
        pg.click('nav [data-view=admin]'); pg.wait_for_timeout(150)
        for sel in ['#f-edit','#f-issue']:
            g=pg.evaluate(FORMGAP,sel)
            ok=g[1][1]==12 and all(x[1]==16 for x in g[2:-1]) and g[-1][1]==24
            check(ok,name+': %s heading 12, fields 16, button 24 %s'%(sel,g))
        pg.click('nav [data-view=users]'); pg.wait_for_timeout(150)
        h0=pg.evaluate("document.querySelector('[data-uremove]').closest('tr,.row').getBoundingClientRect().height"); pg.locator('[data-uremove]').first.click()
        r=pg.evaluate("(()=>{const y=document.querySelector('[data-uremove-yes]').getBoundingClientRect(),n=document.querySelector('[data-uremove-no]').getBoundingClientRect();return [Math.abs(y.top-n.top)<1,Math.round(document.querySelector('[data-uremove-yes]').closest('tr,.row').getBoundingClientRect().height)]})()")
        check(r[0] and (w<600 or abs(r[1]-h0)<2),name+': Yes, remove and Cancel share a line and keep the row height %s %s'%(r,h0)); pg.locator('[data-uremove-no]').click()
        g=pg.evaluate(FORMGAP,'#f-invite'); check(g[1][1]==12 and all(x[1]==16 for x in g[2:-1]) and g[-1][1]==24,name+': invite form gaps %s'%g)
        pg.click('#switch-role'); g=pg.evaluate(FORMGAP,'#f-signin'); check(g[-1][1]==24,name+': sign in, select to buttons is 24 %s'%g)
        if w<600:
            pg.select_option('#signin-user','noor.haddad@example.com'); pg.click('#signin-go'); pg.wait_for_timeout(150)
            hdr=pg.evaluate("[...document.querySelectorAll('header .sep')].some(e=>e.offsetParent!==null)")
            check(not hdr,name+': no separator before Switch role on the phone')
            pg.click('nav [data-view=team]'); pg.click('[data-tab=inbox]') if pg.locator('[data-tab=inbox]').count() else None
            ov=pg.evaluate("[...document.querySelectorAll('#list .story-row summary')].filter(s=>s.scrollWidth>s.clientWidth+1||[...s.querySelectorAll('.fl')].some(f=>f.getBoundingClientRect().right>s.getBoundingClientRect().right+1)).length")
            check(ov==0,name+': flags stay inside the row')
        pg.close()
    b.close()

# ---- final three ----
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':1280,'height':900}); pg.goto(url); sign(pg,'Maren Holt'); pg.click('nav [data-view=team]')
    tabs=lambda: [x.strip() for x in pg.locator('#tabs .tab').all_inner_texts()]
    t0=tabs(); pg.locator('#list .story-row > summary').nth(1).click(); pg.click('.story-row[open] [data-accept]')
    t1=tabs(); check(t1[0]=='Inbox (5)' and t0[0]=='Inbox (6)','accepting a story updates the Inbox tab at once %s %s'%(t0,t1))
    pg.locator('#list .story-row > summary').nth(0).click(); pg.click('.story-row[open] [data-mode=decline]'); pg.fill('.story-row[open] textarea','Not for us this month, sorry.'); pg.click('.story-row[open] form button[type=submit]')
    t2=tabs(); check(t2[0]=='Inbox (4)' and t2[2]=='Declined (2)','declining updates Inbox and Declined tabs at once %s'%t2)
    pg.close()
    pg=b.new_page(viewport={'width':390,'height':844}); pg.goto(url); sign(pg,'Maren Holt'); pg.click('nav [data-view=team]')
    pg.click('#list .story-row[data-ref="HP-202612-0014"] > summary'); pg.click('[data-writer]'); pg.wait_for_timeout(300)
    h=pg.evaluate("(()=>{const t=document.querySelector('#w-story');return [t.scrollHeight,t.clientHeight,parseFloat(getComputedStyle(t).lineHeight)]})()")
    check(h[0]<=h[1]+1 and h[1]>=8*h[2]-2,'phone writer textarea shows all its text, at least 8 rows %s'%h)
    pg.fill('#w-story',' '.join(['word']*300)); pg.wait_for_timeout(100)
    h=pg.evaluate("(()=>{const t=document.querySelector('#w-story');return [t.scrollHeight,t.clientHeight]})()"); check(h[0]<=h[1]+1,'writer textarea grows as the text grows %s'%h)
    pg.close(); b.close()

# ---- Send: error summary (GOV.UK pattern) ----
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':844}); pg.goto(url)
        check(pg.is_enabled('#send') and 'needed unless marked optional' in pg.inner_text('#form'),name+': Send is enabled and required fields are explained')
        check(pg.locator('#form [aria-invalid=true]').count()==0 and pg.is_hidden('#summary'),name+': nothing red before Send')
        pg.fill('#f-name','Ana Silva'); pg.fill('#f-email','ana@'); pg.fill('#f-story','Only a few words here now.')
        pg.click('#send'); pg.wait_for_timeout(200)
        items=[x.strip() for x in pg.locator('#summary li').all_inner_texts()]
        check(items==['Enter an email like name@example.com','Enter a story title','Add at least 40 words (you have 6)'],name+': summary lists exactly the missing items %s'%items)
        check('Fix 3 things before you send' in pg.inner_text('#summary'),name+': summary heading counts the items')
        check(pg.evaluate("document.activeElement.id")=='summary',name+': focus moves to the summary')
        inv=pg.evaluate("[...document.querySelectorAll('[aria-invalid=true]')].map(e=>e.id)")
        check(sorted(inv)==['f-email','f-story','f-title'],name+': exactly those fields are marked red %s'%inv)
        check('Enter a story title' in pg.inner_text('#e-title') and 'Add at least 40 words (you have 6)' in pg.inner_text('#e-story'),name+': each field has its message')
        for i,fid in enumerate(['f-email','f-title','f-story']):
            pg.locator('#summary li a').nth(i).click(); pg.wait_for_timeout(100)
            check(pg.evaluate("document.activeElement.id")==fid,name+': summary link %d focuses %s'%(i,fid))
        # names box is soft advice
        pg.evaluate("document.querySelector('#demo-tools').open=true") if False else None
        pg.close()
    b.close()

# ---- sign-in picker leads with roles ----
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.goto(url); pg.click('#staff-link')
    o=[x.strip() for x in pg.locator('#signin-user option').all_inner_texts()]
    check(o==['Choose a role','Admin','Editor','Client team','Admin + Editor','Removed user (shows blocked access)'],'sign-in picker lists roles only %s'%o)
    check('pick a role to see what that person can see and do' in pg.inner_text('#view-signin') and 'everyone signs in with their own account' in pg.inner_text('#view-signin'),'sign-in hint is shown above the picker')
    check(not any(n in ' '.join(o) for n in ['Ilse','Maren','Jonas','Priya','Noor']),'no person names in the picker')
    pg.select_option('#signin-user',label='Editor'); pg.click('#signin-go')
    check('Signed in as Maren Holt, Editor' in pg.inner_text('#acct'),'the sample name shows in the header after sign-in')
    pg.click('#switch-role'); pg.select_option('#signin-user',label='Removed user (shows blocked access)'); pg.click('#signin-go')
    check('has been removed' in pg.inner_text('#signin-err'),'the removed option shows blocked access')
    b.close()

# ---- opening a story marks it as being reviewed ----
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':844}); pg.goto(url); sign(pg,'Maren Holt'); pg.click('nav [data-view=team]')
        ref='HP-202612-0008'; row='.story-row[data-ref="%s"]'%ref
        check('Being reviewed' not in pg.inner_text(row+' > summary'),name+': a story nobody opened is not marked')
        pg.click(row+' > summary'); pg.wait_for_timeout(300)
        t=pg.inner_text(row)
        check('Being reviewed' in pg.inner_text(row+' > summary') and 'Being reviewed by Maren Holt (you) since' in t,name+': opening marks it Being reviewed by name and time')
        check('Start review' not in pg.inner_text('#view-team') and pg.locator(row+' .decide h3 + .field').count()>=1,name+': no Start review button, the decision card starts with Section')
        pg.click(row+' > summary'); pg.wait_for_timeout(200)
        check('Reviewer: Maren Holt' in pg.inner_text(row+' > summary'),name+': it stays Being reviewed after the editor closes it')
        sign(pg,'Noor Haddad'); pg.click('nav [data-view=team]'); pg.wait_for_timeout(200)
        check('Reviewer: Maren Holt' in pg.inner_text(row+' > summary'),name+': another person sees who is reviewing')
        pg.click(row+' > summary'); pg.wait_for_timeout(300)
        check('Being reviewed by Noor Haddad (you)' in pg.inner_text(row),name+': opening it as someone else updates the name')
        pg.close()
    b.close()

# ---- issue card: one stage pill, one risk sentence, dates on separate lines ----
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':844}); pg.goto(url); sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('[data-tab=issues]'); pg.click('[data-iss=jan-2027]'); pg.wait_for_timeout(200)
        card=pg.locator('.issuebox').first
        chips=[x.strip() for x in card.locator('.chip').all_inner_texts()]
        check(len(chips)==1 and chips[0].endswith('Taking stories'),name+': the issue card has one stage pill (Taking stories while pages are still empty) %s'%chips)
        check('Watch' not in card.inner_text() and 'Open for stories' not in card.inner_text(),name+': no Watch pill and no old stage name')
        check(card.locator('.dates li').count()==3,name+': three dates on separate lines')
        check('1.5 pages still need stories, 6 days left.' in card.locator('.riskline').inner_text(),name+': one risk sentence under the dates')
        check(card.locator('.riskline').count()==1 and 'Waiting stories' not in card.inner_text(),name+': the sentence is not repeated')
        pg.close()
    b.close()

# ---- Story details card: real behaviour ----
import re as _re
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w in [('desktop',1280),('phone',390)]:
        pg=b.new_page(viewport={'width':w,'height':900}); pg.goto(url); sign(pg,'Maren Holt'); pg.click('nav [data-view=team]'); pg.click('[data-tab=issues]'); pg.click('[data-iss=jan-2027]')
        R='HP-202612-0001'; row='#issue-body .story-row[data-ref="%s"]'%R
        head=lambda: pg.inner_text('#issue-body .issuebox')
        opn=lambda: (pg.click(row+' > summary') if pg.locator(row+'[open]').count()==0 else None)
        opn(); pg.wait_for_timeout(200)
        check(pg.locator(row+' .storyform select[data-mv]').evaluate("e=>e.options[e.selectedIndex].text")=='January 2027 issue',name+': the Issue dropdown shows the current issue')
        check('4 stories accepted, 4.5 of 6 pages' in head(),name+': start: 4 stories, 4.5 of 6 pages')
        check(pg.locator(row+' .pos,'+row+' [data-up],'+row+' [data-down]').count()==0 and 'Position in section' not in pg.inner_text(row),name+': the Story details card has no position text or arrows (order is on the board)')
        check(pg.locator(row+' .storyform button[disabled]').count()==0 and pg.locator(row+' [data-save]').count()==1,name+': one Save changes button, nothing greyed out')
        # section change
        pg.select_option(row+' [data-ct]','Community news'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)
        check('Saved: section set to Community news.' in pg.inner_text(row+' .storyform'),name+': Saved confirmation after a section change')
        # pages
        pg.fill(row+' [data-pg]','2'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)
        check('5 of 6 pages' in head(),name+': changing pages updates the issue count at once')
        # warning before saving into a full issue
        pg.select_option(row+' [data-mv]','feb-2027'); pg.fill(row+' [data-pg]','20'); pg.click(row+' [data-save]'); pg.wait_for_timeout(150)
        w_=pg.inner_text(row+' .storyform'); check(_re.search(r'February has [\d.]+ pages? free and this story needs 20\. Save anyway\?',w_) is not None and pg.locator(row).count()==1,name+': warning before moving into too little space')
        check(pg.locator(row+' [data-save]').inner_text()=='Save anyway',name+': the button becomes Save anyway')
        pg.fill(row+' [data-pg]','2'); pg.click(row+' [data-save]'); pg.wait_for_timeout(200)
        check(pg.locator(row).count()==0,name+': a moved story leaves the January list')
        m=pg.inner_text('#issue-body .issuebox'); check('Saved: moved to February 2027, Community news. January now has 3 pages free.' in m,name+': confirmation names the issue, section and free pages')
        check('3 stories accepted, 3 of 6 pages' in head(),name+': January counts updated straight away')
        pg.click('[data-iss=feb-2027]'); pg.wait_for_timeout(150)
        check(pg.locator('#issue-body '+row.split(' ',1)[1]).count()==1 and '2 stories accepted, 3 of 6 pages' in head(),name+': it appears in February and February counts update')
        # and back
        fr=pg.locator('#issue-body '+row.split(' ',1)[1]); fr.locator('> summary').click(); pg.wait_for_timeout(200)
        pg.select_option('#issue-body '+row.split(' ',1)[1]+' [data-mv]','jan-2027'); pg.click('#issue-body '+row.split(' ',1)[1]+' [data-save]'); pg.wait_for_timeout(200)
        check('Saved: moved to January 2027, Community news. ' in pg.inner_text('#issue-body .issuebox') and '1 story accepted' in head(),name+': moved back, February count drops')
        pg.click('[data-iss=jan-2027]'); pg.wait_for_timeout(150)
        check('4 stories accepted, 5 of 6 pages' in head(),name+': January is back to 4 stories, 5 of 6 pages')
        # locked while with the client
        pg.click('[data-sendiss]'); pg.wait_for_timeout(150); opn(); pg.wait_for_timeout(150)
        check('This issue is with the client. Use Take back from client on the issue card to make changes.' in pg.inner_text(row) and pg.locator(row+' [data-save]').count()==0,name+': locked card says why')
        pg.close()
    b.close()
print('FAILS:',fails); sys.exit(1 if fails else 0)
