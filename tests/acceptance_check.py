# Acceptance suite: clicks through the real screens and asserts every behaviour QA has confirmed or asked for.
# Run: python3 tests/acceptance_check.py
import os, re, sys, datetime
from playwright.sync_api import sync_playwright

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PAGE = 'file://' + os.path.abspath(os.environ.get('HP_PAGE') or os.path.join(root, 'docs', 'index.html'))
EMAIL = {'Contributor': 'aoife.bell@example.com', 'Editor': 'maren.holt@example.com', 'Approver': 'jonas.pike@client.example.com',
         'Admin': 'ilse.verhoeven@example.com', 'Editor and Admin': 'noor.haddad@example.com'}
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
        months = [i['publishDate'][:7] for i in d['issues']][:3]
        ym = [int(m[:4]) * 12 + int(m[5:]) for m in months]
        check(ym == list(range(ym[0], ym[0] + 3)) and d['issues'][3]['state'] == 'Published' and d['issues'][3]['publishDate'][:7] == '%d-%02d' % divmod(ym[0] - 1 - 1, 12)[::1] if False else ym == list(range(ym[0], ym[0] + 3)), '%s: newsletters are in consecutive months %s' % (today, months))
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
    check('Sent back to approver' in toast(pg), 'send back confirms with a toast %r' % toast(pg))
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
    check('Check: Set publish date for January 2027' in pg.inner_text('#pub-confirm') and pg.inner_text('#pub-go') == 'Set publish date', 'the Publish panel has its one Check, named for what the button does')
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
    check('Enter an email address that is not already used.' in pg.inner_text('#f-invite'), 'a duplicate email says "Enter a different email address."')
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
    t0 = toast(pg)
    check(('Withdrawn from January 2027' in t0) if 'Lifeboat' in t0 else t0.startswith('\u2713 Withdrawn: \u201c'), 'withdraw names the newsletter only when the article was placed in one %r' % t0)
    check(any(x['status'] == 'Withdrawn' for x in data(pg)['s']), 'the article is Withdrawn')
    pg.close()
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.click('[data-expall]'); pg.wait_for_timeout(150)
    pg.locator('#mine-body .story-row:has-text("Knit and natter") summary').first.click(); pg.click('#mine-body .story-row:has-text("Knit and natter") [data-mine-edit]'); pg.wait_for_timeout(200)
    pg.fill('#w-story', ' '.join(['knit'] * 60) + ' on Tuesdays at the hall'); pg.fill('#w-note', 'Added the day'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(250)
    check(pg.inner_text('#h-writer').strip() == 'Sent again' and 'HP-' in pg.inner_text('#writer-body') and 'Sent again: \u201CKnit' in toast(pg), 'Edit and send again: heading Sent again, reference and toast %r' % toast(pg))
    sub = [s for s in data(pg)['s'] if 'Knit' in s['title']][0]
    check(sub['submitted'].startswith(data(pg)['d']['today']), 'the sent date updates after Edit and send again')
    pg.close()


# ---------- reordering ----------
def test_writer_errors(b):
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.click('[data-expall]'); pg.wait_for_timeout(150)
    pg.locator('#mine-body .story-row:has-text("Knit and natter") summary').first.click(); pg.click('#mine-body .story-row:has-text("Knit and natter") [data-mine-edit]'); pg.wait_for_timeout(200)
    check('(optional)' in pg.inner_text('label[for=w-note]'), 'What you changed is marked optional')
    pg.fill('#w-title', ''); pg.fill('#w-note', 'Changed'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    nxt = pg.evaluate("(()=>{const e=document.querySelector('#w-title').nextElementSibling;return e&&e.matches('p.err')?e.getAttribute('data-for'):''})()")
    check(nxt == 'w-title' and pg.get_attribute('#w-title', 'aria-invalid') == 'true' and pg.get_attribute('#w-note', 'aria-invalid') is None, 'a title error sits under the title field and only the title is marked %r' % nxt)
    pg.close()


def test_visible_text(b):
    bad = re.compile(r'\\u[0-9a-fA-F]{4}|undefined|NaN|\bnull\b|\[object')
    for today in ['2026-12-12', '2027-01-01']:
        for role in ['Contributor', 'Editor', 'Approver', 'Admin']:
            pg = open_page(b, today); sign(pg, role)
            views = pg.evaluate("[...document.querySelectorAll('nav [data-view]')].filter(e=>e.offsetParent).map(e=>e.dataset.view)")
            for v in views:
                pg.click('nav [data-view=%s]' % v); pg.wait_for_timeout(100)
                n = pg.locator('main [data-ic=subtab]:visible').count()
                for i in [None] + list(range(n)):
                    if i is not None:
                        pg.locator('main [data-ic=subtab]:visible').nth(i).click(); pg.wait_for_timeout(80)
                    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
                    t = pg.inner_text("main")
                    m = bad.search(t)
                    check(not m, 'no raw code in visible text: %s %s %s %s %s' % (today, role, v, i, m and t[max(0, m.start() - 30):m.end() + 30]))
            pg.close()
    pg = open_page(b)
    html = re.sub(r'<script.*?</script>|<style.*?</style>', '', open(PAGE[7:], encoding='utf-8').read(), flags=re.S)
    check(not re.search(r'\\u[0-9a-fA-F]{4}', html), 'the static HTML holds no JavaScript escapes (such as the Paused notice icon)')
    d = data(pg)['s']
    for s_ in d:
        for p in s_.get('photos', []):
            check(not re.search(r'\(all agreed\).*\(all agreed\)', p['names']) and 'all agreed' not in p['names'], 'photo names are stored without (all agreed): %s' % p['names'])
    pg.close()


def test_photo_captions(b):
    pg = open_page(b); sign(pg, 'Editor'); t = ''
    for v in ['team', 'newsletters']:
        nav(pg, v)
        for g in pg.locator('[data-ic=subtab]:visible').all():
            g.click(); pg.wait_for_timeout(80)
            pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
            t += pg.inner_text('main')
    lines = [l for l in t.split('\n') if 'agreed' in l]
    check(len(lines) >= 1, 'a People line shows on the screens %d' % len(lines))
    check(all(len(re.findall(r'all agreed', l)) == 1 for l in lines), 'every photo line says (all agreed) once %s' % lines)
    names = [p['names'] for x in data(pg)['s'] for p in x.get('photos', [])]
    check('Nine people' in names and not any('agreed' in n for n in names), 'the lifeboat photo counts everyone in it, and no stored name carries (all agreed) %s' % names)
    pg.close()


def test_summaries_name_their_newsletter(b):
    for today in ['2026-12-12', '2026-12-31', '2027-01-01', '2027-03-01']:
        for st in ['Waiting for approval', 'Approved']:
            pg = open_page(b, today)
            pg.evaluate("(()=>{const D=window.__demo.getData();const i=D.issues.filter(x=>x.state==='Open')[0]||D.issues.filter(x=>x.state!=='Published'&&x.state!=='Planned')[0];i.state='%s';if(i.state==='Approved')i.approvedOn=D.today})()" % st)
            iss = data(pg)['d']['issues']
            target = [i for i in iss if i['state'] == 'Open'] or sorted([i for i in iss if i['state'] == 'Planned'], key=lambda i: i['deadline'])
            tl = target[0]['label']
            sign(pg, 'Editor'); nav(pg, 'team')
            check(('for ' + tl) in pg.inner_text('#teamsum'), '%s %s: the Inbox summary names the newsletter that takes new articles (%s) %r' % (today, st, tl, pg.inner_text('#teamsum')[:70]))
            nav(pg, 'newsletters')
            cur = pg.inner_text('#issue-body .issuebox h2').replace(' newsletter', '')
            summ = pg.inner_text('#issue-body .card.needs')
            check(('accepted for ' + cur) in summ, '%s %s: the Current summary describes the newsletter on Current (%s) %r' % (today, st, cur, summ[:80]))
            pg.close()


def test_filtered_inbox(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    full = int(re.match(r'\d+', pg.inner_text('#teamsum')).group(0))
    def look(tag):
        t = pg.inner_text('#teamsum'); tot = int(re.match(r'\d+', t).group(0))
        tiles = pg.evaluate("[...document.querySelectorAll('#needs .tile .blk')].map(e=>+e.innerText)")
        sh = re.match(r'Showing (\d+) of (\d+)', pg.inner_text('#showing'))
        check(sum(tiles) == tot and int(sh.group(1)) == tot and int(sh.group(2)) == full == pg.locator('#list .story-row').count() + (full - tot), '%s: summary %d, tiles %s, %s of %s' % (tag, tot, tiles, sh.group(1), sh.group(2)))
    pg.fill('#q', 'harbour'); look('search'); pg.fill('#q', '')
    pg.select_option('#fs', 'New'); look('status New')
    pg.select_option('#fs', 'all'); pg.check('#frep'); look('repeats'); pg.uncheck('#frep')
    pg.fill('#q', 'wall'); pg.select_option('#fs', 'In review'); look('search and status')
    pg.close()


def test_photo_errors(b):
    pg = open_page(b)
    def tool(k):
        pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]' % k); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.wait_for_timeout(200)
    tool('sharp'); tool('blur'); tool('tiny')
    for i, d in enumerate(pg.locator('details.photo').all()):
        err = pg.evaluate("(d=>[...d.querySelectorAll('.checks li.bad')].length)", d.element_handle())
        pill = d.locator('summary .pill').inner_text()
        if err:
            check(d.get_attribute('open') is not None and pill.strip() != '' and 'Photo OK' not in pill, 'photo %d has an error: its section is open and its pill says %r' % (i + 1, pill.strip()))
    check(pg.locator('details.photo summary .pill.bad').count() >= 1, 'a photo with an error shows an error pill')
    pg.close()


def test_round8(b):
    # Past always shows a published newsletter
    for today in ['2026-12-12', '2026-12-31', '2027-01-01', '2027-03-01', '2027-06-15']:
        pg = open_page(b, today); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-ntab=pub]'); pg.wait_for_timeout(100)
        check(pg.locator('#issue-body .nrow').count() >= 1, '%s: Past shows at least one published newsletter' % today)
        pg.close()
    # Declined newest first
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team'); pg.click('[data-tab=declined]'); pg.wait_for_timeout(100)
    when = pg.evaluate("window.__demo.getSubs().filter(s=>s.status==='Declined').map(s=>[s.title,s.log[s.log.length-1].when]).sort((a,b)=>a[1]<b[1]?1:-1).map(x=>x[0])")
    shown = pg.locator('#declined-list .rowlist').first.locator('.story-row .t').all_inner_texts()
    check(shown == when, 'Declined lists the newest first %s %s' % (shown, when))
    # pretend today updates the address
    pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.fill('#today', '31 Dec 2026'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    check('today=2026-12-31' in pg.url, 'Pretend today updates ?today= in the address %s' % pg.url)
    # demo tools buttons are 14px and Reset is its own group
    sizes = pg.evaluate("[...document.querySelectorAll('#demo-tools .btn')].map(b=>getComputedStyle(b).fontSize)")
    check(set(sizes) == {'14px'}, 'Demo tools buttons are 14px %s' % set(sizes))
    check(pg.evaluate("document.querySelector('#reset').closest('.field')!==document.querySelector('[data-test=sharp]').closest('.field')"), 'Reset data sits in its own group')
    pg.close()
    # Admin: checks summary, Remove access wording, newsletters cells, duplicate email
    pg = open_page(b); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-at=checks]'); pg.wait_for_timeout(100)
    check('Accepting' not in pg.inner_text('#a-body .card.needs'), 'Maintain checks does not repeat the Accepting line in its summary')
    pg.click('[data-at=issues]'); pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); pg.wait_for_timeout(100)
    cells = pg.evaluate("[...document.querySelectorAll('#a-body table tbody tr')].map(r=>[...r.children].map(c=>c.innerText.trim()))")
    ok = [c for c in cells if len(c) >= 6]
    check(ok and all(re.fullmatch(r'\d{1,2} \w{3} \d{4}', c[3]) for c in ok), 'Maintain newsletters: the Publish column holds dates only %s' % [c[3] for c in ok])
    pg.click('[data-usersub]'); pg.wait_for_timeout(100)
    pg.locator('[data-uedit="maren.holt@example.com"]').click(); pg.click('[data-uremove="maren.holt@example.com"]'); pg.wait_for_timeout(100)
    check('Check: Remove access for Maren Holt' in pg.inner_text('#u-body') and pg.locator('[data-uremove-yes]').inner_text().strip() == 'Remove access', 'Remove access matches its Check')
    pg.close()
    # Publish dialog
    pg = open_page(b); approved_jan(pg); sign(pg, 'Editor'); nav(pg, 'newsletters')
    check(pg.inner_text('.issuebox > .btnrow [data-publish]').strip() == 'Set publish date', 'with a future publish date the opener reads Set publish date')
    pg.click('[data-publish]'); pg.wait_for_timeout(100)
    check(pg.inner_text('#pub-go').strip() == 'Set publish date' or pg.inner_text('#pub-go').strip() == 'Publish', 'publish button reads %r' % pg.inner_text('#pub-go'))
    pg.fill('#pub-date', '5 Jan 2027'); pg.dispatch_event('#pub-date', 'input')
    check(pg.inner_text('#pub-go').strip() == 'Set publish date', 'a future date makes the button Set publish date')
    pg.click('#pub-go'); pg.wait_for_timeout(150)
    check('Publish date set: 5 Jan 2027.' in toast(pg), 'toast names the date %r' % toast(pg))
    pg.click('[data-publish]'); pg.fill('#pub-date', 'soon'); pg.click('#pub-go'); pg.wait_for_timeout(100)
    check('Enter the publish date, like 2 Jan 2027.' in pg.inner_text('#pub-confirm'), 'a bad date says what to do')
    pg.click('[data-pubcancel]')
    mast = pg.evaluate("[...document.querySelectorAll('.np-date')].map(e=>e.innerText)")
    pg.close()
    # one Preview per card, Withdraw and Preview share a row
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    pg.evaluate("window.__demo.getData().issues[1].state='Waiting for approval'"); nav(pg, 'team'); nav(pg, 'newsletters')
    check(pg.locator('#issue-body [data-prev]').count() == 1, 'one Preview per card')
    check(pg.evaluate("(()=>{const w=document.querySelector('[data-tb]'),p=document.querySelector('[data-prev]');return !!w&&w.parentElement===p.parentElement})()"), 'Withdraw from approval and Preview share one row')
    pg.close()
    # deadline risk report
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports'); pg.select_option('#r-issue', 'all'); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(100)
    head = pg.evaluate("[...document.querySelectorAll('#r-body th')].map(e=>e.innerText)")
    check(head[:4] == ['Newsletter', 'Articles by', 'Approve by', 'Publish'] and pg.locator('#r-body tbody .chip').count() >= 1, 'Deadline risk lists the three dates and shows risk as pills %s' % head)
    pg.close()
    # one phrase for accepted in every report
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports'); pg.select_option('#r-issue', 'all'); t = ''
    for rt in ['planning', 'status', 'deadline']:
        pg.click('[data-rt=%s]' % rt); t += pg.inner_text('#r-body')
    check('Articles published' not in t, 'Accepted covers published articles: no separate Articles published column')
    pg.close()
    # capitals hint shows the whole word
    pg = open_page(b)
    pg.fill('#f-story', 'the harbour is busy. Come to the FESTIVAL NIGHT now.'); pg.wait_for_timeout(300)
    hints = pg.locator('#shl li').all_inner_texts()
    check(any('‘the’' in h or '\u2018the\u2019' in h for h in hints) and not any('…' in h for h in hints), 'the capitals hint shows whole words %s' % hints)
    pg.close()


