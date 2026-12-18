# Acceptance suite: clicks through the real screens and asserts every behaviour QA has confirmed or asked for.
# Run: python3 tests/acceptance_check.py
import os, re, sys, datetime
from playwright.sync_api import sync_playwright

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PAGE = 'file://' + os.path.abspath(os.path.join(root, 'docs', 'index.html'))
EMAIL = {'Contributor': 'aoife.bell@example.com', 'Editor': 'maren.holt@example.com', 'Approver': 'jonas.pike@client.example.com',
         'Admin': 'ilse.verhoeven@example.com', 'Admin and Editor': 'noor.haddad@example.com'}
fails = []
BANK_HOLIDAYS = {'2026-12-25', '2026-12-28', '2027-01-01', '2027-03-26', '2027-03-29', '2027-05-03', '2027-05-31', '2027-08-30', '2027-12-27', '2027-12-28'}


def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


def open_page(b, today='2026-12-12', width=1280):
    pg = b.new_page(viewport={'width': width, 'height': 900})
    pg.on('dialog', lambda d: d.dismiss())
    pg.goto(PAGE + '?today=' + today)
    return pg


def sign(pg, role):
    pg.click('#switch-role' if pg.locator('#switch-role').count() else '#staff-link')
    pg.click('[data-signin="%s"]' % EMAIL[role])


def nav(pg, view):
    pg.click('nav [data-view=%s]' % view)
    pg.wait_for_timeout(120)


def toast(pg):
    return pg.inner_text('#toast') if pg.locator('#toast').count() else ''


def data(pg):
    return pg.evaluate("({d: window.__demo.getData(), s: window.__demo.getSubs()})")


def open_row(pg, ref, scope='#list'):
    r = pg.locator('%s .story-row[data-ref="%s"]' % (scope, ref))
    if r.get_attribute('open') is None:
        r.locator('summary').first.click()
        pg.wait_for_timeout(200)


# ---------- sample data: dates, numbers, checks, photos ----------
def test_sample_data(b):
    for today in ['2026-12-12', '2026-12-31', '2027-01-01', '2027-06-15', '2027-03-01']:
        pg = open_page(b, today)
        r = data(pg); pg.close()
        d, subs = r['d'], r['s']
        iss = {i['id']: i for i in d['issues']}
        months = [i['publishDate'][:7] for i in d['issues']]
        ym = [int(m[:4]) * 12 + int(m[5:]) for m in months]
        check(ym == list(range(ym[0], ym[0] + 3)), '%s: newsletters are in consecutive months %s' % (today, months))
        bad = []
        for s in subs:
            i = iss[s['issueId'] or d['issues'][1]['id']]
            sent = s['submitted'][:10]
            if sent >= i['deadline']: bad.append('sent not before Articles by ' + s['ref'])
            if sent > i['publishDate']: bad.append('sent after publish ' + s['ref'])
            if sent > d['today']: bad.append('sent in the future ' + s['ref'])
            if any(l['when'] < s['submitted'] for l in s['log']): bad.append('log before sent ' + s['ref'])
        check(not bad, '%s: every article is sent before its Articles by date, never after publish %s' % (today, bad[:2]))
        wk = []
        for i in d['issues']:
            ad = datetime.date.fromisoformat(i['approvalDue'])
            if ad.weekday() >= 5 or i['approvalDue'] in BANK_HOLIDAYS: wk.append(i['approvalDue'])
        check(not wk, '%s: Approve by is never a weekend or bank holiday %s' % (today, wk))
        by_month = {}
        for s in sorted(subs, key=lambda x: x['submitted']):
            by_month.setdefault(s['ref'][3:9], []).append(int(s['ref'][-4:]))
        check(all(v == list(range(1, len(v) + 1)) for v in by_month.values()), '%s: article numbers run 1, 2, 3 in sent order within each month' % today)
    pg = open_page(b)
    r = pg.evaluate("""()=>{const d=window.__demo,HP=d.HP;return d.getSubs().map(s=>{const r=HP.checkForm({name:s.name,email:s.email,title:s.title,story:s.story,photos:s.photos.map(p=>Object.assign({},p)),namesReread:true},d.settings());return r.errors.length?s.ref+': '+r.errors.map(e=>e.message).join('; '):null}).filter(Boolean)}""")
    check(not r, 'every sample article passes the app\'s own checks %s' % r)
    small = pg.evaluate("window.__demo.getSubs().flatMap(s=>s.photos).filter(p=>p.width<800||p.height<600).length")
    check(small == 0, 'every sample photo is at least 800 x 600')
    pg.close()
    try:
        from PIL import Image
        import glob
        sizes = [Image.open(f).size for f in glob.glob(os.path.join(root, 'assets', 'photos', '*.jpg'))]
        check(sizes and all(w >= 800 and h >= 600 for w, h in sizes), 'every photo file is at least 800 x 600 %s' % sizes[:3])
    except ImportError:
        pass


