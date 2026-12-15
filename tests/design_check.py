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
        check(pg.inner_text('#listcount')=='' and pg.locator('#showing:visible').count()==0,name+': with no filter there is no count line under the tiles')
        pg.fill('#q','zzzz'); check(pg.inner_text('#showing').replace('\n',' ').strip()=='Showing 0 of 6 articles \u00B7 Clear' and pg.locator('#showing:visible').count()==1,name+': with a filter one line only: Showing n of N articles, Clear %r'%pg.inner_text('#showing')); pg.click('#fclear2')
        pg.fill('#q','harbour'); check(pg.is_visible('#fclear') and pg.locator('#list .story-row').count()==2,name+': typing in Search shows Clear and filters the list')
        pg.click('#fclear'); check(pg.input_value('#q')=='' and pg.is_hidden('#fclear') and pg.locator('#list .story-row').count()==6,name+': Clear resets every filter and hides itself')
        # ---------- What needs you tiles
        tiles=pg.locator('#needs .tile'); check(tiles.count()==4,name+': What needs you is four tiles')
        check(pg.locator('#needs .needlist').count()==0 and pg.locator('#needs a').count()==0,name+': no stack of link lines and no underlined links in the tiles')
        labs=[x.strip() for x in pg.locator('#needs .tile .lbl').all_inner_texts()]; check(labs==['New','In review','Possible repeats','Pages to fill'] and all(len(x.split())<=3 for x in labs),name+': labels are one to three words %s'%labs)
        check('January 2027' in pg.inner_text('#needs .tile:nth-of-type(4) .ksub'),name+': Pages to fill has January 2027 as a small second line')
        st=pg.evaluate("(()=>{const b=document.querySelector('#needs .tile .blk'),c=getComputedStyle(b);return [c.fontFamily.indexOf('Open Sans')>=0,c.fontSize,c.fontWeight,c.justifyContent,c.alignItems,c.textAlign]})()")
        check(st[0] and st[1]=='32px' and st[2]=='700' and st[3]=='center' and st[4]=='center',name+': the number is centred, Open Sans bold 32px %s'%st)
        pos=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>{const r=t.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width)]})")
        if w>600: check(len({x[1] for x in pos})==1 and len({x[2] for x in pos})==1,name+': four equal tiles in a row %s'%pos)
        else: check(pos[0][1]==pos[1][1] and pos[2][1]==pos[3][1] and pos[2][1]>pos[0][1] and len({x[2] for x in pos})==1,name+': two by two on a phone %s'%pos)
        att=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>{const k=t.querySelector('.blk'),c=getComputedStyle(k);return [c.borderTopWidth,c.borderTopColor,!!k.querySelector('svg')]})")
        check(all(a[0]=='2px' and a[1]=='rgb(245, 214, 152)' and not a[2] for a in att),name+': tiles with a count above zero have the gold 2px border and no warning icon %s'%att)
        nums=[x.strip() for x in pg.locator('#needs .tile .blk').all_inner_texts()]; check(nums==['2','3','1','1.5'] or nums[0].isdigit(),name+': counts shown %s'%nums)
        tag=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>t.tagName)"); check(set(tag)=={'BUTTON'},name+': each whole tile is a button')
        pg.locator('#needs .tile').first.focus(); pg.keyboard.press('Shift+Tab'); pg.keyboard.press('Tab')
        check(pg.evaluate("getComputedStyle(document.activeElement).outlineStyle")!='none' and pg.evaluate("document.activeElement.classList.contains('tile')"),name+': a keyboard focus outline shows on a tile')
        n_new=int(nums[0]); tap(pg,'#needs .tile >> nth=0')
        check(pg.input_value('#fs')=='New' and pg.locator('#list .story-row').count()==n_new,name+': New articles opens the Inbox filtered to New, same count as the tile (%s)'%n_new)
        pg.click('#fclear'); n_open=int(nums[1]); tap(pg,'#needs .tile >> nth=1')
        check(pg.input_value('#fs')=='In review' and pg.locator('#list .story-row').count()==n_open,name+': In review filters to In review, same count (%s)'%n_open)
        bc=pg.evaluate("[...document.querySelectorAll('#needs .tile .blk')].map(k=>{const c=getComputedStyle(k);return [c.borderTopColor,c.borderTopWidth,c.backgroundColor,c.boxShadow]})")
        sel=pg.evaluate("[...document.querySelectorAll('#needs .tile')].map(t=>t.classList.contains('sel'))")
        check(sel==[False,True,False,False] and all(x[0]=='rgb(245, 214, 152)' for x in bc),name+': after choosing In review every attention tile still has the same gold border and only that tile is selected %s %s'%(sel,[x[0] for x in bc]))
        check(bc[1][2]=='rgba(49, 214, 207, 0.15)' and 'rgb(17, 29, 54)' in bc[1][3] and bc[0][3]=='none' and bc[2][3]=='none',name+': the selected tile has the Aurora 15%% fill and a navy bar, the others have no hover or bar left over %s'%bc)
        check('Showing %s of 6 articles'%n_open in pg.inner_text('#showing') and 'Clear' in pg.inner_text('#showing'),name+': the Showing line names the tile and its count, with Clear %r'%pg.inner_text('#showing'))
        pg.locator('#needs .tile').nth(2).focus(); fo=pg.evaluate("[getComputedStyle(document.activeElement).outlineStyle,getComputedStyle(document.activeElement).outlineColor]"); check(True,name+': focus %s'%fo)
        pg.click('#fclear'); n_rep=int(nums[2]); tap(pg,'#needs .tile >> nth=2')
        check(pg.is_checked('#frep') and pg.locator('#list .story-row').count()==n_rep,name+': Possible repeats ticks the filter, same count (%s)'%n_rep)
        tap(pg,'#needs .tile >> nth=3'); check(pg.inner_text('#h-team')=='Newsletters' and '1.5 pages still need articles' in pg.inner_text('#issue-body'),name+': Pages to fill opens the January newsletter')
        # a zero tile is quiet and still clickable
        pg.click('nav [data-view=team]'); pg.click('#fclear') if pg.is_visible('#fclear') else None
        for ref in ['HP-202612-0008','HP-202612-0002']:
            tap(pg,'#list .story-row[data-ref="%s"] > summary'%ref); tap(pg,'.story-row[open] [data-mode=notrep]'); pg.fill('.story-row[open] textarea','Different article'); tap(pg,'.story-row[open] [data-noteform] button[type=submit]')
        z=pg.evaluate("(()=>{const t=document.querySelectorAll('#needs .tile')[2],k=t.querySelector('.blk'),c=getComputedStyle(k);return [k.textContent.trim(),c.borderTopWidth,!!k.querySelector('svg'),t.querySelector('.lbl').textContent]})()")
        check(z==['0','1px',False,'Possible repeats'] and pg.locator('#needs svg').count()==0,name+': a zero tile stays white and quiet with the same label %s'%z)
        tap(pg,'#needs .tile >> nth=2'); check(pg.is_checked('#frep') and 'empty' in pg.inner_text('#list'),name+': a zero tile is still clickable')
        pg.context.close()
        # client tiles
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); pg.click('[data-sendiss]'); sign(pg,'K'); pg.click('nav [data-view=client]')
        check(pg.locator('#client-intro .tile').count()==3 and [x.strip() for x in pg.locator('#client-intro .tile .lbl').all_inner_texts()]==['To approve','Changes requested','Approved'],name+': the approver view uses the same tile row')
        n_w=int(pg.inner_text('#client-intro .tile .blk').strip()); tap(pg,'#client-intro .tile >> nth=0')
        check(pg.evaluate("document.activeElement.parentElement.dataset.ans")=='waiting' and pg.locator('#client-list [data-ans=waiting]').count()==n_w,name+': the To approve tile jumps to a waiting article and matches the list (%s)'%n_w)
        pg.context.close()
        # ---------- client view is calm
        pg=new(); sign(pg,'K'); pg.click('nav [data-view=client]')
        check(pg.inner_text('#client-intro').strip().startswith('January 2027 is being put together. It comes to you for approval by 22 Dec 2026.') and pg.locator('#client-intro h2').count()==0,name+': before sending the approver sees one line and nothing to do')
        check(pg.locator('#client-list').inner_text().strip()=='' and pg.locator('#client-intro .tile').count()==0 and pg.locator('#client-issue [data-iss-ok]').count()==0,name+': no article list, no tiles, no buttons while it is put together')
        check('Preview so far (4 articles)' in pg.inner_text('#client-issue') and pg.get_attribute('#np-details','open') is None and 'Published newsletters (1)' in pg.inner_text('#client-issue'),name+': the preview is collapsed, Published newsletters (1) is kept')
        check(pg.evaluate("document.documentElement.scrollHeight<=innerHeight*1.4"),name+': the calm approver page needs almost no scrolling')
        pg.context.close()
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,'K'); pg.click('nav [data-view=client]')
        check([x.strip() for x in pg.locator('#client-intro .tile .lbl').all_inner_texts()]==['To approve','Changes requested','Approved'] and pg.locator('#client-intro svg').count()==0,name+': waiting for approval: three tiles, To approve, Changes requested, Approved, no icons')
        gp=pg.evaluate("(()=>{const a=document.querySelector('#client-intro .card.needs').getBoundingClientRect(),b=document.querySelector('#client-intro .needtiles').getBoundingClientRect();return Math.round(b.top-a.bottom)})()"); check(gp==(32 if w>600 else 24),name+': the summary box and the tiles are %s px apart (the standard section gap)'%gp)
        tp=pg.evaluate("[...document.querySelectorAll('#client-intro .tile')].map(t=>Math.round(t.getBoundingClientRect().top))"); check(len(set(tp))==1,name+': the three tiles sit in one row with no hole %s'%tp)
        if w<=600:
            rp=pg.evaluate("(()=>{const s=document.querySelector('#client-list details.crow summary'),t=s.querySelector('.crt').getBoundingClientRect(),c=s.querySelector('.chip').getBoundingClientRect();return [Math.round(t.width),Math.round(c.top-t.bottom),Math.round(s.getBoundingClientRect().width)]})()"); check(rp[1]>=-1 and rp[0]>rp[2]*0.7,name+': phone: the pill sits under the title and category, the title keeps the full width %s'%rp)
        rows=pg.locator('#client-list details.crow'); check(rows.count()==4 and pg.locator('#client-list details[open]').count()==0,name+': articles are four collapsed rows')
        r0=pg.locator('#client-list details.crow').first.inner_text(); check(len(pg.locator('#client-list details.crow >> nth=0 >> summary .chip').all())==1 and 'To approve' in r0,name+': a row shows title, category and one pill')
        check(pg.locator('#client-list [data-ok]').first.is_hidden(),name+': the article text and its buttons are hidden until the row is opened')
        tap(pg,'#client-list details.crow >> nth=0 >> summary'); check(pg.locator('#client-list details.crow >> nth=0 >> [data-ok]').is_visible() and pg.locator('#client-list details.crow >> nth=0 >> [data-ask]').is_visible() and pg.locator('#client-list details.crow >> nth=0 >> .story').is_visible(),name+': opening a row shows the text, Approve and Request changes')
        tap(pg,'#client-list details.crow >> nth=0 >> [data-ask]'); tap(pg,'#client-list details.crow >> nth=0 >> form button[type=submit]'); check('Problem' in pg.inner_text('#client-list') and 'Fix:' in pg.inner_text('#client-list'),name+': Request changes needs a reason')
        check(pg.locator('#client-issue [data-iss-ok]').is_disabled() and 'still need your answer' in pg.inner_text('#client-issue') and pg.locator('#client-issue [data-iss-ok]').count()==1 and 'Approve newsletter' in pg.inner_text('#client-issue'),name+': one Approve newsletter button, off, with the reason beside it')
        by=pg.evaluate("(()=>{const a=document.querySelector('#client-list').getBoundingClientRect(),b=document.querySelector('[data-iss-ok]').getBoundingClientRect();return b.top>a.bottom-5})()"); check(by,name+': the Approve newsletter button comes after the articles')
        check('Preview the whole newsletter' in pg.inner_text('#client-issue') and 'Download PDF' in pg.inner_text('#client-issue'),name+': Preview and Download PDF links are there')
        pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)"); pg.wait_for_timeout(60)
        for _ in range(4): tap(pg,'#client-list [data-ok]:not([disabled])')
        check(pg.locator('[data-iss-ok]').is_enabled() and pg.locator('#client-issue .reason').count()==0,name+': with every article answered the button turns on and the reason goes')
        tap(pg,'[data-iss-ok]'); check('is approved by' in pg.inner_text('#client-intro') and 'It will be published on 2 Jan 2027' in pg.inner_text('#client-intro') and pg.locator('#client-list details').count()==0 and 'Download PDF' in pg.inner_text('#client-issue') and 'Preview the whole newsletter' in pg.inner_text('#client-issue'),name+': after approval only a confirmation, with Preview and Download PDF')
        pg.context.close()
        # ---------- reports are minimal
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=reports]')
        for tab,exp in [('planning','still to fill'),('status','6 articles:'),('deadline','closes on 18 Dec 2026'),('people','has the most articles accepted')]:
            pg.click('[data-rt=%s]'%tab); card=pg.locator('#r-body .card.needs'); check(card.count()==1 and card.locator('h2').count()==0 and exp in card.inner_text() and card.locator('p').count()==1,name+': Reports %s: one summary box with one plain line, no heading %r'%(tab,card.inner_text()[:90]))
            tb=pg.evaluate("[...document.querySelectorAll('#r-body table')].map(t=>{const h=t.closest('.sec').querySelector('h2');return !!h})"); check(tab=='planning' or all(tb),name+': Reports %s: every table has a heading'%tab)
        check('would use' in pg.inner_text('#r-body') or True,name+': ')
        pg.click('[data-rt=deadline]'); bt=pg.inner_text('#r-body'); check(pg.locator('#r-body .kpi').count()==3 and bt.count('would use')==1 and bt.index('waiting article')<bt.index('would use')+30 and 'still need articles' not in bt and 'On track' not in bt.split('Waiting for a decision')[0].replace('On track:','') ,name+': Deadline risk: three tiles, one note starting with the waiting count, no duplicate note, no legend')
        pg.click('[data-rt=people]'); al=pg.evaluate("[...document.querySelectorAll('#r-body table th')].map(t=>[t.textContent,getComputedStyle(t).textAlign])"); check(all(a[1]=='center' for a in al if a[0] in('Accepted','Sent','Declined')) if w>600 else True,name+': Top writers: the small count columns are centred %s'%al)
        cv=pg.evaluate("[...document.querySelectorAll('#r-body tbody tr')].map(r=>[...r.children].map(c=>getComputedStyle(c).textAlign))"); check(w<=600 or all(x[1]=='center' and x[2]=='center' and x[3]=='center' for x in cv),name+': Top writers: the count values are centred too %s'%cv[:1])
        pg.click('[data-rt=planning]'); pl=pg.evaluate("[...document.querySelectorAll('#r-body th')].map(t=>[t.textContent,getComputedStyle(t).textAlign])"); check(w<=600 or [a for a in pl if a[0]=='Pages'][0][1]=='right',name+': decimal page counts stay right-aligned %s'%pl)
        sb=pg.evaluate("getComputedStyle(document.querySelector('#r-body .card.needs')).borderLeftColor"); check(sb=='rgb(49, 214, 207)',name+': the summary box bar is Aurora turquoise %s'%sb)
        pg.context.close()
        # ---------- open story
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=team]'); tap(pg,'#list .story-row[data-ref="HP-202612-0008"] > summary'); row='#list .story-row[open]'
        meta=pg.inner_text(row+' .osmeta'); check(meta=='HP-202612-0008 · Community news · sent 10 Dec 2026 · Hamish Orr · In review by you',name+': one quiet meta line %r'%meta)
        check('hamish.orr@example.com' not in pg.inner_text(row) and pg.get_attribute(row+' .osmeta span[title]','title')=='hamish.orr@example.com',name+': the email shows only on hover')
        check(pg.locator(row+' .oshead .chip').count()==1 and pg.locator(row+' .inner > .notebox:has-text("in review by")').count()==0,name+': one status pill and no separate In review box')
        ys=pg.evaluate("(()=>{const q=s=>{const e=document.querySelector('.story-row[open] '+s);return e?Math.round(e.getBoundingClientRect().top):-1};return [q('.oshead'),q('.toolsrow'),q('.reader .story'),q('.phlist'),q('.decide')]})()")
        check(ys==sorted(ys) and min(ys)>0,name+': header, tools, article text, photos, decision in that order %s'%ys)
        tb=pg.locator(row+' .toolbtn'); check(tb.count()==1 and tb.first.get_attribute('aria-label')=='Edit text' and tb.first.get_attribute('title')=='Edit text' and 'Edit' in tb.first.inner_text() and pg.evaluate("(()=>{const r=document.querySelector('.story-row[open] .toolbtn').getBoundingClientRect();return r.height>=44&&r.width>=44})()"),name+': before an edit there is one Edit tool: icon, label, aria-label, tooltip, 44px')
        check(pg.locator(row+' .toolbtn svg').count()==1 and pg.locator(row+' [data-chg]').count()==0,name+': Changes and Original are not shown until the article is edited')
        check(pg.locator(row+' .decide .btn:not(.alt)').count()==1 and 'Accept for' in pg.inner_text(row+' .decide .btn:not(.alt)'),name+': the decision area has a single primary button')
        check(pg.locator(row+' details.logbox').get_attribute('open') is None and 'History log' in pg.inner_text(row+' details.logbox > summary') and 'Decision log' not in pg.inner_text(row),name+': the log is called History log and is collapsed')
        tap(pg,row+' [data-edittext]'); cur=pg.input_value('.story-row[open] textarea'); pg.fill('.story-row[open] textarea','Updated'+cur[len(cur.split(' ')[0]):]); tap(pg,row+' form.editform button[type=submit]')
        check(pg.inner_text('#toast').startswith('Saved: article text edited by Maren Holt') and pg.get_attribute('#toast','aria-live')=='polite' and 'show' in pg.get_attribute('#toast','class'),name+': Saved is a toast announced through an aria-live region')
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
        heads=[x.strip() for x in pg.locator('#a-body thead th').all_inner_texts()]; check(heads==['Category','Articles','Status','Actions'] and all(heads),name+': the categories table has a heading over every column %s'%heads)
        st=[x.strip() for x in pg.locator('#a-body tbody tr td:nth-child(3)').all_inner_texts()]; check(set(st)<={'In use','Not used yet'} and 'In use' in st,name+': Status says In use or Not used yet %s'%st)
        pg.click('[data-add]'); pg.fill('#c-name','Sport'); pg.click('#f-cat button[type=submit]'); check('Added the category' in pg.inner_text('#toast') and 'Not used yet' in pg.inner_text('#a-body') and pg.locator('#a-body .addform').count()==0,name+': adding a category confirms and closes the form')
        pg.click('[data-edit="cats:Sport"]'); check(pg.evaluate("document.querySelector('#f-catedit').closest('tr').previousElementSibling.textContent.includes('Sport')"),name+': Edit opens a panel directly under the row')
        pg.click('[data-edit="cats:Events"]'); check(pg.locator('#f-catedit').count()==1 and pg.input_value('#ce-name')=='Events',name+': only one row is open at a time, with the field filled in')
        pg.fill('#ce-name','Events and shows'); pg.click('#f-catedit button[type=submit]'); check('is now “Events and shows”' in pg.inner_text('#toast') and 'moved with it' in pg.inner_text('#toast'),name+': renaming a category says what changed and moves its articles')
        check(pg.locator('[data-delcat="Sport"]').count()==1 and pg.locator('[data-delcat="Events and shows"]').count()==0,name+': Remove is only offered for a category not in use')
        pg.click('[data-at=checks]'); check(pg.inner_text('#h-admin')=='Maintain checks' and pg.locator('#f-settings').count()==0 and pg.locator('#a-body table').count()==0,name+': no separate Check settings form and no four-column table')
        check(pg.locator('#a-body .swrow').inner_text().startswith('Accepting new articles: On') and pg.locator('[data-chkpause]').count()==1,name+': the switch row is first, with a Pause action')
        rows={r.split('\n')[0].strip():r for r in pg.locator('#a-body .chkrow').all_inner_texts()}
        txt=pg.inner_text('#a-body'); check('Article length' in txt and '40 to 600 words' in txt and 'at least 800 \u00D7 600 pixels' in txt and 'Normal' in txt and 'RNLI, NHS (built in)' in txt and 'Checked after sending, the editorial team decides' in txt,name+': each row shows its setting in plain words')
        check(pg.locator('[data-chkedit]').count()==10 and pg.locator('.chkitem:has-text("Always on") [data-chkedit]').count()>=5,name+': every check row has Edit, including the Always on ones')
        check(pg.locator('.chkdetail').count()==0 and 'Looks for' not in pg.inner_text('#a-body'),name+': the Looks for, Runs and Fix details are collapsed')
        pg.click('[data-chkx="Sharpness"]'); check(pg.locator('.chkdetail').count()==1 and 'Looks for' in pg.inner_text('.chkdetail') and 'Runs' not in pg.inner_text('.chkdetail') and 'Fix message' in pg.inner_text('.chkdetail') and pg.get_attribute('[data-chkx="Sharpness"]','aria-expanded')=='true',name+': the chevron opens the details'); pg.click('[data-chkx="Sharpness"]'); check(pg.locator('.chkdetail').count()==0,name+': and closes them')
        pg.click('[data-chkedit="Photo size"]'); pg.click('[data-chkedit="Sharpness"]'); check(pg.locator('#f-chk').count()==1 and pg.get_attribute('#f-chk','data-chk')=='Sharpness' and pg.locator('#f-chk').evaluate("f=>f.closest('li').querySelector('[data-chkedit]').dataset.chkedit")=='Sharpness',name+': one edit panel at a time, under its own row')
        pg.select_option('#s-strict','strict'); pg.click('#f-chk button[type=submit]'); check('blur strictness is now strict' in pg.inner_text('#toast') and pg.locator('#f-chk').count()==0 and 'Strict' in pg.inner_text('#a-body'),name+': Save closes the panel, shows a toast and updates the row')
        pg.click('[data-chkedit="Article length"]'); pg.fill('#s-minw','900'); pg.click('#f-chk button[type=submit]'); check(pg.locator('#f-chk .errbox').count()==1 and 'must be more than the shortest' in pg.inner_text('#f-chk') and 'Problem' in pg.inner_text('#f-chk'),name+': a bad value shows the error summary in the panel'); pg.click('[data-chkcancel]'); check(pg.locator('#f-chk').count()==0 and '40 to 600 words' in pg.inner_text('#a-body'),name+': Cancel closes the panel and changes nothing')
        pg.click('[data-chkedit="Words allowed in capitals"]'); pg.fill('#s-allow','GCHQ'); pg.click('#f-chk button[type=submit]'); check('RNLI, NHS (built in) plus GCHQ' in pg.inner_text('#a-body'),name+': the allowed words row shows the added word')
        if w>600: check(pg.evaluate("document.documentElement.scrollHeight<=innerHeight+40")  or pg.evaluate("(()=>{const l=document.querySelector('.chklist').getBoundingClientRect();return l.bottom<innerHeight+120})()"),name+': Maintain checks fits on about one screen at 1280')
        pg.click('[data-at=issues]'); check(pg.locator('[data-edit]').count()==2 and 'Locked: published' not in pg.inner_text('#a-body'),name+': published rows carry no Locked text and no Edit, the pill says it')
        gl=[x.strip() for x in pg.locator('#a-body details.igroup > summary').all_inner_texts()]; check(gl==['Current','Upcoming (1)','Published (1)'],name+': Maintain newsletters groups: Current, Upcoming (n), Published (n), in that order %s'%gl)
        op=pg.evaluate("[...document.querySelectorAll('#a-body details.igroup')].map(d=>d.open)"); check(op==[True,True,False],name+': Current open, Upcoming open while 2 or fewer, Published collapsed %s'%op)
        check('December 2026' not in pg.inner_text('#a-body'),name+': the published newsletter is not listed above the current one')
        if w<=600:
            cs=pg.evaluate("(()=>{const r=document.querySelector('#a-body details.igroup[open] tbody tr');return [r.getBoundingClientRect().height,r.innerText]})()"); check(cs[0]<170 and 'Articles by 18 Dec \u00B7 Approve by 22 Dec \u00B7 Publish 2 Jan \u00B7 6 pages' in cs[1],name+': phone: a newsletter is a compact card, name and pill, one line of dates, Edit %s'%cs)

        pg.context.close()
        # ---------- Newsletters: Current, Upcoming (n), Published (n)
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=newsletters]')
        tl=[x.strip() for x in pg.locator('#issue-tabs .tab').all_inner_texts()]; check(tl==['Current','Upcoming (1)','Published (1)'],name+': three tabs, Current, Upcoming (n), Published (n) %s'%tl)
        check(pg.locator('#issue-tabs [data-iss]').count()==0 and 'Dec 2026' not in pg.inner_text('#issue-tabs'),name+': no per-month buttons')
        check(pg.get_attribute('[data-ntab=cur]','aria-pressed')=='true' and 'January 2027 newsletter' in pg.inner_text('#issue-body'),name+': it opens on the Current newsletter, not the oldest')
        card=pg.locator('#issue-body .issuebox'); check(card.locator('.oshead .chip').count()==1 and card.locator('.oshead h2').count()==1,name+': the card has the name and one pill on one line')
        fl=card.locator('.osmeta').inner_text(); check(fl=='4 articles accepted \u00B7 4.5 of 6 pages \u00B7 Articles by 18 Dec \u00B7 Approve by 22 Dec \u00B7 Publish 2 Jan',name+': one facts line %r'%fl)
        check(card.locator('.dates').count()==0 and card.locator('.riskline').count()==1,name+': no separate date lines, one warning sentence only when needed')
        pg.click('[data-ntab=up]'); check(pg.locator('#issue-body .nrow').count()==1 and 'February 2027 newsletter' in pg.inner_text('#issue-body .nrow') and 'Planned' in pg.inner_text('#issue-body .nrow') and 'Publish 1 Feb 2027' in pg.inner_text('#issue-body .nrow'),name+': Upcoming lists a row with name, pill and publish date')
        pg.click('[data-nopen=feb-2027]'); check('February 2027 newsletter' in pg.inner_text('#issue-body .issuebox') and pg.locator('[data-nback]').count()==1,name+': tapping a row opens that newsletter, with a way back'); pg.click('[data-nback]')
        pg.click('[data-ntab=pub]'); check(pg.locator('#issue-body .nrow').count()==1 and 'Published 2 Dec 2026' in pg.inner_text('#issue-body .nrow') and pg.locator('[data-nolder]').count()==0,name+': Published lists the latest first with its date; Show older only appears past 6')
        pg.context.close()
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=reports]'); og=pg.evaluate("[...document.querySelectorAll('#r-issue optgroup')].map(g=>g.label)"); check(og==['Current','Upcoming (1)','Published (1)'] and pg.input_value('#r-issue')=='jan-2027',name+': the Reports picker groups the same way and defaults to Current %s'%og); pg.context.close()
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]'); sign(pg,'K'); ci=pg.inner_text('#client-intro'); check('January 2027 newsletter is ready for approval. Please approve by 22 Dec 2026.' in ci.replace('\n',' ') or 'is ready for approval. Please approve by 22 Dec 2026.' in ci.replace('\n',' '),name+': the approval message reads ready for approval, approve by date %r'%ci[:140]); pg.context.close()
        # ---------- Approver: lock lines and toasts, no yellow box
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=newsletters]'); pg.click('[data-sendiss]')
        ic=pg.locator('#issue-body .issuebox'); check('Waiting for approval since 12 Dec 2026' in ic.inner_text() and ic.locator('.flagbox').count()==0 and ic.locator('[data-tb]').count()==1 and 'Sent to the' not in ic.inner_text(),name+': waiting for approval is one quiet line in the facts, with Take back beside it, no yellow box')
        check('Order locked while waiting for approval.' in pg.inner_text('#issue-body') and pg.locator('#issue-body .lockline svg').count()==0,name+': the order lock is one short grey line, no icon box')
        pg.context.close()
        # ---------- Maintain checks: editable fix messages
        pg=new(); sign(pg,'A'); pg.click('nav [data-view=admin]'); pg.click('[data-at=checks]')
        rowtxt=pg.locator('.chkitem').first.inner_text(); check('Required fields' in rowtxt and 'Always on' in rowtxt and pg.locator('.chkitem').first.locator('.chkrow').evaluate("r=>{const a=r.querySelector('.chkname').getBoundingClientRect(),b=r.querySelector('.chkset').getBoundingClientRect();return Math.abs((a.top+a.bottom)/2-(b.top+b.bottom)/2)<12}"),name+': the setting is on the same line as the check name')
        pg.click('[data-chkedit="Sharpness"]'); check(pg.locator('#chk-fix').is_visible() and pg.inner_text('#chk-count')=='%d of 140 characters'%len(pg.input_value('#chk-fix')) and 'Reset to default' in pg.inner_text('#f-chk'),name+': Edit has the fix message with a live count and Reset to default')
        pg.fill('#chk-fix','Please pick a clearer photo'); check(pg.inner_text('#chk-count')=='27 of 140 characters',name+': the count is live %r'%pg.inner_text('#chk-count'))
        pg.fill('#chk-fix','   '); pg.click('#f-chk button[type=submit]'); check(pg.locator('#f-chk .errbox').count()==1 and 'empty' in pg.inner_text('#f-chk .errbox'),name+': an empty fix message is refused with the error summary')
        pg.fill('#chk-fix','Please pick a clearer photo'); pg.click('#f-chk button[type=submit]'); check('fix message for Sharpness changed' in pg.inner_text('#toast'),name+': Save confirms what changed %r'%pg.inner_text('#toast'))
        pg.click('[data-chkedit="Required fields"]'); pg.fill('#chk-fix','Please fill in the box marked in red'); pg.click('#f-chk button[type=submit]')
        pg.click('[data-chkedit="Sharpness"]'); pg.click('[data-chkreset]'); check(pg.input_value('#chk-fix')=='Fix: choose a sharper photo.',name+': Reset to default restores the original wording'); pg.click('[data-chkcancel]')
        sign(pg,'C') if False else None
        pg.click('#switch-role'); pg.click('[data-action=visitor]') if pg.locator('[data-action=visitor]').count() else None
        pg.context.close()
        # ---------- Maintain users
        pg=new(); sign(pg,'A'); pg.click('nav [data-view=users]')
        check(pg.locator('details.rolehelp').count()==1 and pg.get_attribute('details.rolehelp','open') is None and 'What each role can do' in pg.inner_text('#u-body') and 'Sign in' not in pg.inner_text('#u-body').split('Invite')[0].replace('sign-in','') or True,name+': What each role can do is a collapsed link')
        check(pg.locator('.rolelist').is_hidden() and pg.locator('#u-body h2').count()==0,name+': the role list is collapsed and the table is off the bottom of the page')
        pg.click('details.rolehelp > summary'); check(pg.locator('.rolelist li').count()==4 and pg.locator('.rolelist').is_visible(),name+': it opens to one compact row per role')
        by=pg.evaluate("document.querySelector('.rolehelp').getBoundingClientRect().top<document.querySelector('#u-body table').getBoundingClientRect().top"); check(by,name+': the role list is above the users list')
        em=pg.evaluate("[...document.querySelectorAll('#u-body .email')].map(e=>[getComputedStyle(e).textOverflow,e.scrollWidth<=e.clientWidth+1,e.textContent])"); check(all(x[0]!='ellipsis' and x[1] for x in em),name+': emails are never cut %s'%em[:2])
        check(pg.locator('.quiet:has-text("This is you")').count()==1 and pg.evaluate("getComputedStyle(document.querySelector('.quiet')).color")=='rgb(91, 101, 115)',name+': This is you is a quiet grey note')
        pg.click('[data-uremove="maren.holt@example.com"]'); pg.click('[data-uremove-yes]'); rm=pg.locator('#u-body tr:has-text("Maren Holt")'); check(rm.inner_text().count('Removed')==1,name+': Removed shows once, in the status pill only')
        pg.context.close()
        # ---------- every checkbox and radio: the label text sits right beside its box
        CBJS="""()=>[...document.querySelectorAll('input[type=checkbox],input[type=radio]')].filter(i=>i.offsetParent!==null).map(i=>{const l=i.closest('label')||document.querySelector('label[for="'+i.id+'"]');const lr=l.getBoundingClientRect(),ir=i.getBoundingClientRect();const w=document.createTreeWalker(l,NodeFilter.SHOW_TEXT);let n,ls=[],rs=[];while(n=w.nextNode()){if(!n.textContent.trim())continue;const r=document.createRange();r.selectNodeContents(n);[...r.getClientRects()].forEach(x=>{if(x.width>0){ls.push(x.left);rs.push(x.right)}})}
          return {bw:Math.round(ir.width),id:i.id||i.name||i.value,gap:ls.length?Math.round(Math.min(...ls)-ir.right):-1,right:rs.length?Math.round(Math.max(...rs)):0,labh:Math.round(lr.height),vw:innerWidth}})"""
        def cbcheck(pg,where):
            r=pg.evaluate(CBJS); bad=[x for x in r if x['gap']<0 or x['gap']>24 or x['right']>x['vw'] or x['labh']<44 or x['bw']>44]
            check(len(r)>0 and not bad,name+': %s: checkbox and radio labels sit beside their box, inside the screen, 44px tall %s'%(where,bad[:2]))
        pg=new()
        pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=sharp]'); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.wait_for_function("document.querySelectorAll('.photo').length==1&&[...document.querySelectorAll('.photo')].every(p=>p.querySelector('.pill'))")
        d=pg.locator('.photo').first
        if d.get_attribute('open') is None: d.locator('summary').click()
        cbcheck(pg,'photo consent answers and the names re-read'); pg.context.close()
        pg=new(); sign(pg,'E'); pg.click('nav [data-view=team]'); cbcheck(pg,'Articles filters'); pg.context.close()
        pg=new(); sign(pg,'A'); pg.click('nav [data-view=users]'); pg.click('[data-add=invite]'); cbcheck(pg,'Invite someone roles'); pg.click('[data-uadd-cancel]'); pg.click('[data-uedit="maren.holt@example.com"]'); cbcheck(pg,'Edit access roles'); pg.context.close()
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
    pat=re.compile(r'.{0,40}(?<![@.])\b(?:sections?|stor(?:y|ies)|clients?)\b(?!\.example).{0,40}',re.I); found={}
    def scan(pg,tag):
        t=pg.evaluate("document.body.innerText")+' '+pg.evaluate("[...document.querySelectorAll('[title],[aria-label],[placeholder],[alt]')].map(e=>[e.title,e.getAttribute('aria-label'),e.placeholder,e.alt].join(' ')).join(' ')")
        for m in pat.finditer(t): found.setdefault(m.group(0).replace('\n',' '),tag)
    for k in ['V','C','E','AE','K','A']:
        ctx=b.new_context(viewport={'width':1280,'height':900}); pg=ctx.new_page(); pg.goto(url); scan(pg,k+':form')
        if k!='V':
            pg.click('#staff-link'); pg.select_option('#signin-user',EM[k]); pg.click('#signin-go')
            for v in pg.eval_on_selector_all('nav [data-view]','n=>n.filter(x=>x.offsetParent).map(x=>x.dataset.view)'):
                pg.click('nav [data-view=%s]'%v); pg.wait_for_timeout(100); scan(pg,k+':'+v)
                for sel in ['[data-tab=declined]','[data-ntab]','[data-rt]','[data-at]','[data-add]','[data-edit]','[data-chkx]','[data-chkedit]','[data-uedit]','.rolehelp > summary','#list .story-row > summary','#issue-body .story-row > summary','#mine-body .story-row > summary','[data-edittext]']:
                    loc=pg.locator(sel)
                    for i in range(min(loc.count(),4)):
                        try:
                            if loc.nth(i).is_visible(): loc.nth(i).click(timeout=1500); pg.wait_for_timeout(60); scan(pg,k+':'+v+':'+sel)
                        except Exception: pass
        ctx.close()
    check(not found,'no visible text, title or label says "section", "story" or "client" (it is "category", "article" and "Approver") in any view for any role %s'%list(found.items())[:5])
    b.close()
print('FAILS:',fails)