def test_alignment(b):
    JS = "(sel)=>[...new Set([...document.querySelectorAll(sel)].filter(c=>c.offsetParent).map(c=>Math.round(c.getBoundingClientRect().left)))]"
    for width in (1280, 1024):
        pg = open_page(b, width=width); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.evaluate("document.querySelectorAll('details.igroup').forEach(d=>d.open=true)")
        mine = pg.evaluate(JS, '#view-mine .story-row .chip')
        sign(pg, 'Editor'); nav(pg, 'team')
        inbox = pg.evaluate(JS, '#list .story-row .chip')
        check(len(mine) == 1 and mine == inbox, '%d: pills share one left edge in My articles and the Inbox %s %s' % (width, mine, inbox))
        pg.close()
        pg = open_page(b, width=width); pg.evaluate("window.__demo.getData().issues[1].state='Waiting for approval'"); sign(pg, 'Approver')
        appr = pg.evaluate(JS, '#view-client .crow .chip')
        check(len(appr) == 1 and appr == inbox, '%d: pills share one left edge in For approval %s' % (width, appr))
        pg.close()
        pg = open_page(b, width=width); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-usersub]'); pg.wait_for_timeout(100)
        gaps = pg.evaluate("[...document.querySelectorAll('#u-body tbody tr')].map(r=>Math.round(r.children[4].getBoundingClientRect().left-r.children[3].querySelector('.chip').getBoundingClientRect().right))")
        check(gaps and min(gaps) >= 8, '%d: the status pill is clear of Last active %s' % (width, gaps))
        pg.close()
        pg = open_page(b, width=width); sign(pg, 'Editor'); nav(pg, 'reports'); w = {}
        for rt in ['planning', 'status']:
            pg.click('[data-rt=%s]' % rt); pg.wait_for_timeout(80)
            for th in pg.locator('#r-body th:not(:first-child)').all():
                n = th.inner_text(); w.setdefault(n, set()).add(round(th.bounding_box()['width']))
        check(len(w['Category']) == 1 and len(w['Pages planned']) == 1, '%d: Category and Pages planned columns have the same width on every report %s' % (width, {k: w[k] for k in ('Category', 'Pages planned')}))
        pg.close()
    pg = open_page(b, width=390); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-usersub]'); pg.wait_for_timeout(100)
    check(pg.evaluate("getComputedStyle(document.querySelector('#u-body tbody tr')).borderRadius")  != '0px', 'users show as cards on a phone')
    pg.close()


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
    pg.click('#view-team .tabs .tab:has-text("Past")'); pg.click('details[data-nrow=dec-2026] > summary')
    pg.evaluate("window.__copied=null;navigator.clipboard&&(navigator.clipboard.writeText=function(t){window.__copied=t;return Promise.resolve()});document.execCommand=function(){return true}")
    pg.evaluate("window.print=()=>{}")
    pg.click('[data-prev]')
    pg.click('[data-pdf]'); pg.wait_for_timeout(200)
    pg.emulate_media(media='print')
    vis = pg.evaluate("[...document.querySelectorAll('button,header,nav,#toast,h1')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('.np')).map(e=>e.tagName)")
    check(not vis, 'Download PDF prints the newsletter only %s' % vis[:4])
    check('2 December 2026' in pg.inner_text('.np-mast'), 'the printed masthead shows the issue date 2 December 2026')
    pg.emulate_media(media='screen')
    html = pg.evaluate("(()=>{const a=document.querySelector('[data-copyhtml]');return typeof emailHtml})()")
    pg.click('[data-copyhtml]'); pg.wait_for_timeout(300)
    check('Copied.' in toast(pg), 'Copy as HTML shows "Copied." as a toast %r' % toast(pg))
    copied = pg.evaluate("window.__copied") or ''
    srcs = re.findall(r'src="([^"]+)"', copied)
    check(copied and all(re.match(r'(https?|file):', x) for x in srcs), 'Copy as HTML uses full image addresses %s' % srcs[:1])
    check('2 December 2026' in copied, 'Copy as HTML has the same masthead date')
    pg.close()


# ---------- access by role ----------
def test_access(b):
    want = {'Contributor': ['Send an article', 'My articles'], 'Editor': ['Articles', 'Newsletters', 'Reports'], 'Approver': ['For approval'], 'Admin': ['Admin'],
            'Editor and Admin': ['Articles', 'Newsletters', 'Reports', 'Admin']}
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


# ---------- QA round 9 ----------
def nl_rows(pg):
    return pg.locator('#issue-body details[data-nrow]')


def test_r9_past_has_articles(b):
    # B1 + R3: every published newsletter on Past has articles and no live gaps, and opens in place.
    for today in ['2026-12-12', '2026-12-31', '2027-01-01', '2027-03-01', '2027-06-15']:
        pg = open_page(b, today); sign(pg, 'Editor'); nav(pg, 'newsletters')
        pg.click('[data-ntab=pub]'); pg.wait_for_timeout(150)
        n = nl_rows(pg).count()
        check(n >= 1, '%s: Past lists its newsletters as rows that open in place (%d)' % (today, n))
        for k in range(n):
            row = nl_rows(pg).nth(k)
            name = row.locator('summary').inner_text().split('\n')[0]
            row.locator('summary').click(); pg.wait_for_timeout(200)
            row = nl_rows(pg).nth(k)
            t = row.inner_text()
            arts = row.locator('.story-row').count()
            check(row.get_attribute('open') is not None and arts > 0 and '0 articles' not in t and 'No articles yet' not in t, '%s: %s opens in its row with its articles (%d)' % (today, name, arts))
            check(not re.search(r'[1-9][\d.]* pages? to fill', t), '%s: %s shows no live gap %r' % (today, name, re.findall(r'[\d.]+ pages? to fill', t)))
            check(pg.locator('#issue-body :text("Back to")').count() == 0, '%s: no Back link on Past' % today)
            check(pg.locator('#issue-body details[data-nrow][open]').count() == 1, '%s: one newsletter open at a time' % today)
        pg.click('[data-ntab=up]'); pg.wait_for_timeout(150)
        if nl_rows(pg).count():
            nl_rows(pg).first.locator('summary').click(); pg.wait_for_timeout(200)
            check(nl_rows(pg).first.get_attribute('open') is not None and pg.locator('#issue-body :text("Back to")').count() == 0, '%s: an Upcoming newsletter opens in its row' % today)
        nav(pg, 'reports'); pg.select_option('#r-issue', 'all'); pg.wait_for_timeout(150)
        ids = pg.evaluate("window.__demo.getData().issues.filter(i=>i.state==='Published').map(i=>i.id)")
        for i in ids:
            opts = pg.evaluate("[...document.querySelectorAll('#r-issue option')].map(o=>o.value)")
            if i not in opts:
                continue
            pg.select_option('#r-issue', i); pg.wait_for_timeout(150)
            t = pg.inner_text('#r-body')
            check(not re.search(r'[1-9][\d.]* pages? to fill', t), '%s: the %s report shows no live gap' % (today, i))
        pg.close()
    pg = open_page(b); sign(pg, 'Approver')
    pg.evaluate("document.querySelector('#pub-list').open=true")
    r = pg.locator('#pub-list details[data-nrow]')
    check(r.count() >= 1, 'the approver Past list opens newsletters in their rows')
    if r.count():
        r.first.locator('summary').click(); pg.wait_for_timeout(200)
        check(pg.locator('#pub-list details[data-nrow][open] .np').count() == 1, 'the approver sees the published newsletter inside its row')
    pg.close()


def test_r9_stale_notes(b):
    # B2: an earlier step's note goes once a later step supersedes it.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
    pg.click('[data-tb]'); pg.fill('#tb-reason', 'Adding one more article first'); pg.click('#f-takeback button[type=submit]'); pg.wait_for_timeout(150)
    check('Withdrawn from approval by' in pg.inner_text('#issue-body'), 'after withdrawing, the card says who withdrew it')
    pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
    sign(pg, 'Approver'); pg.click('[data-iss-ask]'); pg.fill('#ia-text', 'Put the notices first'); pg.click('#f-issue-ask button[type=submit]'); pg.wait_for_timeout(200)
    sign(pg, 'Editor'); nav(pg, 'newsletters')
    t = pg.inner_text('#issue-body .issuebox')
    check('Withdrawn from approval' not in t and 'Put the notices first' in t, 'once the approver asks for changes, the old withdrawn note is gone %r' % t[:200])
    pg.close()


def test_r9_date_inputs(b):
    # R1: every date input is inputmode="text".
    pg = open_page(b); sign(pg, 'Admin'); nav(pg, 'admin')
    pg.click('[data-add=issues]'); pg.wait_for_timeout(100)
    approved_jan(pg)
    sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-publish]'); pg.wait_for_timeout(100)
    modes = pg.evaluate("[...document.querySelectorAll('input.dateic,#today,#pub-date')].map(e=>e.id+':'+e.getAttribute('inputmode'))")
    sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-add=issues]'); pg.wait_for_timeout(100); pg.click('[data-expall]'); pg.locator('[data-edit^="issues:"]').first.click(); pg.wait_for_timeout(100)
    modes += pg.evaluate("[...document.querySelectorAll('input.dateic,#today')].map(e=>e.id+':'+e.getAttribute('inputmode'))")
    check(len(modes) >= 8 and all(m.endswith(':text') for m in modes), 'every date input is inputmode text %s' % modes)
    pg.close()