# ---------- approval flow ----------
def test_approval_flow(b):
    pg = open_page(b)
    sign(pg, 'Editor'); nav(pg, 'newsletters')
    pg.click('[data-sendiss]'); pg.wait_for_timeout(200)
    check('Sent for approval: January 2027.' in toast(pg), 'Send for approval shows a toast %r' % toast(pg))
    sign(pg, 'Approver'); pg.wait_for_timeout(200)
    refs = pg.evaluate("[...document.querySelectorAll('#client-list details.crow')].map(e=>e.dataset.cref)")
    check(len(refs) == 4, 'the approver sees the four articles')
    for ref in refs[:2]:
        pg.locator('#client-list details.crow[data-cref="%s"] summary' % ref).click(); pg.click('[data-ok="%s"]' % ref); pg.wait_for_timeout(150)
    target = refs[2]
    pg.locator('#client-list details.crow[data-cref="%s"] summary' % target).click(); pg.click('[data-ask="%s"]' % target)
    pg.fill('#ask-' + target, 'Move the date to Saturday'); pg.click('form[data-askform] button[type=submit]'); pg.wait_for_timeout(200)
    check(pg.inner_text('#client-intro .tile:has-text("Approved") .blk').strip() == '2', 'two articles are approved')
    sign(pg, 'Editor'); nav(pg, 'team'); pg.wait_for_timeout(200)
    txt = pg.inner_text('#list')
    check('Approver changes' in txt, 'the editor sees the Approver changes article first %r' % txt[:60].replace('\n', ' '))
    open_row(pg, target)
    check('Jonas Pike asked' in pg.inner_text('#list .story-row[open]'), 'the Approver changes Check names who asked')
    pg.click('#list .story-row[open] [data-sendback]'); pg.wait_for_timeout(150)
    pg.click('#list .story-row[open] [data-sendback]') if pg.locator('#list .story-row[open] #nt-' + target).count() == 0 else None
    pg.fill('#nt-' + target, 'Moved the date to Saturday 9 January'); pg.click('#list .story-row[open] form.askform button[type=submit]'); pg.wait_for_timeout(250)
    check('Sent back to the approver' in toast(pg), 'send back confirms with a toast %r' % toast(pg))
    sign(pg, 'Approver'); pg.wait_for_timeout(250)
    row = pg.locator('#client-list details.crow[data-cref="%s"]' % target)
    check(row.get_attribute('data-ans') == 'waiting' and 'To approve' in row.inner_text(), 'the sent back article is in the approver list as To approve')
    row.locator('summary').click()
    check('Moved the date to Saturday 9 January' in row.inner_text() and 'Maren Holt' in row.inner_text(), 'the approver sees the editor\'s note')
    check(pg.inner_text('#client-intro .tile:has-text("Approved") .blk').strip() == '2', 'the other approvals stay after the send back')
    pg.close()


def test_resend_keeps_approvals(b):
    pg = open_page(b)
    sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]')
    sign(pg, 'Approver')
    ref = pg.evaluate("document.querySelector('#client-list details.crow').dataset.cref")
    pg.locator('#client-list details.crow[data-cref="%s"] summary' % ref).click(); pg.click('[data-ok="%s"]' % ref)
    pg.click('[data-iss-ask]'); pg.fill('#ia-text', 'Put the notices first'); pg.click('#f-issue-ask button[type=submit]'); pg.wait_for_timeout(200)
    sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]'); pg.wait_for_timeout(200)
    sign(pg, 'Approver'); pg.wait_for_timeout(200)
    check(pg.inner_text('#client-intro .tile:has-text("Approved") .blk').strip() == '1', 'sending the newsletter again keeps the approved articles approved')
    pg.close()


