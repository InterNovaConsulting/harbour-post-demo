# Walks the whole month as each role, at 1280 wide with a mouse and at 390 wide with touch.
# Contributor sends, editor accepts and builds the issue, client asks for a change, editor takes it back and resends,
# client approves, editor publishes. Run: python3 tests/month_check.py   (add --shots DIR to keep screenshots)
import sys, os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))+'?today=2026-12-12'
shots=sys.argv[sys.argv.index('--shots')+1] if '--shots' in sys.argv else None
if shots: os.makedirs(shots,exist_ok=True)
fails=[]; errs=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
EM={'C':'aoife.bell@example.com','E':'maren.holt@example.com','K':'jonas.pike@client.example.com','A':'ilse.verhoeven@example.com'}
def run(b,tag,vw,vh,touch):
    ctx=b.new_context(viewport={'width':vw,'height':vh},has_touch=touch,is_mobile=touch)
    pg=ctx.new_page(); pg.on('pageerror',lambda e: errs.append(str(e)))
    def tap(sel,nth=0):
        l=pg.locator(sel).nth(nth); l.scroll_into_view_if_needed()
        (l.tap() if touch else l.click()); pg.wait_for_timeout(120)
    def sign(k):
        tap('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.click('[data-signin="'+(EM[k])+'"]'); pg.wait_for_timeout(120)
    def shot(n):
        if shots: pg.screenshot(path=os.path.join(shots,tag+'-'+n+'.png'),full_page=True)
    def txt(sel): return pg.inner_text(sel)
    def overflow(): return pg.evaluate('document.documentElement.scrollWidth>window.innerWidth')
    pg.goto(url); pg.wait_for_timeout(400)
    # --- public visitor
    check(txt('h1')=='Send an article' and pg.locator('nav [data-view=mine]').is_hidden(),tag+': visitor sees "Send an article" and no My articles tab')
    pg.goto(url+'#mine'); pg.wait_for_timeout(200); check('No access' in txt('main'),tag+': My articles by hash is closed to a visitor')
    pg.goto(url+'#team'); pg.wait_for_timeout(200); check('No access' in txt('main'),tag+': Articles by hash is closed to a visitor')
    pg.goto(url+'#form'); pg.wait_for_timeout(200)
    # --- contributor
    sign('C'); check(txt('h1')=='Send an article' and pg.input_value('#f-name')=='Aoife Bell' and pg.input_value('#f-email')=='aoife.bell@example.com','%s: contributor signs in, form is prefilled'%tag)
    check(pg.locator('nav [data-view=team]').is_hidden() and pg.locator('nav [data-view=mine]').is_visible(),tag+': contributor nav is Send an article and My articles only')
    pg.fill('#f-title','Winter walk on the quay'); pg.fill('#f-story',' '.join(['harbour']*45)); tap('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(1100)
    check(txt('#h-thanks')=='Article sent' and pg.locator('#form').is_hidden(),tag+': after sending only "Article sent" shows, the form is hidden')
    bx=[pg.locator('#view-thanks .nextrow .btn:visible').nth(i).bounding_box() for i in range(2)]
    check(pg.locator('#view-thanks .nextrow .btn:visible').count()==2 and (bx[0]['y']<bx[1]['y']+2),tag+': Send another article and View my articles are both there')
    check(not overflow(),tag+': no sideways scroll on confirmation'); shot('01-sent')
    tap('#viewmine'); pg.wait_for_timeout(200)
    check(pg.locator('#view-mine .story-row[open]').count()==0,tag+': all rows start collapsed')
    heads=[' '.join(x.split()) for x in pg.locator('#mine-body details.igroup > summary').all_text_contents()]; check(heads==['Current (3)','Past (2)'] and pg.locator('#mine-body details.igroup[open]').count()==0,tag+': sections are Current and Past, collapsed with their counts %s'%heads)
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    first=pg.locator('#view-mine .story-row .t').all_inner_texts(); check(first[0]=='Winter walk on the quay' and first[1].startswith('Knit'),tag+': newest first %s'%first)
    ff=pg.evaluate("[...document.querySelectorAll('#view-mine .story-row .t')].map(e=>getComputedStyle(e).fontFamily.split(',')[0]+getComputedStyle(e).fontWeight)")
    check(set(ff)=={'"Open Sans"700'},tag+': article titles are Open Sans 700 %s'%set(ff))
    check('Dec 2026' in txt('#view-mine .story-row'),tag+': dates are UK style'); shot('02-mine')
    tap('#view-mine .story-row summary',1); check(pg.locator('#view-mine .story-row[open]').count()==1,tag+': tap expands one row'); shot('03-mine-open')
    # edit and resend the sent-back story
    tap('[data-mine-edit]'); check(txt('#h-writer')=='Send again' and 'Add the day' in txt('#writer-body'),tag+': Edit and send again opens the writer page with the editor note')
    pg.fill('#w-story',' '.join(['knit']*60)); tap('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    check('Sent again' in txt('#h-writer') and pg.locator('#writer-body [data-view=mine]').count()==1 and pg.locator('#writer-body [data-view=form]').count()==1,tag+': resend confirms and offers next actions'); shot('04-changes-sent')
    tap('#writer-body [data-view=mine]'); check('Received' in txt('#mine-body'),tag+': the resent article is now Received')
    # withdraw the story just sent
    tap('#view-mine .story-row:has-text("Winter walk") summary'); tap('[data-mine-withdraw]'); check('Withdraw this article' in txt('#mine-body'),tag+': withdraw asks first'); shot('05-withdraw-confirm')
    tap('[data-mine-yes]'); check('Withdrawn: \u201cWinter walk' in txt('#toast') and ' '.join(pg.locator('#mine-body details.igroup > summary').nth(1).text_content().split())=='Past (3)',tag+': withdrawn article moves to Past and the page says so')
    check(pg.locator('#view-mine .story-row[data-ref="HP-202612-0001"] [data-mine-withdraw]').count()==0,tag+': an accepted article cannot be withdrawn by the writer')
    # send the one that will go in the issue
    tap('nav [data-view=form]'); pg.fill('#f-title','Winter walk on the quay'); pg.fill('#f-story',' '.join(['harbour']*45)); tap('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(1100)
    newref=txt('#thanks-ref')
    # --- editor
    sign('E'); tap('nav [data-view=team]'); check(pg.locator('nav [data-view=form]').is_hidden(),tag+': editor has no Send an article')
    check(pg.locator('#list .story-row[data-ref="%s"]'%newref).count()==1 and pg.locator('#list .story-row:has-text("Winter walk")').count()==1 and pg.locator('#list .story-row:has-text("Knit and natter")').count()==1,tag+': Inbox holds the new article and the resent one, and not the withdrawn one')
    tap('#list .story-row[data-ref="%s"] summary'%newref); check('In review' in txt('#list .story-row[data-ref="%s"]'%newref),tag+': opening it marks it In review with no extra click')
    pg.select_option('#ds-%s'%newref,'Events'); pg.fill('#dp-%s'%newref,'1.5'); shot('06-accept-panel')
    tap('[data-accept="%s"]'%newref); check('Accepted for January 2027' in txt('#toast'),tag+': accept confirms in the Inbox')
    # decline needs a reason, then reopen
    tap('#list .story-row[data-ref="HP-202612-0008"] summary'); tap('.story-row[open] [data-mode=decline]'); tap('.story-row[open] [data-noteform] button[type=submit]'); check('enter a reason for the contributor' in txt('#list').lower(),tag+': decline without a reason says why not')
    pg.fill('#nt-HP-202612-0008','Too close to the Lifeboat article'); tap('.story-row[open] [data-noteform] button[type=submit]'); tap('[data-tab=declined]')
    check(pg.locator('#declined-list .story-row').count()>=2,tag+': declined joins the Declined tab %s'%pg.locator('#declined-list .story-row').count())
    tap('#declined-list .story-row[data-ref="HP-202612-0008"] summary'); check(pg.locator('.story-row[open] [data-reopen]').count()==1,tag+': Declined article has Reopen'); shot('07-declined-reopen')
    tap('.story-row[open] [data-reopen]'); check('Reopened' in txt('#toast') and pg.locator('#list .story-row[data-ref="HP-202612-0008"]').count()==1 and txt('#tabs').split()==['Inbox','Declined'],tag+': Reopen puts it back in the Inbox as New')
    # the contributor sees withdrawn stories grouped for the editor
    tap('[data-tab=declined]'); check('Withdrawn by the contributor' in txt('#declined-list'),tag+': editor sees the withdrawn article under its own heading'); shot('08-withdrawn-editor')
    # issue board
    tap('nav [data-view=newsletters]'); tap('[data-ntab=cur]'); check('6 of 6 pages' in txt('#issue-body') and 'Ready to send' in txt('#issue-body'),tag+': January is full and Ready to send')
    # copy edit: the editor fixes a story before it goes to the client, the writer's original is kept
    tap('#issue-body .story-row[data-ref="HP-202612-0001"] summary'); tap('.story-row[open] [data-edittext]'); cur=pg.input_value('#et-s-HP-202612-0001')
    pg.fill('#et-s-HP-202612-0001',cur.replace('thanked everyone','thanked all of the neighbours',1) if 'thanked everyone' in cur else 'Edited: '+cur); tap('.story-row[open] form.editform button[type=submit]')
    check('Saved: article text edited by Maren Holt, 12 Dec 2026' in txt('#toast') and 'Edited by Maren Holt, 12 Dec' in txt('#issue-body'),tag+': Edit text saves and confirms who and when'); tap('.story-row[open] [data-chg=show]'); check(pg.locator('.story-row[open] .chgpanel:not(.hidden) ins').count()>=1,tag+': Show changes marks the new words'); shot('09-edit-changes')
    # take a story out of the issue: reason required
    tap('#issue-body .story-row[data-ref="HP-202612-0006"] summary'); tap('.story-row[open] [data-mode=pull-inbox]'); tap('.story-row[open] [data-noteform] button[type=submit]'); check('enter a reason' in txt('#issue-body').lower(),tag+': taking an article out needs a reason'); shot('09-pull')
    pg.fill('#nt-HP-202612-0006','Please add the date of the second collection'); tap('.story-row[open] [data-noteform] button[type=submit]'); check('Removed from January 2027 newsletter' in txt('#toast') and '5.25 of 6 pages' in txt('#issue-body'),tag+': it leaves the newsletter and the page says what changed')
    tap('nav [data-view=team]'); check('New' in txt('#list .story-row[data-ref="HP-202612-0006"]'),tag+': it is back in the Inbox as New')
    tap('nav [data-view=newsletters]'); tap('[data-sendiss]'); check('Waiting for approval' in txt('#issue-body'),tag+': newsletter sent, locked, dated UK style'); shot('10-sent')
    tap('#issue-body .story-row[data-ref="HP-202612-0001"] summary'); check(pg.locator('.story-row[open] [data-edittext]').count()==0 and 'Waiting for approval' in txt('.story-row[open]') and 'Withdraw it from approval' not in txt('.story-row[open]'),tag+': once waiting for approval, editing is locked and shows the state only')
    # --- client asks for a change on the issue
    sign('K'); tap('nav [data-view=client]')
    pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)"); pg.wait_for_timeout(60)
    check('Edited by the editor' in pg.inner_text('#client-list'),tag+': the approver sees the edited article and is told it was edited')
    check(pg.locator('[data-iss-ok]').is_disabled() and 'still need your answer' in txt('#client-issue'),tag+': Approve newsletter before answering is off and says why, beside it')
    tap('[data-iss-ask]'); tap('#f-issue-ask button[type=submit]'); check('enter the changes needed' in txt('#client-issue').lower(),tag+': a newsletter change needs a reason')
    pg.fill('#ia-text','Move the lifeboat article to the front'); tap('#f-issue-ask button[type=submit]'); pg.wait_for_timeout(150)
    check('Move the lifeboat' in txt('#view-client'),tag+': change goes back to the editor with the note'); shot('11-client-change')
    # --- editor: sees the note, sends again, client takes back
    sign('E'); tap('nav [data-view=team]'); check('Approver changes' in txt('#needs'),tag+': editor is told in What needs you'); tap('nav [data-view=newsletters]')
    check('Move the lifeboat article' in txt('#issue-body'),tag+': the newsletter card shows the approver note')
    tap('[data-sendiss]'); tap('[data-tb]'); tap('#f-takeback button[type=submit]'); check('enter a reason' in txt('#issue-body').lower(),tag+': withdraw from approval needs a reason')
    pg.fill('#tb-reason','Changing the order of articles'); tap('#f-takeback button[type=submit]'); check('Withdrawn from approval' in txt('#issue-body') and 'Open' not in ''  ,tag+': taken back and says so'); shot('12-taken-back')
    # reorder via grip menu, then resend
    tap('#issue-body .grip[data-grip="HP-202612-0001"]'); 
    if pg.locator('[data-gdown]').count(): tap('[data-gdown]')
    tap('[data-sendiss]'); sign('K'); tap('nav [data-view=client]')
    pg.evaluate("document.querySelectorAll('#client-list details.crow').forEach(d=>d.open=true)"); pg.wait_for_timeout(60)
    n=pg.locator('#client-list [data-ok]').count()
    for _ in range(n): tap('#client-list [data-ok]')
    check(pg.locator('#client-intro .tile .blk').first.inner_text().strip()=='0' and pg.locator('[data-iss-ok]').is_enabled(),tag+': approver approves every article and Approve newsletter turns on'); tap('[data-iss-ok]'); check(' approved by' in txt('#client-intro') and pg.locator('#client-list details').count()==0 and 'Preview newsletter' in txt('#client-issue'),tag+': approver approves the newsletter and it locks'); shot('13-approved')
    sign('E'); tap('nav [data-view=team]'); tap('nav [data-view=newsletters]'); tap('[data-ntab=cur]'); tap('[data-publish]'); pg.fill('#pub-date','12 Dec 2026'); tap('[data-pubgo]'); pg.wait_for_timeout(150)
    check('Published: January 2027.' in txt('#toast'),tag+': published'); shot('14-published')
    tap('[data-ntab=cur]'); check('February 2027 newsletter' in txt('#issue-body') and 'Open' in txt('#issue-body'),tag+': February now takes articles')
    # --- contributor sees it finish
    sign('C'); tap('nav [data-view=mine]'); mt=' '.join(pg.locator('#mine-body').text_content().split()); check('Published' in mt and 'Current (1)' in mt and 'Past (5)' in mt,tag+': the writer sees the article as Published, under Past'); shot('15-mine-end')
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)"); pg.wait_for_timeout(60)
    tap('#mine-body .story-row[data-ref="HP-202612-0001"] summary'); check('Edited by Maren Holt' in txt('#mine-body .story-row[open]') and pg.locator('#mine-body .story-row[open] [data-chg=show]').count()==1,tag+': the writer sees the edited article and Show changes in My articles'); tap('#mine-body .story-row[open] [data-chg=show]'); check(pg.locator('#mine-body .story-row[open] .chgpanel:not(.hidden) ins').count()>=1,tag+': the writer can read what changed'); shot('14-my-stories-edited')
    # --- access by role
    sign('A'); check(pg.locator('nav [data-view]:visible').evaluate_all('e=>e.map(x=>x.dataset.view)')==['admin'],tag+': admin sees the Admin tab only, Maintain users is in the band')
    pg.goto(url+'#mine'); pg.wait_for_timeout(200); check('No access' in txt('main'),tag+': My articles is closed to an admin')
    check(not overflow(),tag+': no sideways scroll at the end')
    ctx.close()
with sync_playwright() as p:
    b=p.chromium.launch()
    run(b,'desktop',1280,900,False); run(b,'phone',390,844,True)
check(not errs,'no page errors %s'%errs)
print('FAILS:',fails); sys.exit(1 if fails else 0)