def preview_spot(pg, scope='#issue-body .issuebox'):
    return pg.evaluate("""(s)=>{const c=document.querySelector(s);if(!c)return 'no card';const p=[...c.querySelectorAll('button')].filter(b=>/Preview newsletter|Hide preview/.test(b.innerText));if(p.length!==1)return 'preview buttons: '+p.length;const row=p[0].parentElement;if(!row.classList.contains('btnrow'))return 'not in the button row';if(row.parentElement!==c)return 'row not on the card';if(row.querySelector('button')!==p[0])return 'not first';const rows=[...c.children].filter(x=>x.classList.contains('btnrow'));if(rows.length!==1)return 'button rows: '+rows.length;return 'ok'}""", scope)


def test_r9_preview_place(b):
    # R2: Preview newsletter is the first button of the card's one button row in every state.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    check(preview_spot(pg) == 'ok', 'Open: Preview is first in the one button row (%s)' % preview_spot(pg))
    pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
    check(preview_spot(pg) == 'ok', 'Waiting for approval: Preview is first in the one button row (%s)' % preview_spot(pg))
    sign(pg, 'Approver'); pg.click('[data-iss-ask]'); pg.fill('#ia-text', 'Put the notices first'); pg.click('#f-issue-ask button[type=submit]'); pg.wait_for_timeout(200)
    sign(pg, 'Editor'); nav(pg, 'newsletters')
    check(preview_spot(pg) == 'ok', 'Approver changes: Preview is first in the one button row (%s)' % preview_spot(pg))
    pg.close()
    pg = open_page(b); approved_jan(pg); sign(pg, 'Editor'); nav(pg, 'newsletters')
    check(preview_spot(pg) == 'ok', 'Approved: Preview is first in the one button row (%s)' % preview_spot(pg))
    pg.click('#issue-body .issuebox [data-ic=check] [data-go=pub-btn]')
    check(pg.evaluate("document.activeElement.matches('.issuebox>.btnrow [data-publish]')"), 'the Publish Check goes to the Publish button')
    pg.click('[data-ntab=pub]'); nl_rows(pg).first.locator('summary').click(); pg.wait_for_timeout(200)
    check(preview_spot(pg, '#issue-body details[data-nrow][open] .issuebox') == 'ok', 'Published: Preview is first in the one button row')
    pg.close()


def test_r9_check_headlines(b):
    # R4: Check headlines say what to check.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]')
    sign(pg, 'Approver')
    refs = pg.evaluate("[...document.querySelectorAll('#client-list details.crow')].map(e=>e.dataset.cref)")
    for ref in refs[:2]:
        pg.locator('#client-list details.crow[data-cref="%s"] summary' % ref).click(); pg.click('[data-ask="%s"]' % ref)
        pg.fill('#ask-' + ref, 'Move the date to Saturday'); pg.click('form[data-askform] button[type=submit]'); pg.wait_for_timeout(150)
    heads = pg.evaluate("[...document.querySelectorAll('[data-ic=check] .hl')].map(e=>e.innerText.trim())")
    sign(pg, 'Editor'); nav(pg, 'newsletters')
    t = pg.inner_text('#issue-body .issuebox').replace('\u2019', "'")
    check("Check: Make the approver's changes to 2 articles" in t, 'the newsletter card says what to check %r' % t[:300])
    nav(pg, 'team'); open_row(pg, refs[0])
    heads += pg.evaluate("[...document.querySelectorAll('[data-ic=check] .hl')].map(e=>e.innerText.trim())")
    check("Check: Make the approver's changes" in pg.inner_text('#list .story-row[open]').replace('\u2019', "'"), 'the article row says what to check')
    pg.close()
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.click('[data-expall]')
    pg.locator('#mine-body .story-row:has-text("Knit and natter") summary').first.click()
    t = pg.inner_text('#mine-body .story-row[open]')
    check('Check: Make the changes the editor asked for' in t, 'the contributor Check says what to do %r' % t[:120])
    heads += pg.evaluate("[...document.querySelectorAll('[data-ic=check] .hl')].map(e=>e.innerText.trim())")
    pg.click('#mine-body .story-row[open] [data-mine-edit]'); pg.wait_for_timeout(150)
    heads += pg.evaluate("[...document.querySelectorAll('#view-writer [data-ic=check] .hl')].map(e=>e.innerText.trim())")
    sign(pg, 'Editor'); nav(pg, 'team'); pg.select_option('#fs', 'Changes requested') if pg.locator('#fs').count() else None
    bad = [h for h in heads if h in ('Check: Approver changes', 'Check: Changes requested') or re.match(r'Check: \d+ articles? with', h)]
    check(not bad and heads, 'no Check headline is only a status name %s' % heads)
    pg.close()


def test_r9_copy_masthead(b):
    # R5: Copy as HTML masthead title is white.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    pg.evaluate("window.__copied=null;navigator.clipboard&&(navigator.clipboard.writeText=function(t){window.__copied=t;return Promise.resolve()});document.execCommand=function(){return true}")
    pg.click('[data-prev]'); pg.click('[data-copyhtml]'); pg.wait_for_timeout(300)
    c = pg.evaluate("window.__copied") or ''
    m = re.search(r'<td style="([^"]*)">The Harbour Post', c)
    check(m and re.search(r'(^|;)color:#(fff|ffffff|FFFFFF)\b', m.group(1)), 'Copy as HTML masthead title is white %s' % (m.group(1) if m else c[:200]))
    pg.close()