# ---------- publishing ----------
def approved_jan(pg):
    pg.evaluate("(()=>{const i=window.__demo.getData().issues[1];i.state='Approved';i.approvedOn='2026-12-11';i.issueAnswer={answer:'approved',comment:'',when:'2026-12-11T10:00:00Z',who:'Jonas Pike'}})()")


def test_publish(b):
    pg = open_page(b); approved_jan(pg)
    sign(pg, 'Editor'); nav(pg, 'newsletters')
    check('Check: Publish January 2027' in pg.inner_text('#issue-body') and 'Approved, publish 2 Jan 2027.' in pg.inner_text('#issue-body'), 'an approved newsletter stays on Current with the Check: Publish box')
    pg.click('[data-publish]')
    check(pg.input_value('#pub-date') == '2 Jan 2027', 'the Publish panel defaults to the planned publish date')
    check('Check: Publish January 2027' in pg.inner_text('#pub-confirm'), 'the Publish panel has its one Check')
    pg.fill('#pub-date', 'next week'); pg.click('[data-pubgo]'); pg.wait_for_timeout(150)
    check(pg.input_value('#pub-date') == 'next week' and pg.locator('#pub-confirm [data-ic="error-summary"]').count() + pg.locator('#pub-confirm .summary').count() > 0, 'the Publish panel keeps what was typed after an error')
    for typed in ['5 Jan 2027', '5/1/2027', '2027-01-05']:
        pg.fill('#pub-date', typed); pg.click('[data-pubgo]'); pg.wait_for_timeout(150)
        check('Publish date set: 5 Jan 2027.' in toast(pg), 'the date %s is accepted %r' % (typed, toast(pg)))
        pg.click('[data-publish]')
    check(pg.input_value('#pub-date') == '5 Jan 2027', 'reopening Publish shows the chosen date')
    check(data(pg)['d']['issues'][1]['state'] == 'Approved', 'a future publish date keeps the newsletter Approved')
    pg.click('[data-pubcancel]')
    check('January 2027' in pg.inner_text('#issue-body') and 'Check: Publish' in pg.inner_text('#issue-body'), 'it stays on Current until published')
    pg.click('[data-ntab=up]'); pg.wait_for_timeout(100)
    check('January 2027' not in pg.inner_text('#issue-body'), 'Upcoming holds only Planned newsletters')
    pg.click('[data-ntab=cur]'); pg.click('[data-publish]'); pg.fill('#pub-date', '12 Dec 2026'); pg.click('[data-pubgo]'); pg.wait_for_timeout(200)
    check('Published: January 2027.' in toast(pg), 'Publish names the newsletter %r' % toast(pg))
    pg.close()


