# Writing checks at entry (spell check, word count, title limit and hint, name spelling) and editor copy-editing.
# Run: python3 tests/writing_check.py
import os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def words(n): return ' '.join(['harbour']*n)
def sign(pg,email):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="'+(email)+'"]')
def tool(pg,k):
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]'%k); pg.evaluate("document.querySelector('#demo-tools').open=false")
MAREN='maren.holt@example.com'; AOIFE='aoife.bell@example.com'; JONAS='jonas.pike@client.example.com'; ILSE='ilse.verhoeven@example.com'
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w,touch in [('desktop',1280,False),('phone',390,True)]:
        ctx=b.new_context(viewport={'width':w,'height':900},has_touch=touch,is_mobile=touch); pg=ctx.new_page(); pg.goto(url)
        tap=lambda s: pg.locator(s).first.tap() if touch else pg.locator(s).first.click()
        # ---- A. the form
        for sel in ['#f-title','#f-story']:
            check(pg.get_attribute(sel,'lang')=='en-GB' and pg.get_attribute(sel,'spellcheck')=='true',name+': %s has lang en-GB and spellcheck on'%sel)
        check(pg.inner_text('#wc')=='0 words (40 to 600)',name+': word count starts at 0 with the limits %r'%pg.inner_text('#wc'))
        pg.fill('#f-story',words(126)); check(pg.inner_text('#wc')=='126 words (40 to 600)',name+': live word count %r'%pg.inner_text('#wc'))
        check(pg.evaluate("document.querySelector('#wc').getBoundingClientRect().bottom<=document.querySelector('#f-story').getBoundingClientRect().top+1"),name+': the count sits under the label, above the article text')
        pg.fill('#f-title','X'*30); check(pg.inner_text('#tc')=='',name+': no counter under the title %r'%pg.inner_text('#tc'))
        check(pg.locator('#th').is_hidden(),name+': a normal title shows no hint')
        pg.fill('#f-title','OPEN DAY AT THE LIFEBOAT STATION'); check(pg.locator('#th').is_visible() and 'normal capitals' in pg.inner_text('#th') and '"!"' in pg.inner_text('#th'),name+': ALL CAPS gets a gentle hint')
        pg.fill('#f-title','Great day!!'); check(pg.locator('#th').is_visible(),name+': two ! gets the hint')
        pg.fill('#f-title','Great day!'); check(pg.locator('#th').is_hidden(),name+': one ! is fine')
        pg.fill('#f-title','OPEN DAY AT THE LIFEBOAT STATION'); pg.click('#send'); pg.wait_for_timeout(200)
        check('Make the article title shorter' not in pg.inner_text('#summary') and pg.get_attribute('#f-title','aria-invalid')=='false',name+': the hint is not an error on Send')
        pg.fill('#f-title','X'*81); check('1 character too long' in pg.inner_text('#tc'),name+': title over 80 says by how much %r'%pg.inner_text('#tc'))
        pg.click('#send'); pg.wait_for_timeout(200); check('Shorten the title to 80 characters or fewer' in pg.inner_text('#summary') and 'Shorten the title to 80' in pg.inner_text('#e-title'),name+': an 81 character title is an error on Send')
        pg.fill('#f-title','X'*80); pg.fill('#f-story',words(601)); check('1 too many' in pg.inner_text('#wc'),name+': over the maximum says by how much %r'%pg.inner_text('#wc'))
        pg.click('#send'); pg.wait_for_timeout(200); check('Shorten the article to 600 words or fewer (you have 601)' in pg.inner_text('#summary'),name+': 601 words is an error on Send')
        pg.fill('#f-story',words(39)); pg.click('#send'); pg.wait_for_timeout(200); check('Add at least 40 words to the article (you have 39)' in pg.inner_text('#summary') and 'Add 1 more' in pg.inner_text('#wc'),name+': 39 words is an error on Send')
        pg.fill('#f-story',words(600)); pg.fill('#f-title','Fine title'); pg.click('#send'); pg.wait_for_timeout(200); check('words' not in pg.inner_text('#summary') and 'title' not in pg.inner_text('#summary').lower(),name+': 600 words and an 80 character title are accepted')
        # names: caption against story
        pg.fill('#f-story','Work led by Hamesh Orr began on Monday. '+words(45)); tool(pg,'sharp'); pg.wait_for_function("document.querySelectorAll('.photo').length==1&&document.querySelector('.photo .sttl')")
        d=pg.locator('.photo').first
        if d.get_attribute('open') is None: d.locator('summary').click()
        cap=d.locator('input[data-cap]'); check(cap.get_attribute('lang')=='en-GB' and cap.get_attribute('spellcheck')=='true',name+': captions have spell check in UK English')
        cap.fill('Hamish Orr lifting the first stone'); hint=d.locator('.softhint')
        check(hint.is_visible() and hint.inner_text()=="Hint: Check the spelling: 'Hamesh' in the article, 'Hamish' here.",name+': a close name spelling shows a hint under the caption %r'%hint.inner_text())
        check(not pg.evaluate('document.documentElement.scrollWidth>window.innerWidth'),name+': the form with counts and hints does not overflow')
        pg.fill('#f-story','Work led by Hamish Orr began on Monday. '+words(45)); check(hint.is_hidden(),name+': the hint goes when the spellings match')
        cap.fill('Workers lifting the first stone'); check(hint.is_hidden(),name+': no hint without a similar name')
        ctx.close()
        # ---- B. editor copy-edit
        ctx=b.new_context(viewport={'width':w,'height':900},has_touch=touch,is_mobile=touch); pg=ctx.new_page(); pg.goto(url)
        tap=lambda s: pg.locator(s).first.tap() if touch else pg.locator(s).first.click()
        sign(pg,AOIFE); pg.click('nav [data-view=mine]'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)"); pg.locator('#view-mine .story-row > summary').first.click()
        check(pg.locator('[data-edittext]').count()==0,name+': the contributor has no Edit text')
        sign(pg,JONAS); check(pg.locator('[data-edittext]').count()==0,name+': the approver has no Edit text')
        sign(pg,ILSE); check(pg.locator('nav [data-view=team]').count()==0 or pg.locator('nav [data-view=team]').is_hidden(),name+': an admin without the editor role has no Articles area')
        sign(pg,MAREN); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]')
        tap('#issue-body .story-row[data-ref="HP-202612-0001"] > summary')
        row='#issue-body .story-row[open]'
        check(pg.locator(row+' [data-edittext]').count()==1,name+': an editor sees Edit text on an open article in a newsletter')
        orig_title=pg.inner_text(row+' h3'); orig=pg.locator(row+' p.story').first.inner_text()
        tap(row+' [data-edittext]'); check(not pg.evaluate('document.documentElement.scrollWidth>window.innerWidth'),name+': the edit form does not overflow')
        check(pg.get_attribute('#et-s-HP-202612-0001','spellcheck')=='true' and pg.get_attribute('#et-s-HP-202612-0001','lang')=='en-GB' and pg.get_attribute('#et-t-HP-202612-0001','spellcheck')=='true',name+': the edit form has UK spell check')
        check('words (40 to 600)' in pg.inner_text('#etw-HP-202612-0001') and 'of 80 characters' in pg.inner_text('#etc-HP-202612-0001'),name+': the edit form has the word and character counts')
        tap(row+' form.editform button[type=submit]'); check('Change the title or the text' in pg.inner_text(row+' form.editform'),name+': saving with no change says so')
        pg.fill('#et-s-HP-202612-0001','Tiny'); check('1 words' in pg.inner_text('#etw-HP-202612-0001') or '1 word' in pg.inner_text('#etw-HP-202612-0001'),name+': the edit count is live')
        tap(row+' form.editform button[type=submit]'); check('at least 40' in pg.inner_text(row+' form.editform'),name+': too-short edited text is refused')
        fw=orig.split(' ')[0]; new='Updated'+orig[len(fw):]
        pg.fill('#et-s-HP-202612-0001',new); tap(row+' form.editform button[type=submit]'); pg.wait_for_timeout(150)
        check(pg.inner_text('#toast').strip()=='\u2713 Saved: article text edited by Maren Holt, 12 Dec 2026' and pg.get_attribute('#toast','aria-live')=='polite',name+': Save changes confirms who and when in a toast %r'%pg.inner_text('#toast'))
        check('Edited by Maren Holt, 12 Dec' in pg.inner_text(row) and pg.locator(row+' [data-chg=show]').count()==1 and pg.locator(row+' [data-chg=orig]').count()==1,name+': the article says who edited it and when, with Changes and Original tools')
        tap(row+' [data-chg=show]'); check(pg.locator(row+' .chgpanel:not(.hidden) ins').count()>=1,name+': Show changes marks added words'); check(pg.evaluate("getComputedStyle(document.querySelector('.story-row[open] .chgpanel:not(.hidden) ins')).backgroundColor")!='rgba(0, 0, 0, 0)',name+': added words are highlighted')
        tap(row+' [data-chg=orig]'); check(orig[:60] in pg.inner_text(row+' .chgpanel:not(.hidden)') and 'original' in pg.inner_text(row+' .chgpanel:not(.hidden)').lower(),name+': View the original shows the writer text')
        check(not pg.evaluate('document.documentElement.scrollWidth>window.innerWidth'),name+': the changes panel does not overflow the page')
        check(pg.locator(row+' [data-edittext]').count()==1,name+': Edit text is still there for another edit')
        tap(row+' [data-edittext]'); pg.fill('#et-t-HP-202612-0001',orig_title+' now'); pg.fill('#et-t-HP-202612-0001','X'*81); tap(row+' form.editform button[type=submit]'); check('Shorten the title' in pg.inner_text(row+' form.editform'),name+': a title over 80 characters is refused')
        pg.fill('#et-t-HP-202612-0001','Lifeboat open day raises record funds for the station'); tap(row+' form.editform button[type=submit]')
        tap(row+' [data-chg=show]'); check('<del>' in pg.inner_html(row+' .chgpanel:not(.hidden)') or pg.locator(row+' .chgpanel:not(.hidden) del').count()>=1,name+': Show changes strikes through removed words (title change)')
        # the writer sees the edit and the changes
        sign(pg,AOIFE); pg.click('nav [data-view=mine]'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)"); pg.locator('#view-mine .story-row > summary').filter(has_text='Lifeboat open day raises record funds for the station').first.click()
        check('Edited by Maren Holt' in pg.inner_text('#view-mine .story-row[open]') and pg.locator('#view-mine .story-row[open] [data-chg=show]').count()==1,name+': My articles shows the edited version with Show changes')
        pg.click('#view-mine .story-row[open] [data-chg=show]'); check(pg.locator('#view-mine .story-row[open] .chgpanel:not(.hidden) ins').count()>=1,name+': the writer can see what changed')
        # lock once with the client
        sign(pg,MAREN); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
        tap('#issue-body .story-row[data-ref="HP-202612-0001"] > summary')
        txt=pg.inner_text(row); check(pg.locator(row+' [data-edittext]').count()==0 and 'Withdraw from approval' in txt and 'locked' in txt.lower(),name+': waiting for approval, editing is locked and the reason points to Withdraw from approval')
        # the client sees the edited version
        sign(pg,JONAS); pg.click('nav [data-view=client]'); ct=pg.text_content('#client-list')
        check('Lifeboat open day raises record funds for the station' in ct and 'Edited by the editor' in ct,name+': the approver sees the edited version')
        # withdraw from approval unlocks editing
        sign(pg,MAREN); pg.click('nav [data-view=newsletters]'); pg.click('[data-ntab=cur]'); pg.click('[data-tb]'); pg.fill('#tb-reason','Fixing a typo'); pg.click('#f-takeback button[type=submit]'); pg.wait_for_timeout(150)
        tap('#issue-body .story-row[data-ref="HP-202612-0001"] > summary'); check(pg.locator(row+' [data-edittext]').count()==1,name+': after Withdraw from approval, Edit text is back')
        # inbox story, and the Stories view
        pg.click('nav [data-view=team]'); tap('#list .story-row[data-ref="HP-202612-0006"] > summary'); check(pg.locator('#list .story-row[open] [data-edittext]').count()==1,name+': Edit text is on an open article in Articles too')
        # ---- C. the limits are admin settings
        sign(pg,ILSE); pg.click('nav [data-view=admin]'); pg.click('[data-at=checks]')
        pg.click('[data-chkedit="Article length"]'); check('40 to 600 words' in pg.inner_text('#a-body'),name+': the Article length row says 40 to 600 words')
        check(pg.input_value('#s-minw')=='40' and pg.input_value('#s-maxw')=='600',name+': Admin shows the default limits 40 and 600')
        pg.fill('#s-maxw','300'); pg.click('#f-chk button[type=submit]'); check('longest article 600 to 300 words' in pg.inner_text('#toast') and 'Saved:' in pg.inner_text('#toast'),name+': saving the longest article confirms what changed')
        pg.click('[data-chkedit="Article length"]'); pg.fill('#s-minw','500'); pg.click('#f-chk button[type=submit]'); check('Enter a longest length above the shortest.' in pg.inner_text('#a-body') and 'Fix:' not in pg.inner_text('#a-body'),name+': a shortest article above the longest is refused with one plain sentence')
        pg.fill('#s-minw','50'); pg.fill('#s-maxw','300'); pg.click('#f-chk button[type=submit]'); check('shortest article 40 to 50 words' in pg.inner_text('#toast'),name+': saving the shortest article confirms what changed')
        sign(pg,AOIFE); pg.click('nav [data-view=form]'); pg.fill('#f-story',words(301)); check('(50 to 300)' in pg.inner_text('#wc') and '1 too many' in pg.inner_text('#wc'),name+': the form uses the new limits %r'%pg.inner_text('#wc'))
        pg.click('#send'); pg.wait_for_timeout(200); check('Shorten the article to 300 words or fewer (you have 301)' in pg.inner_text('#summary'),name+': Send refuses an article over the new maximum')
        ctx.close()
    b.close()
print('FAILS:',fails)
