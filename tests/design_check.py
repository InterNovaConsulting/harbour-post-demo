# Layout and wording checks: the filter row, the What needs you tiles, the open-story view, the Admin pattern (list first,
# edit in place, add button), capitalisation and punctuation hints, and no "section" in any visible text.
# Run: python3 tests/design_check.py
import os, re
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
EM={'C':'aoife.bell@example.com','E':'maren.holt@example.com','K':'jonas.pike@client.example.com','A':'ilse.verhoeven@example.com','AE':'noor.haddad@example.com'}
def words(n): return ' '.join(['harbour']*n)
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w,touch in [('desktop',1280,False),('phone',390,True)]:
        def new():
            ctx=b.new_context(viewport={'width':w,'height':900 if w>600 else 844},has_touch=touch,is_mobile=touch); pg=ctx.new_page(); pg.goto(url); return pg
        def sign(pg,k):
            pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.select_option('#signin-user',EM[k]); pg.click('#signin-go'); pg.wait_for_timeout(100)
        def tap(pg,sel):
            l=pg.locator(sel).first; l.scroll_into_view_if_needed(); (l.tap() if touch else l.click()); pg.wait_for_timeout(100)
        # ---------- filter row
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=team]')
        check(pg.locator('#filters-box').count()==0 and pg.locator('details:has(#q)').count()==0,name+': the filters are not in a collapsible wrapper')
        check(pg.is_visible('#q') and pg.is_visible('#fs') and pg.is_visible('#frep'),name+': Search, Status and Possible repeats are always visible')
        tops=pg.evaluate("['#q','#fs','#frep'].map(s=>Math.round(document.querySelector(s).getBoundingClientRect().top))")
        if w>600: check(max(tops)-min(tops)<40,name+': the three filters sit on one line %s'%tops)
        else: check(tops[0]<tops[1]<tops[2],name+': on a phone the filters stack %s'%tops)
        check(pg.is_hidden('#fclear'),name+': Clear is hidden while no filter is active')
        check('Showing 6 stories of 6 in the Inbox' in pg.inner_text('#listcount'),name+': the Showing line stays under the filters %r'%pg.inner_text('#listcount')[:60])
        pg.fill('#q','harbour'); check(pg.is_visible('#fclear') and pg.locator('#list .story-row').count()==2,name+': typing in Search shows Clear and filters the list')
        pg.click('#fclear'); check(pg.input_value('#q')=='' and pg.is_hidden('#fclear') and pg.locator('#list .story-row').count()==6,name+': Clear resets every filter and hides itself')
        # ---------- What needs you tiles
        tiles=pg.locator('#needs .tile'); check(tiles.count()==4,name+': What needs you is four tiles')
        check(pg.locator('#needs .needlist').count()==0 and pg.locator('#needs a').count()==0,name+': no stack of link lines and no underlined links in the tiles')
        labs=[x.strip() for x in pg.locator('#needs .tile .lbl').all_inner_texts()]; check(labs==['New stories','Need a decision','Possible repeats','Pages to fill'] and all(len(x.split())<=3 for x in labs),name+': labels are one to three words %s'%labs)
        check('January 2027' in pg.inner_text('#needs .tile:nth-of-type(4) .ksub'),name+': Pages to fill has January 2027 as a small second line')
        st=pg.evaluate("(()=>{const b=document.querySelector('#needs .tile .blk'),c=getComputedStyle(b);return [c.fontFamily.indexOf('Open Sans')>=0,c.fontSize,c.fontWeight,c.justifyContent,c.alignItems,c.textAlign]})()")
        check(st[0] and st[1]=='32px' and st[2]=='700' and st[3]=='center' and st[4]=='center',name+': the number is centred, Open Sans bold 32px %s'%st)
        pos=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>{const r=t.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width)]})")
        if w>600: check(len({x[1] for x in pos})==1 and len({x[2] for x in pos})==1,name+': four equal tiles in a row %s'%pos)
        else: check(pos[0][1]==pos[1][1] and pos[2][1]==pos[3][1] and pos[2][1]>pos[0][1] and len({x[2] for x in pos})==1,name+': two by two on a phone %s'%pos)
        att=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>{const k=t.querySelector('.blk'),c=getComputedStyle(k);return [c.borderTopWidth,c.borderTopColor,!!k.querySelector('svg')]})")
        check(all(a[0]=='2px' and a[1]=='rgb(245, 214, 152)' and a[2] for a in att),name+': tiles that need attention have the gold 2px border and a warning icon %s'%att)
        nums=[x.strip() for x in pg.locator('#needs .tile .blk').all_inner_texts()]; check(nums==['2','3','1','1.5'] or nums[0].isdigit(),name+': counts shown %s'%nums)
        tag=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>t.tagName)"); check(set(tag)=={'BUTTON'},name+': each whole tile is a button')
        pg.locator('#needs .tile').first.focus(); pg.keyboard.press('Shift+Tab'); pg.keyboard.press('Tab')
        check(pg.evaluate("getComputedStyle(document.activeElement).outlineStyle")!='none' and pg.evaluate("document.activeElement.classList.contains('tile')"),name+': a keyboard focus outline shows on a tile')
        n_new=int(nums[0]); tap(pg,'#needs .tile >> nth=0')
        check(pg.input_value('#fs')=='New' and pg.locator('#list .story-row').count()==n_new,name+': New stories opens the Inbox filtered to New, same count as the tile (%s)'%n_new)
        pg.click('#fclear'); n_open=int(nums[1]); tap(pg,'#needs .tile >> nth=1')
        check(pg.input_value('#fs')=='In review' and pg.locator('#list .story-row').count()==n_open,name+': Need a decision filters to Being reviewed, same count (%s)'%n_open)
        pg.click('#fclear'); n_rep=int(nums[2]); tap(pg,'#needs .tile >> nth=2')
        check(pg.is_checked('#frep') and pg.locator('#list .story-row').count()==n_rep,name+': Possible repeats ticks the filter, same count (%s)'%n_rep)
        tap(pg,'#needs .tile >> nth=3'); check(pg.inner_text('#h-team')=='Newsletters' and '1.5 pages still need stories' in pg.inner_text('#issue-body'),name+': Pages to fill opens the January newsletter')
        # a zero tile is quiet and still clickable
        pg.click('nav [data-view=team]'); pg.click('#fclear') if pg.is_visible('#fclear') else None
        for ref in ['HP-202612-0008','HP-202612-0002']:
            tap(pg,'#list .story-row[data-ref="%s"] > summary'%ref); tap(pg,'.story-row[open] [data-mode=notrep]'); pg.fill('.story-row[open] textarea','Different story'); tap(pg,'.story-row[open] [data-noteform] button[type=submit]')
        z=pg.evaluate("(()=>{const t=document.querySelectorAll('#needs .tile')[2],k=t.querySelector('.blk'),c=getComputedStyle(k);return [k.textContent.trim(),c.borderTopWidth,!!k.querySelector('svg'),t.querySelector('.lbl').textContent]})()")
        check(z==['0','1px',False,'Possible repeats'],name+': a zero tile stays white and quiet with the same label %s'%z)
        tap(pg,'#needs .tile >> nth=2'); check(pg.is_checked('#frep') and 'empty' in pg.inner_text('#list'),name+': a zero tile is still clickable')
        pg.context.close()
        # client tiles
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-iss=jan-2027]'); pg.click('[data-sendiss]'); sign(pg,'K'); pg.click('nav [data-view=client]')
        check(pg.locator('#client-intro .tile').count()==3 and [x.strip() for x in pg.locator('#client-intro .tile .lbl').all_inner_texts()]==['Waiting','Approved','Change asked'],name+': the client view uses the same tile row')
        n_w=int(pg.inner_text('#client-intro .tile .blk').strip()); tap(pg,'#client-intro .tile >> nth=0')
        check(pg.evaluate("document.activeElement.dataset.ans")=='waiting' and pg.locator('#client-list [data-ans=waiting]').count()==n_w,name+': the Waiting tile jumps to a waiting story and matches the list (%s)'%n_w)
        pg.context.close()
        # ---------- open story
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=team]'); tap(pg,'#list .story-row[data-ref="HP-202612-0008"] > summary'); row='#list .story-row[open]'
        meta=pg.inner_text(row+' .osmeta'); check(meta=='HP-202612-0008 · Community news · sent 10 Dec 2026 · Hamish Orr · Being reviewed by you',name+': one quiet meta line %r'%meta)
        check('hamish.orr@example.com' not in pg.inner_text(row) and pg.get_attribute(row+' .osmeta span[title]','title')=='hamish.orr@example.com',name+': the email shows only on hover')
        check(pg.locator(row+' .oshead .chip').count()==1 and pg.locator(row+' .inner > .notebox:has-text("being reviewed by")').count()==0,name+': one status pill and no separate Being reviewed box')
        ys=pg.evaluate("(()=>{const q=s=>{const e=document.querySelector('.story-row[open] '+s);return e?Math.round(e.getBoundingClientRect().top):-1};return [q('.oshead'),q('.toolsrow'),q('.reader .story'),q('.phlist'),q('.decide')]})()")
        check(ys==sorted(ys) and min(ys)>0,name+': header, tools, story text, photos, decision in that order %s'%ys)
        tb=pg.locator(row+' .toolbtn'); check(tb.count()==1 and tb.first.get_attribute('aria-label')=='Edit text' and tb.first.get_attribute('title')=='Edit text' and 'Edit' in tb.first.inner_text() and pg.evaluate("(()=>{const r=document.querySelector('.story-row[open] .toolbtn').getBoundingClientRect();return r.height>=44&&r.width>=44})()"),name+': before an edit there is one Edit tool: icon, label, aria-label, tooltip, 44px')
        check(pg.locator(row+' .toolbtn svg').count()==1 and pg.locator(row+' [data-chg]').count()==0,name+': Changes and Original are not shown until the story is edited')
        check(pg.locator(row+' .decide .btn:not(.alt)').count()==1 and 'Accept for' in pg.inner_text(row+' .decide .btn:not(.alt)'),name+': the decision area has a single primary button')
        check(pg.locator(row+' details.logbox').get_attribute('open') is None and 'History log' in pg.inner_text(row+' details.logbox > summary') and 'Decision log' not in pg.inner_text(row),name+': the log is called History log and is collapsed')
        tap(pg,row+' [data-edittext]'); cur=pg.input_value('.story-row[open] textarea'); pg.fill('.story-row[open] textarea','Updated'+cur[len(cur.split(' ')[0]):]); tap(pg,row+' form.editform button[type=submit]')
        check(pg.inner_text('#toast').startswith('Saved: story text edited by Maren Holt') and pg.get_attribute('#toast','aria-live')=='polite' and 'show' in pg.get_attribute('#toast','class'),name+': Saved is a toast announced through an aria-live region')
        check(pg.locator(row+' .okbox').count()==0 and pg.locator(row+' .edited .notebox').count()==0,name+': no permanent Saved box and no gold Edited box')
        check('Edited by Maren Holt, 12 Dec' in pg.inner_text(row+' .toolsrow') and pg.locator(row+' [data-chg=show]').count()==1 and pg.locator(row+' [data-chg=orig]').count()==1,name+': after an edit the tools row says who edited it and offers Changes and Original')
        tap(pg,row+' [data-chg=show]'); check(pg.locator(row+' .chgpanel:not(.hidden)').count()==1,name+': Changes opens in place'); tap(pg,row+' [data-chg=show]'); check(pg.locator(row+' .chgpanel:not(.hidden)').count()==0,name+': Changes toggles closed')
        tap(pg,row+' [data-chg=orig]'); check(pg.locator(row+' .chgpanel:not(.hidden)').count()==1,name+': Original opens in place'); tap(pg,row+' [data-chg=orig]'); check(pg.locator(row+' .chgpanel:not(.hidden)').count()==0,name+': Original toggles closed')
        pg.wait_for_timeout(4600); check(pg.inner_text('#toast').strip()=='' and 'show' not in pg.get_attribute('#toast','class'),name+': the toast fades after about four seconds')
        pg.context.close()
        # ---------- Admin: list first, edit in place, add button
        pg=new(); sign(pg,'A'); pg.click('nav [data-view=admin]')
        for tab,lab,h1 in [('issues','Add a newsletter','Maintain newsletters'),('cats','Add a category','Maintain categories')]:
            pg.click('[data-at=%s]'%tab); check(pg.inner_text('#h-admin')==h1 and pg.locator('[data-at=%s]'%tab).inner_text()==h1,name+': %s: the heading matches the tab name'%tab)
            order=pg.evaluate("(()=>{const b=document.querySelector('#a-body');const t=b.querySelector('table'),f=b.querySelector('form'),a=b.querySelector('[data-add]');return [!!t,!!f,Math.round(a.getBoundingClientRect().bottom)<=Math.round(t.getBoundingClientRect().top),a.textContent.trim(),a.getAttribute('aria-expanded'),a.getBoundingClientRect().right>innerWidth*0.6,t.getBoundingClientRect().top<innerHeight]})()")
            check(order[0] and not order[1] and order[2] and order[3]==lab and order[4]=='false' and order[5],name+': %s: the list comes first, the add button sits above it at the right, and the add form is closed %s'%(tab,order))
            if w>600: check(order[6],name+': %s: the list starts within the first screen at 1280'%tab)
            pg.click('[data-add]'); check(pg.locator('#a-body .addform').count()==1 and pg.locator('#a-body .addform .btn').all_inner_texts()[-2:]==['Add','Cancel'],name+': %s: the add button opens the form with Add and Cancel'%tab)
            pg.click('[data-addcancel]'); check(pg.locator('#a-body .addform').count()==0,name+': %s: Cancel closes the add form'%tab)
        heads=[x.strip() for x in pg.locator('#a-body thead th').all_inner_texts()]; check(heads==['Category','Stories','Status','Actions'] and all(heads),name+': the categories table has a heading over every column %s'%heads)
        st=[x.strip() for x in pg.locator('#a-body tbody tr td:nth-child(3)').all_inner_texts()]; check(set(st)<={'In use','Not used yet'} and 'In use' in st,name+': Status says In use or Not used yet %s'%st)
        pg.click('[data-add]'); pg.fill('#c-name','Sport'); pg.click('#f-cat button[type=submit]'); check('Added the category' in pg.inner_text('#a-body') and 'Not used yet' in pg.inner_text('#a-body') and pg.locator('#a-body .addform').count()==0,name+': adding a category confirms and closes the form')
        pg.click('[data-edit="cats:Sport"]'); check(pg.evaluate("document.querySelector('#f-catedit').closest('tr').previousElementSibling.textContent.includes('Sport')"),name+': Edit opens a panel directly under the row')
        pg.click('[data-edit="cats:Events"]'); check(pg.locator('#f-catedit').count()==1 and pg.input_value('#ce-name')=='Events',name+': only one row is open at a time, with the field filled in')
        pg.fill('#ce-name','Events and shows'); pg.click('#f-catedit button[type=submit]'); check('is now “Events and shows”' in pg.inner_text('#a-body') and 'moved with it' in pg.inner_text('#a-body'),name+': renaming a category says what changed and moves its stories')
        check(pg.locator('[data-delcat="Sport"]').count()==1 and pg.locator('[data-delcat="Events and shows"]').count()==0,name+': Remove is only offered for a category not in use')
        pg.click('[data-at=checks]'); check(pg.inner_text('#h-admin')=='Maintain checks' and pg.locator('#f-settings button[type=submit]').count()==1 and pg.locator('#f-settings button').count()==1,name+': settings sit in one compact card with one Save button')
        if w>600: check(pg.evaluate("(()=>{const f=document.querySelector('#f-settings').getBoundingClientRect();return f.height<560})()"),name+': the settings card is compact at 1280')
        pg.click('[data-at=issues]'); check(pg.locator('[data-edit]').count()==2 and 'Locked: published' in pg.inner_text('#a-body'),name+': a locked newsletter shows a short reason, no Edit')
        pg.context.close()
        # ---------- capitalisation and punctuation hints on the form
        pg=new(); bad='the harbour is calm.It was good ,really  good.I think i saw the the boat!! Visit www.harbour.co.uk at 9.30, e.g. Mr. Smith of St Ives and the RNLI. '+words(40)
        pg.fill('#f-story',bad); pg.wait_for_timeout(100)
        li=pg.locator('#shl li').all_inner_texts(); check(len(li)==5 and li[0].startswith('Sentence 1 starts with a small letter') and 'and ' in pg.inner_text('#shm') and 'more' in pg.inner_text('#shm'),name+': at most five hints, then "and N more" %s %r'%(len(li),pg.inner_text('#shm')))
        check(pg.is_visible('#sfix') and pg.inner_text('#sfix')=='Fix these for me',name+': the Fix these for me button shows')
        pg.click('#sfix'); fm=pg.inner_text('#sfxmsg'); v=pg.input_value('#f-story')
        check(fm.startswith('Fixed ') and 'double space' in fm and "‘i’" in fm and 'repeated word' in fm,name+': Fix these for me confirms what it changed %r'%fm)
        check(v.startswith('the harbour is calm. It was good, really good. I think I saw the boat! Visit www.harbour.co.uk at 9.30, e.g. Mr. Smith of St Ives and the RNLI.'),name+': only mechanical things were fixed, capitals at the start of the sentence were left %r'%v[:120])
        check(pg.locator('#shl li').all_inner_texts()[0].startswith('Sentence 1 starts with a small letter'),name+': the capital hint is still there after the fix')
        pg.fill('#f-story',words(45)+' ok.'); pg.fill('#f-title','Boxing Day Dip: Sign Up Now'); pg.wait_for_timeout(100)
        check('sentence case' in pg.inner_text('#th') and 'Try' in pg.inner_text('#th'),name+': a title in title case gets a sentence-case hint %r'%pg.inner_text('#th'))
        pg.click('#send'); pg.wait_for_timeout(150); check('Sentence' not in pg.inner_text('#summary') and 'sentence case' not in pg.inner_text('#summary'),name+': style hints never appear as errors on Send')
        pg.context.close()
        # ... and in Edit text
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=team]'); tap(pg,'#list .story-row[data-ref="HP-202612-0006"] > summary'); tap(pg,'#list .story-row[open] [data-edittext]')
        pg.fill('#list .story-row[open] textarea',bad); pg.wait_for_timeout(100)
        check(pg.locator('#list .story-row[open] .hintlist li').count()==5 and pg.is_visible('#list .story-row[open] [data-sfix]'),name+': Edit text shows the same hints and the Fix these for me button')
        tap(pg,'#list .story-row[open] [data-sfix]'); check(pg.inner_text('#list .story-row[open] .stylebox .okbox').startswith('Fixed ') and 'I think I saw' in pg.input_value('#list .story-row[open] textarea'),name+': Fix these for me works in Edit text and confirms')
        pg.context.close()
    # ---------- no "section" in any visible text, for every role
    pat=re.compile(r'.{0,40}\bsections?\b.{0,40}',re.I); found={}
    def scan(pg,tag):
        t=pg.evaluate("document.body.innerText")+' '+pg.evaluate("[...document.querySelectorAll('[title],[aria-label],[placeholder],[alt]')].map(e=>[e.title,e.getAttribute('aria-label'),e.placeholder,e.alt].join(' ')).join(' ')")
        for m in pat.finditer(t): found.setdefault(m.group(0).replace('\n',' '),tag)
    for k in ['V','C','E','AE','K','A']:
        ctx=b.new_context(viewport={'width':1280,'height':900}); pg=ctx.new_page(); pg.goto(url); scan(pg,k+':form')
        if k!='V':
            pg.click('#staff-link'); pg.select_option('#signin-user',EM[k]); pg.click('#signin-go')
            for v in pg.eval_on_selector_all('nav [data-view]','n=>n.filter(x=>x.offsetParent).map(x=>x.dataset.view)'):
                pg.click('nav [data-view=%s]'%v); pg.wait_for_timeout(100); scan(pg,k+':'+v)
                for sel in ['[data-tab=declined]','[data-iss]','[data-rt]','[data-at]','[data-add]','[data-edit]','#list .story-row > summary','#issue-body .story-row > summary','#mine-body .story-row > summary','[data-edittext]']:
                    loc=pg.locator(sel)
                    for i in range(min(loc.count(),4)):
                        try:
                            if loc.nth(i).is_visible(): loc.nth(i).click(timeout=1500); pg.wait_for_timeout(60); scan(pg,k+':'+v+':'+sel)
                        except Exception: pass
        ctx.close()
    check(not found,'no visible text, title or label says "section" in any view for any role %s'%list(found.items())[:5])
    b.close()
print('FAILS:',fails)