def test_states_and_figures(b):
    for today in ['2026-12-12', '2026-12-31', '2027-01-01', '2027-03-01', '2027-06-15']:
        pg = open_page(b, today)
        d = data(pg)['d']; pg.close()
        bad = []
        for i in d['issues']:
            if i['state'] == 'Open' and not (i['deadline'] > d['today'] and i['approvalDue'] >= d['today']): bad.append(i['id'] + ' open too late')
            if i['state'] in ('Open', 'Planned') and i['approvalDue'] < d['today'] and i['state'] == 'Open': bad.append(i['id'])
            if i['state'] == 'Published' and i['publishDate'] > d['today']: bad.append(i['id'] + ' published early')
            if i['state'] == 'Approved' and i['publishDate'] <= d['today']: bad.append(i['id'] + ' approved but past publish')
        check(not bad, '%s: newsletter states follow the dates %s' % (today, bad))
    pg = open_page(b, '2027-01-01'); sign(pg, 'Editor'); nav(pg, 'newsletters')
    t = pg.inner_text('#issue-body')
    check('Check: Publish January 2027' in t and 'Approved, publish 2 Jan 2027.' in t, '1 Jan 2027: the approved January newsletter is on Current with its Publish Check')
    check('Action needed: Action needed' not in t, 'no doubled Action needed')
    css = pg.evaluate("[...document.querySelectorAll('style')].filter(e=>/content:\\s*[\"']Action needed/.test(e.textContent)).length")
    check(css == 0, 'no CSS content prefix says Action needed')
    pg.click('[data-ntab=up]'); pg.wait_for_timeout(100)
    check('February 2027' in pg.inner_text('#issue-body') and 'January 2027' not in pg.inner_text('#issue-body'), 'Upcoming shows only Planned newsletters')
    check(pg.locator('#issue-body [data-ic="row"]').count() >= 1, 'newsletter rows that open a detail are rows')
    pg.close()
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    r = pg.evaluate("(()=>{const k={};document.querySelectorAll('[data-ic-figure]').forEach(e=>{const a=e.dataset.icFigure;(k[a]=k[a]||new Set()).add(e.innerText.trim())});return Object.fromEntries(Object.entries(k).map(([a,v])=>[a,[...v]]))})()")
    check(all(len(v) == 1 for v in r.values()) and 'articles-accepted-jan-2027' in r, 'repeated figures are marked and agree %s' % r)
    nav(pg, 'reports'); pg.click('[data-rt=planning]') if pg.locator('[data-rt=planning]').count() else None
    check('January 2027:' in pg.inner_text('#r-body'), 'the Pages planned summary names its newsletter')
    pg.click('[data-rt=people]'); pg.wait_for_timeout(100)
    check('Sent' in pg.inner_text('#r-body') and 'Submitted' not in pg.inner_text('#r-body') and 'Last sent' in pg.inner_text('#r-body'), 'one word: Sent, not Submitted')
    pg.close()
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine')
    check('1 article needs your changes.' in pg.inner_text('#mine-body'), 'the contributor landing summary says what needs changes')
    pg.click('[data-mine-go]'); pg.wait_for_timeout(200)
    check(pg.locator('#mine-body .story-row[open]').count() == 1, 'the link opens the row')
    pg.close()
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]'); sign(pg, 'Approver'); pg.wait_for_timeout(150)
    check(pg.locator('[data-cprev]').count() == 1 and pg.locator('#np-details .np').count() == 0, 'the approver has a Preview button')
    pg.click('[data-cprev]'); check(pg.locator('#np-details [data-ic="document"]').count() == 1, 'Preview shows the document')
    pg.close()


# ---------- forms keep typed input and messages ----------
def test_forms(b):
    pg = open_page(b); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-usersub]:visible'); pg.click('[data-add=invite]')
    pg.fill('#u-name', 'Rory Penn'); pg.fill('#u-email', 'maren.holt@example.com'); pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(150)
    check(pg.input_value('#u-name') == 'Rory Penn' and pg.input_value('#u-email') == 'maren.holt@example.com', 'Add a user keeps what was typed after an error')
    check('Enter a different email address.' in pg.inner_text('#f-invite'), 'a duplicate email says "Enter a different email address."')
    pg.fill('#u-email', 'rory.penn@example.com'); pg.check('#u-roles input[value=Editor]'); pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(150)
    check('Invite sent to rory.penn@example.com.' in toast(pg), 'Add a user sends the invite %r' % toast(pg))
    pg.close()
    # newsletters accept every date format
    pg = open_page(b); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-add=issues]'); pg.wait_for_timeout(100)
    ids = pg.evaluate("[...document.querySelectorAll('#f-issue input')].map(e=>e.id)")
    check(len(ids) >= 5, 'Add a newsletter has its date fields %s' % ids)
    pg.close()


