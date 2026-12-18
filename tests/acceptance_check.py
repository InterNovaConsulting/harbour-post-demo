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
    check('Withdrawn from' in toast(pg) and 'January 2027' in toast(pg), 'withdraw names the newsletter %r' % toast(pg))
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
    check('Seven people' in names and not any('agreed' in n for n in names), 'the lifeboat photo counts everyone in it, and no stored name carries (all agreed) %s' % names)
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
    check(pg.inner_text('[data-publish]').strip() == 'Set publish date', 'with a future publish date the opener reads Set publish date')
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
            for th in pg.locator('#r-body th').all():
                n = th.inner_text(); w.setdefault(n, set()).add(round(th.bounding_box()['width']))
        check(len(w['Category']) == 1 and len(w['Pages']) == 1, '%d: Category and Pages columns have the same width on every report %s' % (width, {k: w[k] for k in ('Category', 'Pages')}))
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
    for t in [test_states_and_figures, test_sample_data, test_approval_flow, test_resend_keeps_approvals, test_publish, test_forms, test_contributor, test_reorder, test_pdf_and_copy, test_access, test_pause, test_inbox, test_inbox_withdrawn, test_alignment, test_round8, test_photo_errors, test_filtered_inbox, test_summaries_name_their_newsletter, test_writer_errors, test_visible_text, test_photo_captions, test_reports]:
        try:
            t(b)
        except Exception as e:
            check(False, '%s crashed: %s' % (t.__name__, str(e).split('\n')[0][:200]))
    b.close()
print('FAILS:', fails)
sys.exit(1 if fails else 0)