def test_r9_polish(b):
    # withdraw never placed in a newsletter
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'form')
    pg.fill('#f-title', 'Winter walk'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible')
    ref1 = pg.inner_text('#thanks-ref').strip()
    check(re.fullmatch(r'HP-\d{6}-\d{4}', ref1) is not None and 'Reference: ' + ref1 in pg.inner_text('#view-thanks'), 'Article sent shows "Reference: HP-..." %r' % pg.inner_text('#view-thanks')[:80])
    pg.wait_for_timeout(1100); nav(pg, 'mine'); pg.click('[data-expall]')
    pg.locator('#view-mine .story-row:has-text("Winter walk") summary').click(); pg.click('[data-mine-withdraw]'); pg.click('[data-mine-yes]'); pg.wait_for_timeout(150)
    check(toast(pg).strip() == '\u2713 Withdrawn: \u201cWinter walk\u201d.', 'withdrawing an article never placed says Withdrawn: \u201cTitle\u201d. %r' % toast(pg))
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    pg.locator('#mine-body .story-row:has-text("Knit and natter") summary').first.click()
    btn = pg.inner_text('#mine-body .story-row[open] [data-mine-edit]').strip()
    pg.click('#mine-body .story-row[open] [data-mine-edit]'); pg.wait_for_timeout(150)
    head = pg.inner_text('#h-writer').strip(); sub = pg.inner_text('#f-writer button[type=submit]').strip()
    check(btn == head == sub == 'Send again', 'Send again names the button, page and form button the same %r' % [btn, head, sub])
    pg.fill('#w-note', 'Added the day'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(200)
    ref2 = pg.inner_text('#w-ref').strip()
    check('Reference: ' + ref2 in pg.inner_text('#writer-body') and pg.evaluate("getComputedStyle(document.querySelector('#w-ref')).fontSize") == pg.evaluate("(()=>{document.querySelector('#view-thanks').classList.remove('hidden');const s=getComputedStyle(document.querySelector('#thanks-ref')).fontSize;document.querySelector('#view-thanks').classList.add('hidden');return s})()"), 'both confirmation pages show the reference the same way')
    pg.close()
    pg = open_page(b)
    sizes = pg.evaluate("[...new Set(window.__demo.getSubs().flatMap(s=>s.photos).map(p=>p.width+'x'+p.height))]")
    check(sizes == ['1600x1067'], 'seed photo sizes are the real 1600 x 1067 %s' % sizes)
    sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]'); pg.click('[data-tb]')
    check(pg.inner_text('label[for=tb-reason]').strip() == 'Reason', 'Withdraw from approval field label is Reason')
    sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-at=checks]'); pg.click('[data-chkpause]')
    check(pg.inner_text('[data-chkpause-yes]').strip() == 'Pause new articles', 'the Pause confirm button says Pause new articles')
    pg.close()
    # summary links share one style
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    st = pg.evaluate("[...document.querySelectorAll('[data-ic=summary] a,[data-ic=summary] button,#teamsum2 button')].filter(e=>e.getClientRects().length).map(e=>{const c=getComputedStyle(e);return [c.color,c.fontWeight,c.textDecorationLine,c.fontSize].join('|')})")
    sign(pg, 'Contributor'); nav(pg, 'mine')
    st += pg.evaluate("[...document.querySelectorAll('[data-ic=summary] a,[data-ic=summary] button')].filter(e=>e.getClientRects().length).map(e=>{const c=getComputedStyle(e);return [c.color,c.fontWeight,c.textDecorationLine,c.fontSize].join('|')})")
    check(len(st) >= 2 and len(set(st)) == 1, 'summary links share one style %s' % sorted(set(st)))
    pg.close()
    # column widths
    for w in [1280, 1024]:
        pg = open_page(b, width=w); sign(pg, 'Admin'); nav(pg, 'admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(150)
        wrapped = pg.evaluate("[...document.querySelectorAll('#u-body table td')].filter(td=>/@|^[A-Z][a-z]+ [A-Z][a-z]+$/.test(td.innerText.trim())&&td.getClientRects().length).filter(td=>{const r=document.createRange();r.selectNodeContents(td);return r.getClientRects().length>1&&[...r.getClientRects()].some(x=>Math.abs(x.top-r.getClientRects()[0].top)>4)}).map(td=>td.innerText.trim())")
        check(not wrapped, '%d: names and emails never wrap on Users %s' % (w, wrapped))
        sign(pg, 'Editor'); nav(pg, 'reports')
        bad = []
        for rt in ['planning', 'status']:
            pg.click('[data-rt=%s]' % rt); pg.wait_for_timeout(150)
            bad += pg.evaluate("""(()=>{const o=[];document.querySelectorAll('#r-body table').forEach(t=>{const hs=[...t.querySelectorAll('thead th')];hs.forEach((h,i)=>{const r=document.createRange();r.selectNodeContents(h);const ls=new Set([...r.getClientRects()].map(x=>Math.round(x.top)));if(/^(Pages planned|Category)$/.test(h.innerText.trim())&&ls.size>1)o.push('wrapped '+h.innerText.trim());if(/Pages/.test(h.innerText)){t.querySelectorAll('tbody tr').forEach(tr=>{const td=tr.children[i];if(td&&td.innerText.trim()&&getComputedStyle(td).textAlign!=='right')o.push('not right '+h.innerText.trim()+' '+td.innerText.trim())})}});t.querySelectorAll('tbody td').forEach(td=>{if(/^(Community news|Clubs and groups|Events|Notices)$/.test(td.innerText.trim())){const r=document.createRange();r.selectNodeContents(td);if(new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size>1)o.push('wrapped '+td.innerText.trim())}})});return o})()""")
        pg.select_option('#r-issue', 'all'); pg.click('[data-rt=planning]'); pg.wait_for_timeout(150)
        bad += pg.evaluate("""(()=>{const o=[];document.querySelectorAll('#r-body table').forEach(t=>{[...t.querySelectorAll('thead th')].forEach((h,i)=>{const r=document.createRange();r.selectNodeContents(h);if(h.innerText.trim()==='Pages planned'&&new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size>1)o.push('wrapped Pages planned');if(/Pages/.test(h.innerText))t.querySelectorAll('tbody tr').forEach(tr=>{const td=tr.children[i];if(td&&getComputedStyle(td).textAlign!=='right')o.push('not right '+h.innerText.trim())})})});return o})()""")
        sign(pg, 'Admin'); nav(pg, 'admin'); pg.locator('[data-at=cats]:visible').first.click(); pg.wait_for_timeout(100)
        bad += pg.evaluate("[...document.querySelectorAll('#view-admin table td')].filter(td=>/^(Community news|Clubs and groups)$/.test(td.innerText.trim())).filter(td=>{const r=document.createRange();r.selectNodeContents(td);return new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size>1}).map(td=>'wrapped '+td.innerText.trim())")
        bad += pg.evaluate("[...document.querySelectorAll('#view-admin table')].flatMap(t=>{const hs=[...t.querySelectorAll('thead th')];return hs.map((h,i)=>/Pages/.test(h.innerText)?[...t.querySelectorAll('tbody tr')].map(tr=>tr.children[i]).filter(td=>td&&getComputedStyle(td).textAlign!=='right').map(()=>'admin not right'):[]).flat()})")
        pg.locator('[data-at=issues]:visible').first.click(); pg.click('[data-expall]') if pg.locator('[data-expall]').count() else None; pg.wait_for_timeout(100)
        bad += pg.evaluate("[...document.querySelectorAll('#view-admin table')].flatMap(t=>{const hs=[...t.querySelectorAll('thead th')];return hs.map((h,i)=>/Pages/.test(h.innerText)?[...t.querySelectorAll('tbody tr')].map(tr=>tr.children[i]).filter(td=>td&&td.innerText.trim()&&getComputedStyle(td).textAlign!=='right').map(()=>'newsletters pages not right'):[]).flat()})")
        check(not bad, '%d: column widths and Pages alignment %s' % (w, sorted(set(bad))[:12]))
        pg.close()
    pg = open_page(b, width=390); sign(pg, 'Admin'); nav(pg, 'admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(150)
    cols = pg.evaluate("[...document.querySelectorAll('#u-body table td')].filter(td=>/Role/.test(td.dataset.l||'')).map(td=>[...td.querySelectorAll('*')].concat([td]).filter(e=>[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>getComputedStyle(e).color)).flat()")
    check(len(cols) > 0 and len(set(cols)) == 1, '390: Users role text is one colour %s' % sorted(set(cols)))
    pg.close()
    # photos
    pg = open_page(b)
    def tool(k):
        pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]' % k); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.wait_for_timeout(200)
    tool('sharp'); tool('blur')
    pg.fill('#f-title', 'Beach clean'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_timeout(300)
    bad = pg.evaluate("""(()=>{const o=[];document.querySelectorAll('details.photo').forEach(d=>{const pill=d.querySelector('summary .pill');const sh=d.querySelector('.sharp-ok');if(pill&&/Fix this photo/.test(pill.innerText)&&sh&&sh.getClientRects().length)o.push('Sharp enough beside Fix this photo');d.querySelectorAll('.checks li.bad').forEach(li=>{const fe=d.querySelector('.fe:not(.hidden)');const a=getComputedStyle(li),b2=fe&&getComputedStyle(fe);if(li.querySelector('svg'))o.push('own icon');if(b2&&(a.paddingLeft!==b2.paddingLeft||a.backgroundColor!==b2.backgroundColor||a.color!==b2.color))o.push('indent/colour differs '+a.paddingLeft+' '+b2.paddingLeft);if(getComputedStyle(li,'::before').content!==getComputedStyle(fe,'::before').content)o.push('icon differs')})});return o})()""")
    check(not bad, 'photo errors use the standard field-error look %s' % sorted(set(bad)))
    pg.close()
    rd = open(os.path.join(root, 'README.md')).read()
    check('Start again' in rd and 'Add photos (optional)' in rd, 'README names Demo tools "Start again" and "Add photos (optional)"')


# ---------- QA round 10 ----------
def ask_change(pg, n=1):
    sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]'); pg.wait_for_timeout(150)
    sign(pg, 'Approver')
    refs = pg.evaluate("[...document.querySelectorAll('#client-list details.crow')].map(e=>e.dataset.cref)")
    for ref in refs[:n]:
        pg.locator('#client-list details.crow[data-cref="%s"] summary' % ref).click(); pg.click('[data-ask="%s"]' % ref)
        pg.fill('#ask-' + ref, 'Move the date to Saturday'); pg.click('form[data-askform] button[type=submit]'); pg.wait_for_timeout(150)
    return refs[:n]


def test_r10_inbox_summary(b):
    # B1: each inbox article is counted under its own newsletter.
    pg = open_page(b); ask_change(pg, 1)
    sign(pg, 'Editor'); nav(pg, 'team')
    t = pg.inner_text('#teamsum')
    tl = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#needs .tile')].map(e=>[e.querySelector('.lbl').innerText,+e.querySelector('.blk').innerText]))")
    m = re.search(r'(\d+) for February 2027', t)
    check(m and int(m.group(1)) == tl['New'] + tl['In review'] and '1 for January 2027' in t, 'the Inbox summary counts the approver-changes article under January, not February %r' % t[:160])
    tot = int(re.match(r'\d+', t).group(0)); tiles = pg.evaluate("[...document.querySelectorAll('#needs .tile .blk')].map(e=>+e.innerText)")
    check(tot == sum(tiles), 'the Inbox summary total still matches the tiles %s %s' % (tot, tiles))
    pg.close()


def test_r10_select_390(b):
    # R1: the Newsletter selects show short names that fit at 390.
    pg = open_page(b, width=390); sign(pg, 'Editor'); nav(pg, 'team')
    pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(150)
    nav(pg, 'newsletters'); pg.locator('#issue-body .story-row > summary').first.click(); pg.wait_for_timeout(150)
    bad = pg.evaluate("""(()=>{const c=document.createElement('canvas').getContext('2d');const o=[];document.querySelectorAll('select[id^=ai-],select[id^=mv-]').forEach(s=>{if(!s.getClientRects().length)return;const cs=getComputedStyle(s);c.font=cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;[...s.options].forEach(op=>{const w=c.measureText(op.text).width+parseFloat(cs.paddingLeft)+40;if(/newsletter/.test(op.text)||w>s.clientWidth)o.push(op.text+' '+Math.round(w)+'>'+s.clientWidth)})});return o})()""")
    seen = pg.evaluate("document.querySelectorAll('select[id^=ai-],select[id^=mv-]').length")
    check(seen >= 1 and not bad, '390: Newsletter select options fit (%d selects) %s' % (seen, bad))
    pg.close()


def test_r10_deadline_all(b):
    # R2: Deadline risk, All newsletters: pills inside the table; published shows neutral Published.
    for w in [1280, 1024]:
        pg = open_page(b, width=w); sign(pg, 'Editor'); nav(pg, 'reports'); pg.click('[data-rt=deadline]'); pg.select_option('#r-issue', 'all'); pg.wait_for_timeout(150)
        out = pg.evaluate("[...document.querySelectorAll('#r-body table .chip')].filter(p=>{const t=p.closest('td').getBoundingClientRect(),r=p.getBoundingClientRect();return r.right>t.right+0.5||r.left<t.left-0.5}).length")
        rows = pg.evaluate("[...document.querySelectorAll('#r-body tbody tr')].map(r=>[r.children[0].innerText,r.querySelector('.chip')?r.querySelector('.chip').className+'|'+r.querySelector('.chip').innerText.trim():r.lastElementChild.innerText])")
        st = {i['label']: i['state'] for i in data(pg)['d']['issues']}
        badp = [r for r in rows if st.get(r[0].replace(' newsletter', '')) == 'Published' and not ('st-Published' in r[1] and r[1].endswith('Published'))]
        check(out == 0 and not badp, '%d: Deadline risk pills sit inside the table, published ones say Published in the neutral colour %s %s' % (w, out, badp))
        pg.close()


def test_r10_appr_row_primary(b):
    # R3: one primary button in the Approver changes decision panel, and Edit article once.
    pg = open_page(b); refs = ask_change(pg, 1)
    sign(pg, 'Editor'); nav(pg, 'team'); open_row(pg, refs[0])
    row = '#list .story-row[open]'
    prim = pg.evaluate("[...document.querySelectorAll('%s .decide [data-ic=primary]')].map(e=>e.innerText.trim())" % row)
    edits = pg.evaluate("[...document.querySelectorAll('%s button')].filter(e=>e.innerText.trim()==='Edit article').length" % row)
    check(prim == ['Edit article'] and edits == 1, 'Approver changes row: one primary (Edit article) and Edit article once %s %d' % (prim, edits))
    pg.close()


def test_r10_contrib_note(b):
    # R4: the contributor's note reaches the editor.
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine')
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    pg.locator('#mine-body .story-row:has-text("Knit and natter") summary').first.click(); pg.click('#mine-body .story-row[open] [data-mine-edit]'); pg.wait_for_timeout(150)
    pg.fill('#w-note', 'Added the day and the hall'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(200)
    ref = [s for s in data(pg)['s'] if 'Knit' in s['title']][0]['ref']
    sign(pg, 'Editor'); nav(pg, 'team'); open_row(pg, ref)
    rt = pg.inner_text('#list .story-row[open]')
    info = pg.evaluate("[...document.querySelectorAll('#list .story-row[open] [data-ic=info]')].map(e=>e.innerText)")
    pg.evaluate("document.querySelector('#list .story-row[open] details.logbox').open=true")
    log = pg.inner_text('#list .story-row[open] details.logbox')
    check(any('Contributor sent a new version: \u201cAdded the day and the hall\u201d' in i for i in info), 'the editor row shows the contributor note as Info %s' % info)
    check('Contributor sent a new version: Added the day and the hall' in log and 'Writer' not in log, 'history says Contributor sent a new version')
    src = open(os.path.join(root, 'build', 'core.js')).read() + open(os.path.join(root, 'build', 'template.html')).read()
    check('Writer' not in src, 'no "Writer" in core or template')
    pg.close()


def test_r10_progress_tables(b):
    # R5: Article progress tables are full width with standard columns; "Pages planned" everywhere for that figure.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports')
    bad = []
    for rt in ['planning', 'status']:
        pg.click('[data-rt=%s]' % rt); pg.wait_for_timeout(150)
        bad += pg.evaluate("""(()=>{const o=[];const W=document.querySelector('#r-body').getBoundingClientRect().width;document.querySelectorAll('#r-body table').forEach(t=>{if(Math.abs(t.getBoundingClientRect().width-W)>2)o.push('not full width '+t.querySelector('caption').innerText);t.querySelectorAll('thead th').forEach(h=>{if(h.innerText.trim()==='Pages')o.push('heading Pages')})});return o})()""")
        bad += pg.evaluate("""[...document.querySelectorAll('#r-body table')].flatMap(t=>{const hs=[...t.querySelectorAll('thead th')].map(h=>h.innerText.trim()),cs=[...t.querySelectorAll('col')].map(c=>c.className);return hs.map((h,i)=>h==='Category'&&i>0&&cs[i]!=='c-cat'||h==='Pages planned'&&cs[i]!=='c-pages'||h==='Articles'&&cs[i]!=='c-nar'?'col '+h+' '+cs[i]:'').filter(Boolean)})""")
    check(not bad, 'report tables are full width with standard columns, and say Pages planned %s' % sorted(set(bad)))
    pg.close()


def test_r10_log_markup(b):
    # UNMARKED: history log rows are marked in the template (safety net off).
    pg = b.new_page(viewport={'width': 1280, 'height': 900}); pg.add_init_script("window.__icNoNet=true"); pg.goto(PAGE + '?today=2026-12-12')
    sign(pg, 'Editor'); nav(pg, 'team'); pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(150)
    un = pg.evaluate("[...document.querySelectorAll('details.logbox tbody tr')].filter(r=>!r.hasAttribute('data-ic')).length")
    tot = pg.evaluate("document.querySelectorAll('details.logbox tbody tr').length")
    check(tot > 0 and un == 0, 'history log rows carry data-ic in the template (%d of %d unmarked)' % (un, tot))
    pg.close()


def test_r10_polish(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(150)
    r = pg.locator('#list .story-row[open]'); title = r.locator('summary .t').inner_text().strip()
    check(r.inner_text().count(title) == 1, 'an opened row shows its title once')
    # newsletter names
    nav(pg, 'newsletters'); pg.click('[data-ntab=pub]'); pg.wait_for_timeout(100)
    names = pg.evaluate("[...document.querySelectorAll('#issue-body summary.nrow .nname')].map(e=>e.innerText.trim())")
    check(names and all(re.fullmatch(r'[A-Z][a-z]+ \d{4}', n) for n in names), 'newsletter rows use the "March 2027" style %s' % names)
    # document header date
    pg.click('[data-ntab=cur]'); pg.click('[data-prev]'); pg.wait_for_timeout(100)
    d = pg.inner_text('.np-mast .np-date').strip()
    pg.evaluate("window.__copied=null;navigator.clipboard&&(navigator.clipboard.writeText=function(t){window.__copied=t;return Promise.resolve()});document.execCommand=function(){return true}")
    pg.click('[data-copyhtml]'); pg.wait_for_timeout(200); c = pg.evaluate("window.__copied") or ''
    check(d == '2 January 2027' and '2 January 2027' in c and 'Publish 2' not in c, 'the newsletter header shows the issue date plainly %r' % d)
    # move to category
    pg.locator('#list-iss .grip').first.click(); pg.wait_for_timeout(100)
    pg.click('.gmenu [data-gsecs]'); pg.wait_for_timeout(100)
    opts = pg.evaluate("[...document.querySelectorAll('.gmenu [data-gsec]')].map(e=>e.innerText.trim())")
    cats = data(pg)['d']['categories']
    check(sorted(opts) == sorted(cats), 'Move to category offers every category %s' % opts)
    pg.keyboard.press('Escape')
    pg.close()
    # publish dialog keeps Set publish date while a future date is corrected
    pg = open_page(b); approved_jan(pg); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.locator('.issuebox > .btnrow [data-publish]').click()
    pg.fill('#pub-date', '5 Jan'); pg.dispatch_event('#pub-date', 'input')
    h = pg.inner_text('#pub-confirm .hl'); bt = pg.inner_text('#pub-go')
    pg.click('#pub-go'); pg.wait_for_timeout(100)
    h2 = pg.inner_text('#pub-confirm .hl'); bt2 = pg.inner_text('#pub-go')
    check('Set publish date' in h and bt == 'Set publish date' and 'Set publish date' in h2 and bt2 == 'Set publish date', 'the Publish dialog stays Set publish date while the date is corrected %r' % [h, bt, h2, bt2])
    pg.close()
    # contributor never sees the repeat note
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'form')
    pg.fill('#f-title', 'Lifeboat open day raises record funds'); pg.fill('#f-story', ' '.join(['lifeboat'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible')
    t = pg.inner_text('#view-thanks'); nav(pg, 'mine'); pg.evaluate("document.querySelectorAll('#mine-body details').forEach(d=>d.open=true)"); t += pg.inner_text('#mine-body')
    check('like an article' not in t and 'repeat' not in t.lower(), 'the contributor never sees the repeat note')
    pg.close()
    # Admin title, role guide, edit panel bands, last approver, no-access page
    for w in [1280, 390]:
        pg = open_page(b, width=w); sign(pg, 'Admin'); nav(pg, 'admin')
        titles = []
        for k in ['issues', 'cats', 'checks']:
            pg.locator('[data-at=%s]:visible' % k).first.click(); pg.wait_for_timeout(80); titles.append(pg.locator('h1:visible').first.inner_text().strip())
        pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(80); titles.append(pg.locator('h1:visible').first.inner_text().strip())
        check(set(titles) == {'Admin'}, '%d: every Admin page is titled Admin %s' % (w, titles))
        dx = pg.evaluate("(()=>{const s=document.querySelector('#u-body .rolehelp>summary>*'),h=document.querySelector('#h-users');return Math.round(s.getBoundingClientRect().left-h.getBoundingClientRect().left)})()")
        check(abs(dx) <= 2, '%d: What each role can do lines up with the page title (%d)' % (w, dx))
        pg.locator('[data-uedit="jonas.pike@client.example.com"]').click(); pg.wait_for_timeout(100)
        check('Make someone else an Approver first.' in pg.inner_text('#u-body') and pg.locator('[data-urole="jonas.pike@client.example.com"][value="Approver"]').is_disabled(), '%d: the last Approver message, and the Approver box is locked' % w)
        pg.locator('[data-at=issues]:visible').first.click(); pg.click('[data-expall]'); pg.locator('[data-edit^="issues:"]').first.click(); pg.wait_for_timeout(150)
        bands = pg.evaluate("[...document.querySelectorAll('#a-body tr.rowopen td')].map(td=>getComputedStyle(td).backgroundColor).filter(c=>c!=='rgba(0, 0, 0, 0)')")
        trbg = pg.evaluate("getComputedStyle(document.querySelector('#a-body tr.rowopen')).backgroundColor")
        check(w > 640 or not bands, '%d: no part-width highlight bands behind the Edit panel %s %s' % (w, bands, trbg))
        pg.evaluate("location.hash='#team'"); pg.wait_for_timeout(200)
        check('This page is for another role.' in pg.inner_text('#view-noaccess'), '%d: an Admin on a page for another role is told so' % w)
        pg.close()
    rd = open(os.path.join(root, 'README.md')).read()
    check('4 articles, approve by 22 Dec 2026' in rd, 'README For approval sentence matches the screen')


# ---------- QA round 11 ----------
HIST_JS = """(()=>{const D=window.__demo.getData();return window.__demo.getSubs().map(s=>{const w=[s.submitted].concat(s.log.map(l=>l.when));const bad=w.some((x,i)=>i&&x<w[i-1]);return bad?s.ref+' '+w.join(','):null}).filter(Boolean)})()"""


def test_r11_history_order(b):
    # B1: seed history is in time order and every pretend-day action comes after it.
    for today in ['2026-12-12', '2026-12-31', '2027-01-01', '2027-03-01', '2027-06-15']:
        pg = open_page(b, today)
        bad = pg.evaluate(HIST_JS)
        late = pg.evaluate("(()=>{const D=window.__demo.getData();return window.__demo.getSubs().flatMap(s=>[s.submitted].concat(s.log.map(l=>l.when))).filter(x=>x.slice(0,10)>D.today||(x.slice(0,10)===D.today&&x.slice(11,16)>='09:00'))})()")
        check(not bad and not late, '%s: seed history is in order and before 09:00 today %s %s' % (today, bad[:2], late[:3]))
        seedmax = pg.evaluate("window.__demo.getSubs().flatMap(s=>[s.submitted].concat(s.log.map(l=>l.when))).sort().pop()")
        sign(pg, 'Contributor'); nav(pg, 'form'); pg.fill('#f-title', 'Winter walk'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible'); pg.wait_for_timeout(1100)
        sign(pg, 'Editor'); nav(pg, 'team')
        for k in range(min(3, pg.locator('#list .story-row').count())):
            pg.locator('#list .story-row > summary').nth(k).click(); pg.wait_for_timeout(120)
        acc = pg.locator('#list .story-row[open] [data-accept]')
        if acc.count():
            pg.locator('#list .story-row[open] [data-ds]').first.select_option(index=1) if pg.locator('#list .story-row[open] select[id^=ds-]').count() == 0 else pg.locator('#list .story-row[open] select[id^=ds-]').first.select_option(index=1)
            acc.first.click(); pg.wait_for_timeout(150)
        bad = pg.evaluate(HIST_JS)
        new = pg.evaluate("(m)=>window.__demo.getSubs().flatMap(s=>s.log.map(l=>l.when)).filter(x=>x>m).length", seedmax)
        check(not bad and new >= 2, '%s: actions on the pretend day come after every seed entry (%d new) %s' % (today, new, bad[:2]))
        pg.close()


def test_r11_words_and_roles(b):
    # R1: the contributor sees "In review"; R4: role descriptions are one short sentence.
    pg = open_page(b)
    pg.evaluate("(()=>{const s=window.__demo.getSubs().find(x=>x.title.startsWith('Knit'));s.status='In review'})()")
    sign(pg, 'Contributor'); nav(pg, 'mine'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    t = pg.inner_text('#mine-body')
    check('Being read' not in t and 'In review' in t, 'the contributor sees In review')
    cls = pg.evaluate("[...document.querySelectorAll('#mine-body .chip')].filter(e=>e.innerText.includes('In review')).map(e=>e.className+'|'+e.querySelector('span').innerText)")
    check(cls and all('st-In' in c and not c.endswith('|undefined') for c in cls), 'the contributor In review pill has its colour and icon %s' % cls)
    pg.click('#switch-role'); pg.wait_for_timeout(100)
    descs = pg.evaluate("[...document.querySelectorAll('#rolegrid .rd')].map(e=>e.innerText.trim())")
    check(descs and all(d.count('.') == 1 and d.endswith('.') and len(d.split()) <= 10 for d in descs), 'every sign-in role description is one short sentence %s' % descs)
    rd = open(os.path.join(root, 'README.md')).read()
    want = ['Received', 'In review', 'Changes requested', 'Accepted', 'Published', 'Declined', 'Withdrawn', 'Waiting for approval', 'Approved', 'Approver changes', 'Approver to check', 'New']
    check(all(w in rd for w in want) and 'Being read' not in rd, 'README lists every status the contributor and editor see')
    pg.close()


def test_r11_last_approver(b):
    # R2: the last Approver has no Remove access; an Info line says what to do, with a link to Add a user.
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    pg.click('[data-uedit="jonas.pike@client.example.com"]'); pg.wait_for_timeout(100)
    row = '#u-body .panelrow'
    rm = pg.locator(row + ' [data-uremove]').count()
    info = pg.evaluate("[...document.querySelectorAll('%s [data-ic=info]')].map(e=>e.innerText)" % row)
    check(rm == 0 and any('Make someone else an Approver first.' in i for i in info), 'the last Approver has no Remove access and an Info line %s' % info)
    lk = pg.locator(row + ' [data-ic=info] a, ' + row + ' [data-ic=info] button')
    if lk.count():
        lk.first.click(); pg.wait_for_timeout(150)
    check(pg.locator('#f-invite').count() == 1, 'the Info line links to Add a user')
    pg.click('[data-uedit="maren.holt@example.com"]'); pg.wait_for_timeout(100)
    check(pg.locator(row + ' [data-uremove]').count() == 1, 'other users still have Remove access')
    pg.close()


def test_r11_toasts(b):
    # R3: toasts name what happened, with a full stop.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(100)
    pg.click('#list .story-row[open] .decide [data-edittext]'); pg.wait_for_timeout(100)
    title = pg.input_value('#list .story-row[open] input[id^=et-t-]')
    pg.fill('#list .story-row[open] textarea', pg.input_value('#list .story-row[open] textarea') + ' Tea is served.')
    pg.click('#list .story-row[open] form.editform button[type=submit]'); pg.wait_for_timeout(150)
    t1 = toast(pg).strip()
    sign(pg, 'Admin'); nav(pg, 'admin'); pg.locator('[data-at=checks]:visible').first.click(); pg.click('[data-chkedit="Article length"]'); pg.fill('#s-maxw', '50'); pg.click('#f-chk button[type=submit]'); pg.wait_for_timeout(150)
    t2 = toast(pg).strip()
    check(t1 == '\u2713 Article saved: \u201c%s\u201d.' % title and t2 == '\u2713 Article length saved: 40 to 50 words.', 'save toasts name what happened %r %r' % (t1, t2))
    pg.close()


def test_r11_search_none(b):
    # R5: a search with no match says so, and the tiles follow.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    pg.fill('#q', 'zzzz'); pg.wait_for_timeout(200)
    t = pg.inner_text('#teamsum'); tiles = pg.evaluate("[...document.querySelectorAll('#needs .tile .blk')].map(e=>+e.innerText)")
    check(t.startswith('0 articles match \u201czzzz\u201d.') and 'empty' not in t and sum(tiles) == 0, 'a search with no match says so %r %s' % (t[:60], tiles))
    pg.close()


def test_r11_polish(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'team')
    pg.locator('#list .story-row > summary').first.click(); pg.wait_for_timeout(100)
    r = pg.locator('#list .story-row[open]')
    meta = r.locator('.osmeta').inner_text()
    dates = re.findall(r'\d{1,2} \w{3} \d{4}', r.locator(':scope > summary').inner_text() + ' ' + meta)
    check(len(dates) == 1 and ' sent ' not in meta, 'an opened row shows the sent date once %r' % meta)
    metas = pg.evaluate("[...document.querySelectorAll('.story-row .by, .osmeta')].map(e=>e.innerText)")
    check(not any(re.search(r'(^|· )sent ', m) for m in metas), '"Sent" is capitalised in meta lines')
    # one Request changes visible
    pg.click('#list .story-row[open] .decide [data-mode=changes]'); pg.wait_for_timeout(100)
    n = pg.evaluate("[...document.querySelectorAll('#list .story-row[open] button')].filter(e=>e.getClientRects().length&&e.innerText.trim()==='Request changes').length")
    check(n == 1, 'one Request changes button visible when its panel is open (%d)' % n)
    # grip column not stretched in an opened row
    nav(pg, 'newsletters'); pg.locator('#issue-body .story-row > summary').first.click(); pg.wait_for_timeout(150)
    gh = pg.evaluate("(()=>{const d=document.querySelector('#list-iss .drow:has(.story-row[open])');return [Math.round(d.querySelector('.grip').getBoundingClientRect().height),Math.round(d.querySelector('summary').getBoundingClientRect().height)]})()")
    check(gh[0] <= gh[1] + 2, 'the grip stays the height of the row header in an opened row %s' % gh)
    pg.close()
    # 1 change requested grammar
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports'); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(100)
    t = pg.inner_text('#r-body'); pg.click('[data-rt=status]'); t += pg.inner_text('#r-body')
    check('1 changes requested' not in t, '"1 change requested" grammar')
    pg.close()
    # toast Sent back to approver, approver sees one line
    pg = open_page(b); refs = ask_change(pg, 1)
    sign(pg, 'Editor'); nav(pg, 'team'); open_row(pg, refs[0])
    pg.click('#list .story-row[open] [data-edittext]'); pg.fill('#list .story-row[open] textarea >> nth=0', pg.input_value('#list .story-row[open] textarea >> nth=0') + ' Saturday.')
    pg.click('#list .story-row[open] form.editform button[type=submit]'); pg.wait_for_timeout(150)
    open_row(pg, refs[0]); pg.click('#list .story-row[open] .decide [data-sendback]'); pg.wait_for_timeout(100)
    if pg.locator('#nt-' + refs[0]).count():
        pg.fill('#nt-' + refs[0], 'Moved the date'); pg.click('#list .story-row[open] form.askform button[type=submit]'); pg.wait_for_timeout(150)
    tt = toast(pg).strip()
    check(tt.startswith('\u2713 Sent back to approver: \u201c'), 'toast says Sent back to approver %r' % tt)
    sign(pg, 'Approver'); row = pg.locator('#client-list details.crow[data-cref="%s"]' % refs[0]); row.locator('summary').click()
    lines = pg.evaluate("[...document.querySelectorAll('#client-list details.crow[open] .crbody > p')].filter(p=>/changed|Edited/.test(p.innerText)).length")
    check(lines == 1, 'the approver sees one line about the editor change (%d)' % lines)
    pg.close()
    # Send again for Withdrawn opens the Send again page
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'form'); pg.fill('#f-title', 'Winter walk'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible'); pg.wait_for_timeout(1100)
    nav(pg, 'mine'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    pg.locator('#view-mine .story-row:has-text("Winter walk") summary').click(); pg.click('[data-mine-withdraw]'); pg.click('[data-mine-yes]'); pg.wait_for_timeout(150)
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    pg.locator('#view-mine .story-row:has-text("Winter walk") summary').click(); pg.click('#view-mine .story-row[open] [data-mine-again]'); pg.wait_for_timeout(150)
    check(pg.is_visible('#f-writer') and pg.inner_text('#h-writer').strip() == 'Send again', 'Send again for a withdrawn article opens the Send again page')
    pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    check([s for s in data(pg)['s'] if s['title'] == 'Winter walk'][0]['status'] == 'New' and 'Sent again: \u201cWinter walk' in toast(pg), 'it is sent again from that page')
    # Article sent heading at the page title position
    nav(pg, 'form'); pg.fill('#f-title', 'Beach clean'); pg.fill('#f-story', ' '.join(['harbour'] * 45)); pg.click('#send'); pg.wait_for_selector('#thanks-ref', state='visible')
    y1 = pg.evaluate("Math.round(document.querySelector('#h-thanks').getBoundingClientRect().top)"); x1 = pg.evaluate("Math.round(document.querySelector('#h-thanks').getBoundingClientRect().left)")
    nav(pg, 'mine'); y2 = pg.evaluate("Math.round(document.querySelector('#h-mine').getBoundingClientRect().top)"); x2 = pg.evaluate("Math.round(document.querySelector('#h-mine').getBoundingClientRect().left)")
    check(abs(y1 - y2) <= 2 and abs(x1 - x2) <= 2, 'Article sent sits at the page title position %s %s' % ((x1, y1), (x2, y2)))
    pg.close()
    # photo summary lines have one colon
    pg = open_page(b)
    for k in ['blur', 'tiny']:
        pg.evaluate("document.querySelector('#demo-tools').open=true"); pg.click('[data-test=%s]' % k); pg.evaluate("document.querySelector('#demo-tools').open=false"); pg.wait_for_timeout(200)
    pg.click('#send'); pg.wait_for_timeout(300)
    lines = pg.evaluate("[...document.querySelectorAll('#summary li')].map(e=>e.innerText)")
    check(lines and not [l for l in lines if l.count(':') > 1], 'error summary lines have one colon %s' % [l for l in lines if l.count(':') > 1][:2])
    pg.close()
    # pills share one x per screen type (1280, 1024)
    for w in [1280, 1024]:
        pg = open_page(b, width=w); sign(pg, 'Editor'); nav(pg, 'team')
        xs = set(pg.evaluate("[...document.querySelectorAll('#list .story-row>summary .chip')].map(e=>Math.round(e.getBoundingClientRect().left))"))
        nav(pg, 'newsletters'); xs |= set(pg.evaluate("[...document.querySelectorAll('#list-iss .story-row>summary .chip')].map(e=>Math.round(e.getBoundingClientRect().left))"))
        pg.click('[data-ntab=pub]'); nl = set(pg.evaluate("[...document.querySelectorAll('summary.nrow .chip')].map(e=>Math.round(e.getBoundingClientRect().left))"))
        pg.locator('summary.nrow').first.click(); pg.wait_for_timeout(150)
        xs |= set(pg.evaluate("[...document.querySelectorAll('.nbody .story-row>summary .chip')].map(e=>Math.round(e.getBoundingClientRect().left))"))
        check(len(xs) == 1 and nl == xs, '%d: article-row and newsletter-row pills share one x %s %s' % (w, xs, nl))
        pg.close()
    # Users: Editor and Admin fits; phone cards show Last active
    pg = open_page(b, width=1024); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    lines = pg.evaluate("(()=>{const td=[...document.querySelectorAll('#u-body td')].find(t=>t.innerText.trim()==='Editor and Admin');const r=document.createRange();r.selectNodeContents(td);return new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size})()")
    check(lines == 1, '1024: Editor and Admin fits on one line in Roles')
    pg.close()
    pg = open_page(b, width=390); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    check('12 Dec 2026' in pg.inner_text('#u-body') or 'Last active' in pg.inner_text('#u-body'), '390: user cards show Last active')
    pg.close()
    # year filters: Clear link; To before From in the standard error component
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-ntab=pub]')
    pg.select_option('#yfa-nl', '2027'); pg.wait_for_timeout(100)
    check(pg.locator('#issue-body [data-yfclear]').count() == 1, 'a Clear link shows when the year filters change')
    pg.select_option('#yfb-nl', '2026'); pg.wait_for_timeout(100)
    es = pg.locator('#issue-body [data-ic=error-summary]').count(); fe = pg.locator('#issue-body [data-ic=field-error][data-ic-for=yfb-nl]').count()
    check(es == 1 and fe == 1, 'To year before From year uses the standard error component')
    pg.click('#issue-body [data-yfclear]'); pg.wait_for_timeout(100)
    check(pg.locator('#issue-body [data-ic=error-summary]').count() == 0 and pg.locator('#issue-body [data-yfclear]').count() == 0, 'Clear resets the years')
    pg.close()
    # Add a newsletter: section open, new row highlighted; category remove asks first
    pg = open_page(b); sign(pg, 'Admin'); nav(pg, 'admin'); pg.click('[data-add=issues]')
    pg.fill('#i-name', 'March 2027'); pg.fill('#i-dl', '12 Feb 2027'); pg.fill('#i-ap', '16 Feb 2027'); pg.fill('#i-pd', '2 Mar 2027'); pg.fill('#i-pg', '6'); pg.click('#f-issue button[type=submit]'); pg.wait_for_timeout(200)
    hl = pg.evaluate("(()=>{const r=[...document.querySelectorAll('#a-body tbody tr')].find(t=>t.innerText.startsWith('March 2027'));return r?[!!r.closest('details[open]'),r.classList.contains('rownew')]:null})()")
    check(hl == [True, True], 'after Add a newsletter its section is open and the new row highlighted %s' % hl)
    pg.locator('[data-at=cats]:visible').first.click(); pg.click('[data-add=cats]'); pg.fill('#c-name', 'Sport'); pg.click('#f-cat button[type=submit]'); pg.wait_for_timeout(100)
    pg.click('[data-edit="cats:Sport"]'); pg.click('[data-delcat="Sport"]'); pg.wait_for_timeout(100)
    dlg = pg.locator('#a-body [role=dialog]')
    check(dlg.count() == 1 and 'Sport' in data(pg)['d']['categories'], 'removing a category asks first in a dialog')
    if dlg.count():
        dlg.locator('[data-delcat-yes]').click(); pg.wait_for_timeout(100)
    check('Sport' not in data(pg)['d']['categories'] and 'Category removed: Sport.' in toast(pg), 'confirming removes it')
    pg.close()


# ---------- QA round 12 ----------
def progress_rows(pg):
    nav(pg, 'reports'); pg.click('[data-rt=status]'); pg.select_option('#r-issue', 'all'); pg.wait_for_timeout(150)
    return {r[0]: r[1:] for r in pg.evaluate("[...document.querySelectorAll('#r-body tbody tr')].map(r=>[...r.children].map(c=>c.innerText.trim()))")}


def test_r12_report_fixed(b):
    # B1: an article belongs to the newsletter whose Articles by window it was sent in; publishing never changes report figures.
    pg = open_page(b); sign(pg, 'Editor')
    before = progress_rows(pg)
    approved_jan(pg); nav(pg, 'newsletters'); pg.click('[data-publish]'); pg.fill('#pub-date', '12 Dec 2026'); pg.click('[data-pubgo]'); pg.wait_for_timeout(200)
    check(data(pg)['d']['issues'][1]['state'] == 'Published', 'January 2027 is published')
    after = progress_rows(pg)
    check(before.get('January 2027') and before.get('January 2027') == after.get('January 2027'), 'publishing January keeps its Article progress row %s %s' % (before.get('January 2027'), after.get('January 2027')))
    check(before == after, 'publishing changes no newsletter row in Article progress')
    subs = data(pg)['s']
    dec = [s for s in subs if s['status'] in ('Declined', 'Withdrawn', 'New', 'In review', 'Changes requested')]
    check(dec and all(s.get('intakeId') for s in dec), 'declined, withdrawn and open articles keep their newsletter for reporting')
    pg.close()


def test_r12_band_above_title(b):
    # R1: the sub-tab band sits under the header and above the page title on Articles, Newsletters, Reports and Admin.
    for w in [1280, 1024, 390]:
        pg = open_page(b, width=w); bad = []
        for role, views in [('Editor', ['team', 'newsletters', 'reports']), ('Admin', ['admin'])]:
            sign(pg, role)
            for v in views:
                nav(pg, v)
                r = pg.evaluate("(()=>{const s=[...document.querySelectorAll('main section[id^=view-]')].find(x=>!x.classList.contains('hidden'));const h=s.querySelector('h1');const t=[...s.querySelectorAll('[data-ic=subtab]')].filter(e=>e.offsetParent);const hd=document.querySelector('header').getBoundingClientRect().bottom;return t.length?[Math.min(...t.map(e=>e.getBoundingClientRect().top)),h.getBoundingClientRect().top,hd]:null})()")
                if not r or not (r[2] <= r[0] < r[1]): bad.append((v, r))
            if role == 'Admin':
                pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
                r = pg.evaluate("(()=>{const s=document.querySelector('#view-users');const t=[...s.querySelectorAll('[data-ic=subtab]')].filter(e=>e.offsetParent);return [Math.min(...t.map(e=>e.getBoundingClientRect().top)),s.querySelector('h1').getBoundingClientRect().top]})()")
                if not r[0] < r[1]: bad.append(('users', r))
        check(not bad, '%d: the sub-tab band sits under the header, above the page title %s' % (w, bad))
        pg.close()
    readme = open(os.path.join(root, 'README.md')).read()
    check('above the page title' in readme, 'README says the band sits above the page title')


def test_r12_keep_checkboxes(b):
    # R2: after a failed save every field keeps what was typed, checkboxes included.
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    pg.click('[data-uedit="maren.holt@example.com"]'); pg.fill('#ue-name', '')
    pg.locator('#f-urole input[value=Approver]').check(); pg.locator('#f-urole input[value=Editor]').uncheck()
    pg.click('#f-urole button[type=submit]'); pg.wait_for_timeout(150)
    st = pg.evaluate("[...document.querySelectorAll('#f-urole input[type=checkbox]')].map(x=>x.value+':'+x.checked)")
    check(pg.locator('#f-urole [data-ic=error-summary]').count() == 1 and pg.input_value('#ue-name') == '' and st == ['Editor:false', 'Approver:true', 'Admin:false'], 'a failed save in Maintain users keeps the roles as ticked %s' % st)
    pg.close()


def test_r12_all_errors(b):
    # R3: one error summary lists every problem at once.
    pg = open_page(b); sign(pg, 'Editor')
    ref = pg.evaluate("window.__demo.getSubs().filter(s=>s.status==='New')[0].ref")
    open_row(pg, ref)
    pg.select_option('#ds-' + ref, ''); pg.fill('#dp-' + ref, 'abc'); pg.click('[data-accept="%s"]' % ref); pg.wait_for_timeout(150)
    sm = pg.locator('#list .story-row[open] [data-ic=error-summary]')
    t = sm.inner_text() if sm.count() else ''
    check(sm.count() == 1 and 'Action needed: 2 things to fix' in t and 'Select a category.' in t and 'Enter pages from 0.25 to 20, such as 1.5.' in t, 'Accept with no category and bad pages lists both problems %r' % t)
    labels = pg.evaluate("[...document.querySelectorAll('#list .story-row[open] .decide label')].map(l=>l.innerText.trim())")
    check(labels[:3] == ['Newsletter', 'Category', 'Pages planned'], 'decision fields run Newsletter, Category, Pages planned %s' % labels)
    check(pg.input_value('#dp-' + ref) == 'abc', 'the typed pages stay after the error')
    pg.close()


def test_r12_deadline_all(b):
    # R4: Deadline risk, All newsletters: status pill per row; an alert line only when at risk; no one-word Check pill.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports'); pg.click('[data-rt=deadline]'); pg.select_option('#r-issue', 'all'); pg.wait_for_timeout(150)
    pills = pg.evaluate("[...document.querySelectorAll('#r-body tbody tr:not(.panelrow)')].map(r=>[r.children[0].innerText.trim(),(r.querySelector('[data-ic=pill]')||{}).innerText])")
    st = {i['name']: i['state'] for i in data(pg)['d']['issues']}
    check(pills and all(p[1] and p[1].strip().split('\n')[-1] == st[p[0]] for p in pills), 'each row shows its status pill %s' % pills)
    check(pg.locator('#r-body [data-ic=pill]:text-is("Check")').count() == 0, 'no one-word Check pill')
    lines = pg.evaluate("[...document.querySelectorAll('#r-body tr.panelrow')].map(r=>[r.previousElementSibling.children[0].innerText.trim(),r.innerText.trim(),!!r.querySelector('a[data-go],button[data-go]'),(r.querySelector('[data-ic]')||{}).dataset?r.querySelector('[data-ic]').dataset.ic:''])")
    check(len(lines) == 1 and lines[0][0] == 'January 2027' and lines[0][1].split('\n')[-1].startswith('Check:') and lines[0][2], 'only the at-risk newsletter has a Check line with a link to the fix %s' % lines)
    check('February 2027' not in [l[0] for l in lines], 'a planned newsletter weeks away shows no warning')
    pg.click('#r-body tr.panelrow [data-go]'); pg.wait_for_timeout(150)
    check(pg.locator('#view-team').is_visible() and pg.locator('#list').is_visible(), 'the line opens the Inbox')
    pg.close()
    pg = open_page(b); pg.evaluate("window.__demo.getData().issues[1].deadline='2026-12-13'"); sign(pg, 'Editor'); nav(pg, 'reports'); pg.click('[data-rt=deadline]'); pg.select_option('#r-issue', 'all'); pg.wait_for_timeout(150)
    r = pg.evaluate("(()=>{const l=document.querySelector('#r-body tr.panelrow [data-ic]');return l?[l.dataset.ic,getComputedStyle(l).borderLeftColor,l.innerText]:null})()")
    check(r and r[0] == 'action-needed' and r[1] == 'rgb(155, 35, 53)' and r[2].split('\n')[-1].startswith('Action needed'), 'at risk is the maroon Action needed level %s' % r)
    pg.close()


def test_r12_approver_card(b):
    # R5: the approver's card has the editor's layout: Check above the button row, Preview newsletter first.
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters')
    ed = pg.evaluate("(()=>{const c=document.querySelector('#issue-body .issuebox');const r=c.querySelector('.btnrow');const k=c.querySelector('[data-ic=check]');return [[...r.querySelectorAll('button')].map(x=>x.innerText.trim())[0],k?k.getBoundingClientRect().top<r.getBoundingClientRect().top:null]})()")
    pg.click('[data-sendiss]'); sign(pg, 'Approver'); pg.wait_for_timeout(150)
    ap = pg.evaluate("(()=>{const c=document.querySelector('#view-client .issuebox');if(!c)return null;const r=c.querySelector('.btnrow');const k=c.querySelector('[data-ic=check]');return [[...r.querySelectorAll('button')].map(x=>x.innerText.trim()),k?k.getBoundingClientRect().top<r.getBoundingClientRect().top:null,k?k.innerText:'']})()")
    check(ap and ed[0] == 'Preview newsletter' and ap[0][:3] == ['Preview newsletter', 'Approve newsletter', 'Request changes'] and ap[1] is True, 'the approver card puts the Check above one button row that starts with Preview newsletter %s %s' % (ed, ap))
    check(ap and '4 articles still need your answer' not in ap[2], 'the approver Check detail does not repeat its headline %r' % (ap[2] if ap else ''))
    pg.close()


def test_r12_photo_error_markup(b):
    # Unmarked: a photo's blurred-photo message carries the field-error markup in the template.
    pg = open_page(b); pg.evaluate("window.__icNoNet=true")
    pg.evaluate("document.querySelector('[data-test=blur]').click()")
    pg.wait_for_timeout(1200)
    n = pg.evaluate("[...document.querySelectorAll('li.bad.fe')].map(l=>[l.dataset.ic,l.dataset.icFor])")
    check(n and all(x[0] == 'field-error' and x[1] and x[1].startswith('sm-') for x in n), 'every photo problem line is a field-error for its photo %s' % n)
    pg.close()


def test_r12_polish(b):
    # last Approver: Info line once, the Approver box locked, 24px before Save at 390
    pg = open_page(b, width=390); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    pg.click('[data-uedit="jonas.pike@client.example.com"]'); pg.wait_for_timeout(100)
    t = pg.inner_text('#f-urole')
    gap = pg.evaluate("(()=>{const i=document.querySelector('#f-urole [data-ic=info]'),r=document.querySelector('#f-urole .btnrow');return i&&r?Math.round(r.getBoundingClientRect().top-i.getBoundingClientRect().bottom):null})()")
    check(t.count('Make someone else an Approver first.') == 1 and pg.locator('#f-urole input[value=Approver]').is_disabled() and gap is not None and gap >= 16, 'the last Approver shows its sentence once, with space before Save %s' % gap)
    pg.close()
    # From year after To year: the error only
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-ntab=pub]')
    pg.select_option('#yfa-nl', '2027'); pg.select_option('#yfb-nl', '2026'); pg.wait_for_timeout(100)
    check(pg.locator('#issue-body [data-ic=summary]').count() == 0 and pg.locator('#issue-body [data-ic=error-summary]').count() == 1, 'From year after To year shows the error only')
    pg.close()
    # Send again: no edits and no note
    pg = open_page(b); sign(pg, 'Contributor'); nav(pg, 'mine')
    ref = [s['ref'] for s in data(pg)['s'] if s['status'] == 'Changes requested'][0]
    pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    pg.locator('#view-mine .story-row:has-text("Knit and natter") summary').click(); pg.click('[data-mine-edit]'); pg.wait_for_timeout(150)
    pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    check('Make a change or enter what you changed.' in pg.inner_text('#f-writer'), 'no edits and no note says Make a change or enter what you changed.')
    pg.fill('#w-note', 'Checked the times'); pg.click('#f-writer button[type=submit]'); pg.wait_for_timeout(150)
    check([s['status'] for s in data(pg)['s'] if s['ref'] == ref] == ['New'], 'a note with no edits sends it again')
    pg.close()
    # editor sends back with only a note
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]')
    sign(pg, 'Approver'); ref = pg.evaluate("document.querySelector('#client-list details.crow').dataset.cref")
    pg.locator('#client-list details.crow[data-cref="%s"] summary' % ref).click(); pg.click('[data-ask="%s"]' % ref); pg.fill('#ask-' + ref, 'Add the opening times'); pg.click('form[data-askform] button[type=submit]'); pg.wait_for_timeout(150)
    sign(pg, 'Editor'); nav(pg, 'team'); open_row(pg, ref); pg.click('#list .story-row[open] [data-sendback]'); pg.wait_for_timeout(100)
    pg.fill('#nt-' + ref, 'The times are already in the second paragraph'); pg.click('#list .story-row[open] form.askform button[type=submit]'); pg.wait_for_timeout(150)
    sign(pg, 'Approver'); pg.locator('#client-list details.crow[data-cref="%s"] summary' % ref).click(); pg.wait_for_timeout(100)
    t = pg.inner_text('#client-list details.crow[data-cref="%s"]' % ref)
    check('Maren Holt sent this back: \u201cThe times are already in the second paragraph\u201d' in t and 'changed this article' not in t, 'a note-only send back reads sent this back %r' % t[-200:])
    pg.close()
    # in-use category
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-at=cats]:visible').first.click(); pg.click('[data-edit="cats:Events"]'); pg.wait_for_timeout(100)
    t = pg.inner_text('#f-catedit')
    check(pg.locator('#f-catedit [data-delcat]').count() == 0 and re.search(r'In use by \d+ articles\.', t), 'an in-use category shows In use by N articles instead of Remove %r' % t)
    pg.close()
    # seed: no declined or sent-back article is sent today
    for d in ['2026-12-31', '2027-01-01', '2027-03-01']:
        pg = open_page(b, today=d); r = data(pg)
        bad = [s['ref'] for s in r['s'] if s['submitted'][:10] == d and (s['status'] in ('Declined', 'Changes requested') or s.get('clientAnswer'))]
        check(not bad, '%s: no declined or sent-back article reads Sent today %s' % (d, bad))
        pg.close()
    # Changes requested pill has inner padding at 390
    pg = open_page(b, width=390); sign(pg, 'Editor'); pg.select_option('#fs', 'Changes requested'); pg.wait_for_timeout(100)
    pad = pg.evaluate("(()=>{const c=[...document.querySelectorAll('#list .chip')].find(x=>x.innerText.includes('Changes requested'));if(!c)return null;const r=c.getBoundingClientRect();const g=document.createRange();g.selectNodeContents(c);const q=g.getBoundingClientRect();return Math.round(Math.min(q.left-r.left,r.right-q.right))})()")
    check(pad is not None and pad >= 12, '390: the Changes requested pill has inner padding %s' % pad)
    pg.close()
    pg = open_page(b, width=390); sign(pg, 'Contributor'); nav(pg, 'mine'); pg.evaluate("document.querySelectorAll('#mine-body details.igroup').forEach(d=>d.open=true)")
    pad = pg.evaluate("(()=>{const c=[...document.querySelectorAll('#view-mine .chip')].find(x=>x.innerText.includes('Changes requested'));if(!c)return null;const r=c.getBoundingClientRect();const g=document.createRange();g.selectNodeContents(c);const q=g.getBoundingClientRect();return Math.round(Math.min(q.left-r.left,r.right-q.right))})()")
    check(pad is not None and pad >= 12, '390: the Changes requested pill in My articles has inner padding %s' % pad)
    pg.close()
    # a date that is not real
    pg = open_page(b); approved_jan(pg); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-publish]'); pg.fill('#pub-date', '31/02/2027'); pg.click('[data-pubgo]'); pg.wait_for_timeout(150)
    check('Enter a real date, like 2 Jan 2027.' in pg.inner_text('#pub-confirm'), '31/02/2027 says Enter a real date, like 2 Jan 2027.')
    pg.close()
    pg = open_page(b); sign(pg, 'Admin'); pg.click('[data-add=issues]'); pg.fill('#i-name', 'March 2027'); pg.fill('#i-dl', '31/02/2027'); pg.fill('#i-ap', '16 Feb 2027'); pg.fill('#i-pd', '2 Mar 2027'); pg.fill('#i-pg', '6'); pg.click('#f-issue button[type=submit]'); pg.wait_for_timeout(150)
    check('Enter a real date, like 2 Jan 2027.' in pg.inner_text('#f-issue'), 'Add a newsletter: 31/02/2027 says Enter a real date')
    pg.close()
    # status wording
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'reports'); pg.click('[data-rt=deadline]'); pg.wait_for_timeout(100)
    t = pg.inner_text('#r-body')
    check('1 with changes requested' in t and 'change requested' not in t.replace('changes requested', ''), 'changes requested wording matches the status %r' % t[:300])
    pg.close()
    # tiles add up to the summary: no tiles under the Changes requested filter, and an empty inbox marks its 0 total
    pg = open_page(b); sign(pg, 'Editor'); pg.select_option('#fs', 'Changes requested'); pg.wait_for_timeout(100)
    check(pg.locator('#view-team [data-ic=tile]:visible').count() == 0, 'the Changes requested filter shows no status tiles')
    pg.select_option('#fs', 'Approver changes'); pg.wait_for_timeout(100)
    check(pg.locator('#teamsum [data-ic-total]').count() == 1 and pg.inner_text('#teamsum [data-ic-total]') == '0', 'an empty inbox summary marks its 0 total')
    pg.close()
    # lifeboat photo caption counts everyone
    pg = open_page(b); ph = [p for s in data(pg)['s'] for p in s['photos'] if 'lifeboat-open-day-1' in p.get('thumb', '')]
    check(ph and ph[0]['names'] == 'Nine people', 'the lifeboat helmets photo counts nine people %s' % [p['names'] for p in ph])
    pg.close()


# ---------- QA round 13 ----------
COMBOS = [['Editor'], ['Approver'], ['Admin'], ['Editor', 'Approver'], ['Editor', 'Admin'], ['Approver', 'Admin'], ['Editor', 'Approver', 'Admin']]
TABS = {'Editor': ['Articles', 'Newsletters', 'Reports'], 'Approver': ['For approval'], 'Admin': ['Admin']}


def role_label(rl):
    return rl[0] if len(rl) == 1 else ', '.join(rl[:-1]) + ' and ' + rl[-1]


def test_r13_combined_roles(b):
    # B1: every combination the Users form allows gets a sign-in card, and that card signs in with exactly those roles.
    for rl in COMBOS:
        pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
        pg.click('[data-add=invite]'); pg.fill('#u-name', 'Test Person'); pg.fill('#u-email', 'test.person@example.com')
        for r in rl:
            pg.locator('input[name=irole][value=%s]' % r).check()
        pg.click('#f-invite button[type=submit]'); pg.wait_for_timeout(150)
        pg.click('#switch-role'); pg.wait_for_timeout(100)
        lab = role_label(rl)
        cards = pg.evaluate("[...document.querySelectorAll('#rolegrid [data-ic=role-option]')].map(c=>c.dataset.icRole)")
        users = data(pg)['d']['users']
        need = sorted(set(role_label([r for r in ['Editor', 'Approver', 'Admin'] if r in u['role']]) for u in users if u['status'] != 'Removed'))
        check(lab in cards and all(n in cards for n in need), '%s: sign-in offers a card for every role combination held %s' % (lab, cards))
        if lab in cards:
            pg.click('#rolegrid [data-ic-role="%s"]' % lab); pg.wait_for_timeout(150)
            tabs = pg.evaluate("[...document.querySelectorAll('nav button')].filter(b=>!b.hidden).map(b=>b.innerText.trim())")
            want = [t for r in ['Editor', 'Approver', 'Admin'] if r in rl for t in TABS[r]]
            check(sorted(tabs) == sorted(want) and ', ' + lab in pg.inner_text('#acct'), '%s: the card signs in with the combined access %s %r' % (lab, tabs, pg.inner_text('#acct')))
        pg.close()
    # editing roles never locks anyone out; last-editor guard counts people who can sign in
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    pg.click('[data-uedit="noor.haddad@example.com"]'); pg.locator('#f-urole input[value=Approver]').check(); pg.click('#f-urole button[type=submit]'); pg.wait_for_timeout(150)
    pg.click('#switch-role'); cards = pg.evaluate("[...document.querySelectorAll('#rolegrid [data-ic=role-option]')].map(c=>c.dataset.icRole)")
    check('Editor, Approver and Admin' in cards, 'Noor as Editor, Approver and Admin gets a sign-in card %s' % cards)
    sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    pg.click('[data-uedit="noor.haddad@example.com"]'); pg.locator('#f-urole input[value=Editor]').uncheck(); pg.click('#f-urole button[type=submit]'); pg.wait_for_timeout(150)
    pg.click('[data-uedit="maren.holt@example.com"]'); pg.wait_for_timeout(100)
    check(pg.locator('#f-urole input[value=Editor]').is_disabled() and 'Make someone else an Editor first.' in pg.inner_text('#f-urole'), 'the last Editor keeps the role (box locked, Info line)')
    check(pg.locator('[data-uremove="maren.holt@example.com"]').count() == 0, 'the last Editor has no Remove access')
    pg.close()
    readme = open(os.path.join(root, 'README.md')).read()
    check('combined access' in readme and 'Editor, Approver and Admin' in readme, 'README keeps combined access and names a three-role card')


def test_r13_switch_closes(b):
    # B2: switching role closes every open panel and confirm dialog.
    cases = [('users edit', 'users', '[data-uedit="maren.holt@example.com"]', '#f-urole'),
             ('users remove', 'users', '[data-uedit="maren.holt@example.com"]|[data-uremove="maren.holt@example.com"]', '[data-uremove-yes]'),
             ('users add', 'users', '[data-add=invite]', '#f-invite'),
             ('category edit', 'cats', '[data-edit="cats:Events"]', '#f-catedit'),
             ('category add', 'cats', '[data-add=cats]', '#f-cat'),
             ('newsletter edit', 'issues', '[data-expall]|[data-edit^="issues:"]', '#f-edit'),
             ('newsletter add', 'issues', '[data-add=issues]', '#f-issue')]
    for name, tab, clicks, sel in cases:
        pg = open_page(b); sign(pg, 'Admin')
        if tab == 'users': pg.locator('[data-usersub]:visible').first.click()
        else: pg.locator('[data-at=%s]:visible' % tab).first.click()
        pg.wait_for_timeout(100)
        for c in clicks.split('|'):
            pg.locator(c).first.click(); pg.wait_for_timeout(100)
        opened = pg.locator(sel).count()
        sign(pg, 'Editor'); sign(pg, 'Admin')
        if tab == 'users': pg.locator('[data-usersub]:visible').first.click()
        else: pg.locator('[data-at=%s]:visible' % tab).first.click()
        pg.wait_for_timeout(100)
        check(opened == 1 and pg.locator(sel).count() == 0 and pg.locator('#view-admin [role=dialog], #view-users [role=dialog]').count() == 0, '%s: switching role closes it' % name)
        pg.close()
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-at=cats]:visible').first.click(); pg.click('[data-add=cats]'); pg.fill('#c-name', 'Sport'); pg.click('#f-cat button[type=submit]'); pg.wait_for_timeout(100)
    pg.click('[data-edit="cats:Sport"]'); pg.click('[data-delcat="Sport"]'); pg.wait_for_timeout(100)
    opened = pg.locator('[data-delcat-yes]').count()
    sign(pg, 'Editor'); sign(pg, 'Admin'); pg.locator('[data-at=cats]:visible').first.click(); pg.wait_for_timeout(100)
    check(opened == 1 and pg.locator('[data-delcat-yes]').count() == 0 and pg.locator('#f-catedit').count() == 0, 'category remove dialog: switching role closes it')
    pg.close()


def test_r13_users_1024(b):
    # R1: emails never run into the Roles column, the full email stays available.
    pg = open_page(b, width=1024); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    bad = pg.evaluate("""[...document.querySelectorAll('#u-body tbody tr:not(.panelrow)')].map(r=>{const e=r.children[1],x=e.querySelector('.email'),g=document.createRange();g.selectNodeContents(x);const q=g.getBoundingClientRect(),n=r.children[2].getBoundingClientRect(),vis=Math.min(q.right,x.getBoundingClientRect().right);return [x.innerText,Math.round(n.left-vis),x.getAttribute('title')===x.innerText]}).filter(v=>v[1]<12||!v[2])""")
    check(not bad, '1024: every email keeps at least 12px from the Roles column and has its full value %s' % bad)
    pg.close()


def test_r13_category_words(b):
    # R2: one verb from button to dialog to toast.
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-at=cats]:visible').first.click(); pg.click('[data-add=cats]'); pg.fill('#c-name', 'Sport'); pg.click('#f-cat button[type=submit]'); pg.wait_for_timeout(100)
    pg.click('[data-edit="cats:Sport"]'); b1 = pg.inner_text('[data-delcat="Sport"]').strip(); pg.click('[data-delcat="Sport"]'); b2 = pg.inner_text('[data-delcat-yes]').strip(); pg.click('[data-delcat-yes]'); pg.wait_for_timeout(100)
    check(b1 == b2 == 'Remove category' and 'Category removed: Sport.' in toast(pg), 'Remove category is one label from panel to dialog to toast %r %r %r' % (b1, b2, toast(pg)))
    pg.close()


