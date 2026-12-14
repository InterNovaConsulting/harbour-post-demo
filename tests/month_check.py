# Walks the whole month as each role, at 1280 wide with a mouse and at 390 wide with touch.
# Contributor sends, editor accepts and builds the issue, client asks for a change, editor takes it back and resends,
# client approves, editor publishes. Run: python3 tests/month_check.py   (add --shots DIR to keep screenshots)
import sys, os
from playwright.sync_api import sync_playwright
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
url='file://'+os.path.abspath(os.path.join(root,'docs','index.html'))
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
        tap('#switch-role' if pg.locator('#switch-role').count() else '#staff-link'); pg.select_option('#signin-user',EM[k]); tap('#signin-go'); pg.wait_for_timeout(120)
    def shot(n):
        if shots: pg.screenshot(path=os.path.join(shots,tag+'-'+n+'.png'),full_page=True)
    def txt(sel): return pg.inner_text(sel)
    def overflow(): return pg.evaluate('document.documentElement.scrollWidth>window.innerWidth')
    pg.goto(url); pg.wait_for_timeout(400)
    # --- public visitor
    check(txt('h1')=='Send a story' and pg.locator('nav [data-view=mine]').is_hidden(),tag+': visitor sees "Send a story" and no My stories tab')
    pg.goto(url+'#mine'); pg.wait_for_timeout(200); check('No access' in txt('main'),tag+': My stories by hash is closed to a visitor')
    pg.goto(url+'#team'); pg.wait_for_timeout(200); check('No access' in txt('main'),tag+': Stories by hash is closed to a visitor')
    pg.goto(url+'#form'); pg.wait_for_timeout(200)
    # --- contributor
    sign('C'); check(txt('h1')=='Send a story' and pg.input_value('#f-name')=='Aoife Bell' and pg.input_value('#f-email')=='aoife.bell@example.com','%s: contributor signs in, form is prefilled'%tag)
    check(pg.locator('nav [data-view=team]').is_hidden() and pg.locator('nav [data-view=mine]').is_visible(),tag+': contributor nav is Send a story and My stories only')
    pg.fill('#f-title','Winter walk on the quay'); pg.fill('#f-story',' '.join(['harbour']*45)); tap('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(1100)
    check(txt('#h-thanks')=='Story sent' and pg.locator('#form').is_hidden(),tag+': after sending only "Story sent" shows, the form is hidden')
    bx=[pg.locator('#view-thanks .nextrow .btn:visible').nth(i).bounding_box() for i in range(2)]
    check(pg.locator('#view-thanks .nextrow .btn:visible').count()==2 and abs(bx[0]['y']-bx[1]['y'])<2 and bx[0]['x']<bx[1]['x'],tag+': Send another story and View my stories sit side by side')
    check(not overflow(),tag+': no sideways scroll on confirmation'); shot('01-sent')
    tap('#viewmine'); pg.wait_for_timeout(200)
    check(pg.locator('#view-mine .story-row[open]').count()==0,tag+': all rows start collapsed')
    heads=pg.locator('#mine-body h2').all_inner_texts(); check(heads==['In progress (3)','Finished (2)'],tag+': sections are In progress and Finished %s'%heads)
    first=pg.locator('#view-mine .story-row .t').all_inner_texts(); check(first[0]=='Winter walk on the quay' and first[1].startswith('Knit'),tag+': newest first %s'%first)
    ff=pg.evaluate("[...document.querySelectorAll('#view-mine .story-row .t')].map(e=>getComputedStyle(e).fontFamily.split(',')[0]+getComputedStyle(e).fontWeight)")
    check(set(ff)=={'"Open Sans"700'},tag+': story titles are Open Sans 700 %s'%set(ff))
    check('Dec 2026' in txt('#view-mine .story-row'),tag+': dates are UK style'); shot('02-mine')
    tap('#view-mine .story-row summary',1); check(pg.locator('#view-mine .story-row[open]').count()==1,tag+': tap expands one row'); shot('03-mine-open')
    # edit and resend the sent-back story
    tap('[data-mine-edit]'); check(txt('#h-writer')=='Change your story' and 'Please add the day' in txt('#writer-body'),tag+': Edit and send again opens the writer page with the editor note')
    pg.fill('#w-story',' '.join(['knit']*60)); tap('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    check('Changes sent' in txt('#writer-body') and pg.locator('#writer-body [data-view=mine]').count()==1 and pg.locator('#writer-body [data-view=form]').count()==1,tag+': resend confirms and offers next actions'); shot('04-changes-sent')
    tap('#writer-body [data-view=mine]'); check('Received' in txt('#mine-body'),tag+': the resent story is now Received')
    # withdraw the story just sent
    tap('#view-mine .story-row summary',0); tap('[data-mine-withdraw]'); check('Withdraw this story?' in txt('#mine-body'),tag+': withdraw asks first'); shot('05-withdraw-confirm')
    tap('[data-mine-yes]'); check('Withdrawn: ' in txt('#mine-body') and pg.locator('#mine-body h2').nth(1).inner_text()=='Finished (3)',tag+': withdrawn story moves to Finished and the page says so')
    check(pg.locator('#view-mine .story-row[data-ref="HP-202612-0001"] [data-mine-withdraw]').count()==0,tag+': an accepted story cannot be withdrawn by the writer')
    # send the one that will go in the issue
    tap('nav [data-view=form]'); pg.fill('#f-title','Winter walk on the quay'); pg.fill('#f-story',' '.join(['harbour']*45)); tap('#send'); pg.wait_for_selector('#thanks-ref',state='visible'); pg.wait_for_timeout(1100)
    newref=txt('#thanks-ref')
    # --- editor
    sign('E'); tap('nav [data-view=team]'); check(pg.locator('nav [data-view=form]').is_hidden(),tag+': editor has no Send a story')
    check(pg.locator('#list .story-row[data-ref="%s"]'%newref).count()==1 and pg.locator('#list .story-row[data-ref="HP-202612-0014"]').count()==1,tag+': Inbox holds the new story and the resent one')
    tap('#list .story-row[data-ref="%s"] summary'%newref); check('Being reviewed' in txt('#list .story-row[data-ref="%s"]'%newref),tag+': opening it marks it Being reviewed with no extra click')
    pg.select_option('#ds-%s'%newref,'Events'); pg.fill('#dp-%s'%newref,'1.5'); shot('06-accept-panel')
    tap('[data-accept="%s"]'%newref); check('Accepted for Jan 2027' in txt('#listcount'),tag+': accept confirms in the Inbox')
    # decline needs a reason, then reopen
    tap('#list .story-row[data-ref="HP-202612-0006"] summary'); tap('.story-row[open] [data-mode=decline]'); tap('.story-row[open] [data-noteform] button[type=submit]'); check('Please give a reason' in txt('#list'),tag+': decline without a reason says why not')
    pg.fill('#nt-HP-202612-0006','Too close to the Lifeboat story'); tap('.story-row[open] [data-noteform] button[type=submit]'); tap('[data-tab=declined]')
    check('Declined (2)' in txt('#tabs'),tag+': declined joins the Declined tab')
    tap('#declined-list .story-row[data-ref="HP-202612-0006"] summary'); check(pg.locator('.story-row[open] [data-reopen]').count()==1,tag+': Declined story has Reopen'); shot('07-declined-reopen')
    tap('.story-row[open] [data-reopen]'); check('Reopened' in txt('#listcount') and pg.locator('#list .story-row[data-ref="HP-202612-0006"]').count()==1 and 'Declined (1)' in txt('#tabs'),tag+': Reopen puts it back in the Inbox as New')
    # the contributor sees withdrawn stories grouped for the editor
    tap('[data-tab=declined]'); check('Withdrawn by the writer' in txt('#declined-list'),tag+': editor sees the withdrawn story under its own heading'); shot('08-withdrawn-editor')
    # issue board
    tap('nav [data-view=newsletters]'); tap('[data-iss=jan-2027]'); check('6 of 6 pages' in txt('#issue-body') and 'Ready to send' in txt('#issue-body'),tag+': January is full and Ready to send')
    # copy edit: the editor fixes a story before it goes to the client, the writer's original is kept
    tap('#issue-body .story-row[data-ref="HP-202612-0001"] summary'); tap('.story-row[open] [data-edittext]'); cur=pg.input_value('#et-s-HP-202612-0001')
    pg.fill('#et-s-HP-202612-0001',cur.replace('thanked everyone','thanked all of the neighbours',1) if 'thanked everyone' in cur else 'Edited: '+cur); tap('.story-row[open] form.editform button[type=submit]')
    check('Saved: story text edited by Maren Holt, 12 Dec 2026' in txt('#issue-body') and 'Edited by the editor' in txt('#issue-body'),tag+': Edit text saves and confirms who and when'); tap('.story-row[open] [data-chg=show]'); check(pg.locator('.story-row[open] .chgpanel:not(.hidden) ins').count()>=1,tag+': Show changes marks the new words'); shot('09-edit-changes')
    # take a story out of the issue: reason required
    tap('#issue-body .story-row[data-ref="HP-202612-0013"] summary'); tap('.story-row[open] [data-mode=pull-changes]'); tap('.story-row[open] [data-noteform] button[type=submit]'); check('Please give a reason' in txt('#issue-body'),tag+': taking a story out needs a reason'); shot('09-pull')
    pg.fill('#nt-HP-202612-0013','Please add the date of the second collection'); tap('.story-row[open] [data-noteform] button[type=submit]'); check('out of January 2027 newsletter' in txt('#issue-body') and '5.25 of 6 pages' in txt('#issue-body'),tag+': it leaves the newsletter and the page says what changed')
    tap('nav [data-view=team]'); check('Changes asked' in txt('#list .story-row[data-ref="HP-202612-0013"]'),tag+': the writer has it as Changes asked')
    tap('nav [data-view=newsletters]'); tap('[data-sendiss]'); check('Sent to the client team on 12 Dec 2026' in txt('#issue-body'),tag+': newsletter sent, locked, dated UK style'); shot('10-sent')
    tap('#issue-body .story-row[data-ref="HP-202612-0001"] summary'); check(pg.locator('.story-row[open] [data-edittext]').count()==0 and 'Take back from client' in txt('.story-row[open]'),tag+': once with the client, editing is locked and points to Take back from client')
    # --- client asks for a change on the issue
    sign('K'); tap('nav [data-view=client]')
    check('Edited by the editor' in pg.inner_text('#client-list'),tag+': the client sees the edited story and is told it was edited')
    check(pg.locator('[data-iss-ok]').is_disabled() and 'still need your answer' in txt('#client-issue'),tag+': Approve newsletter before answering is off and says why, beside it')
    tap('[data-iss-ask]'); tap('#f-issue-ask button[type=submit]'); check('Please say what should change' in txt('#client-issue'),tag+': a newsletter change needs a reason')
    pg.fill('#ia-text','Move the lifeboat story to the front'); tap('#f-issue-ask button[type=submit]'); pg.wait_for_timeout(150)
    check('is still being put together' in txt('#client-intro') and 'Move the lifeboat' in txt('#client-intro'),tag+': change goes back to the editor with the note'); shot('11-client-change')
    # --- editor: sees the note, sends again, client takes back
    sign('E'); tap('nav [data-view=team]'); check('asked for a change' in txt('#needs'),tag+': editor is told in What needs you'); tap('nav [data-view=newsletters]')
    check('Move the lifeboat story' in txt('#issue-body'),tag+': the newsletter card shows the client note')
    tap('[data-sendiss]'); tap('[data-tb]'); tap('#f-takeback button[type=submit]'); check('Please give a reason' in txt('#issue-body'),tag+': take back needs a reason')
    pg.fill('#tb-reason','Changing the order of stories'); tap('#f-takeback button[type=submit]'); check('Taken back from the client' in txt('#issue-body') and 'Open' not in ''  ,tag+': taken back and says so'); shot('12-taken-back')
    # reorder via grip menu, then resend
    tap('#issue-body .grip[data-grip="HP-202612-0001"]'); 
    if pg.locator('[data-gdown]').count(): tap('[data-gdown]')
    tap('[data-sendiss]'); sign('K'); tap('nav [data-view=client]')
    n=pg.locator('#client-list [data-ok]').count()
    for _ in range(n): tap('#client-list [data-ok]')
    check('All stories approved' in txt('#client-intro'),tag+': client approves every story'); tap('[data-iss-ok]'); check('Approved by' in txt('#client-issue') and 'locked' in txt('#client-issue'),tag+': client approves the newsletter and it locks'); shot('13-approved')
    sign('E'); tap('nav [data-view=team]'); tap('nav [data-view=newsletters]'); tap('[data-publish]'); tap('[data-pubgo]'); pg.wait_for_timeout(150)
    check('Published on 12 Dec 2026' in txt('#issue-body') and 'February 2027 newsletter is now taking stories' in txt('#issue-body'),tag+': published, and the next newsletter opens by itself'); shot('14-published')
    tap('[data-iss=feb-2027]'); check('Taking stories' in txt('#issue-body'),tag+': February now takes stories')
    # --- contributor sees it finish
    sign('C'); tap('nav [data-view=mine]'); check('Published' in txt('#mine-body') and 'In progress (1)' in txt('#mine-body') and 'Finished (5)' in txt('#mine-body'),tag+': the writer sees the story as Published, under Finished'); shot('15-mine-end')
    tap('#mine-body .story-row[data-ref="HP-202612-0001"] summary'); check('Edited by the editor' in txt('#mine-body .story-row[open]') and pg.locator('#mine-body .story-row[open] [data-chg=show]').count()==1,tag+': the writer sees the edited story and Show changes in My stories'); tap('#mine-body .story-row[open] [data-chg=show]'); check(pg.locator('#mine-body .story-row[open] .chgpanel:not(.hidden) ins').count()>=1,tag+': the writer can read what changed'); shot('14-my-stories-edited')
    # --- access by role
    sign('A'); check(pg.locator('nav [data-view]:visible').evaluate_all('e=>e.map(x=>x.dataset.view)')==['admin','users'],tag+': admin sees Admin and Users only')
    pg.goto(url+'#mine'); pg.wait_for_timeout(200); check('No access' in txt('main'),tag+': My stories is closed to an admin')
    check(not overflow(),tag+': no sideways scroll at the end')
    ctx.close()
with sync_playwright() as p:
    b=p.chromium.launch()
    run(b,'desktop',1280,900,False); run(b,'phone',390,844,True)
check(not errs,'no page errors %s'%errs)
print('FAILS:',fails); sys.exit(1 if fails else 0)