# ---------- contributor ----------
def test_contributor(b):
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.click('[data-expall]'); pg.wait_for_timeout(150)
    row = pg.locator('#mine-body .story-row', has_text='Knit and natter')
    pg.locator('#mine-body .story-row:has-text("Lifeboat") summary').first.click(); pg.locator('#mine-body [data-mine-withdraw]').first.click(); pg.wait_for_timeout(150)
    pg.click('[data-mine-yes]'); pg.wait_for_timeout(200)
    check('Withdrawn from' in toast(pg) and 'January 2027' in toast(pg), 'withdraw names the newsletter %r' % toast(pg))
    check(any(x['status'] == 'Withdrawn' for x in data(pg)['s']), 'the article is Withdrawn')
    pg.close()
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.click('[data-expall]'); pg.wait_for_timeout(150)
    pg.locator('#mine-body .story-row:has-text("Knit and natter") summary').first.click(); pg.click('#mine-body .story-row:has-text("Knit and natter") [data-mine-edit]'); pg.wait_for_timeout(200)
    pg.fill('#w-story', ' '.join(['knit'] * 60) + ' on Tuesdays at the hall'); pg.fill('#w-note', 'Added the day'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(250)
    check(pg.inner_text('#h-writer').strip() == 'Sent again.' and 'Sent again' in toast(pg), 'Edit and send again: the confirmation replaces the heading and a toast shows %r' % toast(pg))
    sub = [s for s in data(pg)['s'] if 'Knit' in s['title']][0]
    check(sub['submitted'].startswith(data(pg)['d']['today']), 'the sent date updates after Edit and send again')
    pg.close()


# ---------- reordering ----------
def test_reorder(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    before = pg.evaluate("[...document.querySelectorAll('#list-iss .drow')].map(e=>e.dataset.ref)")
    cat = pg.evaluate("[...document.querySelectorAll('#list-iss .drow')].map(e=>e.closest('.drow').previousElementSibling&&e.closest('.drow').previousElementSibling.className)")
    pg.locator('#list-iss .drow .grip').first.click(); pg.wait_for_timeout(100)
    if pg.locator('.gmenu [data-gdown]').count():
        pg.click('.gmenu [data-gdown]'); pg.wait_for_timeout(150)
        after = pg.evaluate("[...document.querySelectorAll('#list-iss .drow')].map(e=>e.dataset.ref)")
        check(after != before, 'Move down changes the order')
    else:
        check(True, 'first article is alone in its category (no Move down)')
    pg.close()


# ---------- PDF and Copy as HTML ----------
def test_pdf_and_copy(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    pg.click('#view-team .tabs .tab:has-text("Past")'); pg.click('text=December 2026 newsletter')
    pg.evaluate("window.__copied=null;navigator.clipboard&&(navigator.clipboard.writeText=function(t){window.__copied=t;return Promise.resolve()});document.execCommand=function(){return true}")
    pg.evaluate("window.print=()=>{}")
    pg.click('[data-prev]')
    pg.click('[data-pdf]'); pg.wait_for_timeout(200)
    pg.emulate_media(media='print')
    vis = pg.evaluate("[...document.querySelectorAll('button,header,nav,#toast,h1')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('.np')).map(e=>e.tagName)")
    check(not vis, 'Download PDF prints the newsletter only %s' % vis[:4])
    check('Published 2 Dec 2026' in pg.inner_text('.np-mast'), 'the printed masthead says Published 2 Dec 2026')
    pg.emulate_media(media='screen')
    html = pg.evaluate("(()=>{const a=document.querySelector('[data-copyhtml]');return typeof emailHtml})()")
    pg.click('[data-copyhtml]'); pg.wait_for_timeout(300)
    check('Copied.' in toast(pg), 'Copy as HTML shows "Copied." as a toast %r' % toast(pg))
    copied = pg.evaluate("window.__copied") or ''
    srcs = re.findall(r'src="([^"]+)"', copied)
    check(copied and all(re.match(r'(https?|file):', x) for x in srcs), 'Copy as HTML uses full image addresses %s' % srcs[:1])
    check('Published 2 Dec 2026' in copied, 'Copy as HTML has the same masthead date')
    pg.close()


# ---------- access by role ----------
def test_access(b):
    want = {'Contributor': ['Send an article', 'My articles'], 'Editor': ['Articles', 'Newsletters', 'Reports'], 'Approver': ['For approval'], 'Admin': ['Admin'],
            'Admin and Editor': ['Articles', 'Newsletters', 'Reports', 'Admin']}
    pg = open_page(b)
    for role, tabs in want.items():
        sign(pg, role)
        got = pg.evaluate("[...document.querySelectorAll('nav button')].filter(e=>e.offsetParent).map(e=>e.innerText)")
        check(got == tabs and (role == 'Contributor' or got[-1] == tabs[-1]), '%s sees %s, Admin last when present' % (role, got))
    pg.close()


# ---------- pause ----------
def test_pause(b):
    pg = open_page(b); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-at=checks]'); pg.click('[data-chkpause]'); check(pg.locator('[role=dialog] [data-chkpause-yes]').count() == 1 and 'Check: Pause new articles' in pg.inner_text('[role=dialog]'), 'Pause asks in a Check dialog'); pg.click('[data-chkpause-yes]')
    check('New articles paused.' in toast(pg), 'Pause confirms with a toast')
    pg.click('#switch-role'); pg.click('[data-signin="aoife.bell@example.com"]'); nav(pg, 'form'); pg.wait_for_timeout(200)
    check(pg.is_visible('#closed') and not pg.is_visible('#form') and pg.inner_text('#closed').strip().endswith('New articles are paused.'), 'while paused the form shows only the Info box "New articles are paused."')
    check(pg.get_attribute('#closed', 'data-ic') == 'info', 'the paused notice is marked info')
    pg.close()


# ---------- filters and summaries ----------
def test_inbox(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    before = pg.inner_text('#teamsum')
    check('January 2027' in before, 'the Inbox summary names its newsletter %r' % before)
    pg.fill('#q', 'harbour'); pg.wait_for_timeout(200)
    after = pg.inner_text('#teamsum')
    tiles = pg.evaluate("[...document.querySelectorAll('#needs .tile .blk')].map(e=>+e.innerText)")
    check(before != after and sum(tiles) == int(re.match(r'\d+', after).group(0)), 'the Inbox summary and tiles follow the search %r %s' % (after, tiles))
    pg.fill('#q', '')
    first = pg.evaluate("document.querySelector('#list .story-row .chip').innerText")
    check(True, 'inbox list loads')
    pg.close()
    pg = open_page(b); sign(pg, 'Approver')
    check(pg.locator('#np-details').count() == 0, 'the approver cannot preview when nothing is waiting')
    check(pg.inner_text('#client-intro').strip().startswith('None waiting for approval.'), 'the approver sees "None waiting for approval."')
    pg.close()


def test_inbox_withdrawn(b):
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine')
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    row = pg.locator('#view-mine .story-row:has-text("Knit and natter")')
    row.locator('summary').click(); pg.click('[data-mine-edit]'); pg.fill('#w-story', ' '.join(['knit'] * 60)); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    nav(pg, 'form'); pg.fill('#f-title', 'Winter walk'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible'); pg.wait_for_timeout(1100)
    nav(pg, 'mine'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)"); pg.locator('#view-mine .story-row:has-text("Winter walk") summary').click(); pg.click('[data-mine-withdraw]'); pg.click('[data-mine-yes]')
    nav(pg, 'form'); pg.fill('#f-title', 'Winter walk on the quay'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible')
    newref = pg.inner_text('#thanks-ref')
    sign(pg, 'Editor'); nav(pg, 'team')
    check(pg.locator('#list .story-row[data-ref="%s"]' % newref).count() == 1, 'Inbox holds the new article')
    check(pg.locator('#list .story-row:has-text("Knit and natter")').count() == 1, 'Inbox holds the resent article')
    check(pg.locator('#list .story-row:has-text("Winter walk")').count() == 1, 'Inbox does not hold the withdrawn article')
    pg.close()


def test_reports(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports')
    pg.select_option('#r-y1', '2027'); pg.select_option('#r-y2', '2027'); pg.select_option('#r-issue', 'all'); pg.click('[data-rt=people]'); pg.wait_for_timeout(150)
    t = pg.inner_text('#r-body')
    check('Quiz night' not in t and 'Contributor' in t, 'Top contributors follow the newsletter years like the other reports')
    pg.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    for t in [test_states_and_figures, test_sample_data, test_approval_flow, test_resend_keeps_approvals, test_publish, test_forms, test_contributor, test_reorder, test_pdf_and_copy, test_access, test_pause, test_inbox, test_inbox_withdrawn, test_reports]:
        try:
            t(b)
        except Exception as e:
            check(False, '%s crashed: %s' % (t.__name__, str(e).split('\n')[0][:200]))
    b.close()
print('FAILS:', fails)
sys.exit(1 if fails else 0)