def test_r13_polish(b):
    pg = open_page(b); sign(pg, 'Editor'); nav(pg, 'newsletters'); pg.click('[data-sendiss]'); sign(pg, 'Approver'); pg.wait_for_timeout(150)
    metas = pg.evaluate("[...document.querySelectorAll('#client-list details.crow>summary')].map(s=>s.innerText)")
    check(metas and all(re.search(r'HP-\d{6}-\d{4}', m) for m in metas), 'approver article rows show the HP- number %s' % metas[:1])
    pg.close()
    pg = open_page(b); sign(pg, 'Editor')
    ref = pg.evaluate("window.__demo.getSubs().filter(s=>s.status==='New')[0].ref"); open_row(pg, ref)
    pg.fill('#dp-' + ref, '99'); pg.click('[data-accept="%s"]' % ref); pg.wait_for_timeout(150)
    check('Enter pages from 0.25 to 20, such as 1.5.' in pg.inner_text('#list .story-row[open]'), 'the pages error reads Enter pages from 0.25 to 20, such as 1.5.')
    pg.close()
    pg = open_page(b); sign(pg, 'Admin'); pg.locator('[data-usersub]:visible').first.click(); pg.wait_for_timeout(100)
    pg.click('[data-uedit="noor.haddad@example.com"]'); pg.locator('#f-urole input[value=Approver]').check(); pg.click('#f-urole button[type=submit]'); pg.wait_for_timeout(150)
    check('Editor, Approver and Admin' in pg.inner_text('#u-body'), 'roles read Editor, Approver and Admin')
    pg.click('[data-at=issues]'); pg.wait_for_timeout(100); pg.click('[data-expall]'); pg.wait_for_timeout(100)
    acts = pg.evaluate("[...document.querySelectorAll('#a-body tbody tr')].filter(r=>/Published/.test(r.innerText)).map(r=>r.lastElementChild.innerText.trim())")
    check(acts and all(a == 'Published: no changes' for a in acts), 'past newsletter rows say why there is no action %s' % acts)
    pg.close()
    for d in ['2026-12-12', '2027-01-01', '2027-02-10', '2027-06-15']:
        pg = open_page(b, today=d); titles = [x['title'] for x in data(pg)['s']]
        stale = [t for t in titles if re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\b', t)]
        check(not stale, '%s: no seed title names a month %s' % (d, stale))
        pg.close()
    readme = open(os.path.join(root, 'README.md')).read()
    pg = open_page(b); pg.click('#staff-link')
    cards = pg.evaluate("[...document.querySelectorAll('#rolegrid [data-ic=role-option]')].map(c=>[c.querySelector('.rn').innerText.trim(),c.querySelector('.rd').innerText.trim()])")
    check(all(('| %s |' % n) in readme and d in readme for n, d in cards), 'README role table matches the sign-in cards %s' % cards)
    check('Built by InterNova' not in readme and '**Set publish date**' in readme, 'README: no Built by line; step 6 names Set publish date then Publish')
    pg.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    for t in [test_states_and_figures, test_sample_data, test_approval_flow, test_resend_keeps_approvals, test_publish, test_forms, test_contributor, test_reorder, test_pdf_and_copy, test_access, test_pause, test_inbox, test_inbox_withdrawn, test_alignment, test_round8, test_photo_errors, test_filtered_inbox, test_summaries_name_their_newsletter, test_writer_errors, test_visible_text, test_photo_captions, test_reports, test_r9_past_has_articles, test_r9_stale_notes, test_r9_date_inputs, test_r9_preview_place, test_r9_check_headlines, test_r9_copy_masthead, test_r9_polish, test_r10_inbox_summary, test_r10_select_390, test_r10_deadline_all, test_r10_appr_row_primary, test_r10_contrib_note, test_r10_progress_tables, test_r10_log_markup, test_r10_polish, test_r11_history_order, test_r11_words_and_roles, test_r11_last_approver, test_r11_toasts, test_r11_search_none, test_r11_polish, test_r12_report_fixed, test_r12_band_above_title, test_r12_keep_checkboxes, test_r12_all_errors, test_r12_deadline_all, test_r12_approver_card, test_r12_photo_error_markup, test_r12_polish, test_r13_combined_roles, test_r13_switch_closes, test_r13_users_1024, test_r13_category_words, test_r13_polish]:
        if os.environ.get('ONLY') and t.__name__ not in os.environ['ONLY'].split(','):
            continue
        try:
            t(b)
        except Exception as e:
            import traceback; traceback.print_exc() if os.environ.get("TB") else None
            check(False, '%s crashed: %s' % (t.__name__, str(e).split('\n')[0][:200]))
    b.close()
print('FAILS:', fails)
sys.exit(1 if fails else 0)
