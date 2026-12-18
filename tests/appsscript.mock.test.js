// Runs src/Checks.gs and src/Code.gs against mock Google services. Run: node tests/appsscript.mock.test.js
const fs = require('fs'), vm = require('vm'), assert = require('assert'), path = require('path');
let pass = 0, fail = 0;
function t(n, f) { try { f(); pass++; console.log('PASS ' + n); } catch (e) { fail++; console.log('FAIL ' + n + '\n   ' + e.message); } }

function world(email) {
  const tabs = {}, props = {}, folders = [], locks = { held: 0, max: 0 };
  const mkSheet = (name) => { const rows = []; return { name, rows, appendRow: r => rows.push(r.slice()), getDataRange: () => ({ getValues: () => rows.map(r => r.slice()) }),
    setName() {}, setFrozenRows() {}, getRange: (r, c, nr, nc) => ({ setValue: v => { rows[r - 1][c - 1] = v; }, setValues: vs => { vs.forEach((vr, i) => vr.forEach((v, j) => { rows[r - 1 + i][c - 1 + j] = v; })); } }) }; };
  const book = { id: 'sheet1', getId: () => 'sheet1', getUrl: () => 'u', getActiveSheet: () => { const s = mkSheet('x'); tabs.first = s; return s; }, insertSheet: n => (tabs[n] = mkSheet(n)),
    getSheetByName: n => (n === 'Submissions' ? tabs.first : tabs[n]) };
  const ctx = {
    console, JSON, Math, Date, Error, Object, Array, String, Number, Uint8Array,
    SpreadsheetApp: { create: () => book, openById: () => book },
    DriveApp: { createFolder: n => ({ getId: () => 'root', getUrl: () => 'url-root', createFolder: nn => { const f = { name: nn, files: [], getUrl: () => 'url-' + nn, createFile(b) { f.files.push(b); } }; folders.push(f); return f; } }), getFolderById: () => ({ createFolder: nn => { const f = { name: nn, files: [], getUrl: () => 'url-' + nn, createFile(b) { f.files.push(b); } }; folders.push(f); return f; } }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: k => props[k], setProperty: (k, v) => { props[k] = v; } }) },
    LockService: { getScriptLock: () => ({ waitLock() { locks.held++; locks.max = Math.max(locks.max, locks.held); }, releaseLock() { locks.held--; } }) },
    Session: { getActiveUser: () => ({ getEmail: () => email.value }) },
    Utilities: { formatDate: (d, z, p) => '14 Dec 2026', base64Decode: s => Buffer.from(s, 'base64'), newBlob: (d, m, n) => ({ d, m, n }) },
    HtmlService: { createHtmlOutput: s => ({ text: s }), createTemplateFromFile: f => ({ f, evaluate() { return { setTitle() { return { addMetaTag() { return { page: f }; } }; } }; } }) }
  };
  vm.createContext(ctx);
  ['Checks.gs', 'Code.gs'].forEach(f => vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'src', f), 'utf8'), ctx, { filename: f }));
  ctx.setup();
  return { ctx, tabs, folders, props, locks };
}

const goodPayload = (over) => Object.assign({ token: 'token-12345678', name: 'Ann Lee', email: 'ann@example.com', title: 'Pier lights', story: Array(50).fill('word').join(' '), namesReread: true,
  photos: [{ name: 'a.jpg', mime: 'image/jpeg', size: 1000, width: 1600, height: 1000, sharpness: 300, caption: 'Lights', credit: 'Ann Lee', people: 'agreed', names: 'Ann Lee', data: Buffer.from('x').toString('base64') }] }, over || {});

const email = { value: 'maren.holt@example.com' };
const W = world(email), C = W.ctx;
['Maren Holt|maren.holt@example.com|Editor|Active', 'Jonas Pike|editor@client.example.com|Approver|Active', 'Priya Nair|priya.nair@example.com|Editor|Removed'].forEach(r => W.tabs.Users.rows.push(r.split('|').concat([''])));
// settings rows written by setup
t('setup: makes three tabs, settings rows and a root folder', () => { assert(W.tabs.Log && W.tabs.Settings && W.tabs.first); assert(W.tabs.Settings.rows.length > 8); assert.strictEqual(W.props.ROOT_FOLDER_ID, 'root'); });
t('submit: good article saves a row, a log line and one folder with the photo', () => {
  const r = C.submitStory(goodPayload()); assert(r.ok); assert(/^HP-\d{6}-0001$/.test(r.ref));
  assert.strictEqual(W.tabs.first.rows.length, 2); assert.strictEqual(W.tabs.Log.rows.length, 2); assert.strictEqual(W.folders.length, 1); assert.strictEqual(W.folders[0].files.length, 1);
});
t('submit: same token twice does not save twice (double click)', () => {
  const r = C.submitStory(goodPayload()); assert(r.ok && r.duplicate); assert.strictEqual(W.tabs.first.rows.length, 2); assert.strictEqual(W.folders.length, 1);
});
t('submit: server re-checks and refuses a bad article', () => {
  const r = C.submitStory(goodPayload({ token: 'token-aaaaaaaa', story: 'short' })); assert(!r.ok && r.errors.length); assert.strictEqual(W.tabs.first.rows.length, 2);
});
t('submit: a blurry photo is refused, with or without the old "meant to look this way" tick', () => {
  const p = goodPayload({ token: 'token-bbbbbbbb' }); p.photos[0].sharpness = 3;
  assert(!C.submitStory(p).ok); p.photos[0].blurConfirmed = true; assert(!C.submitStory(p).ok); assert.strictEqual(W.tabs.first.rows.length, 2);
});
t('submit: a direct submission with no answer about people, or a consent tick alone, is refused', () => {
  const n = W.tabs.first.rows.length;
  const a = goodPayload({ token: 'token-cccccccc' }); delete a.photos[0].people; a.photos[0].consent = true; const r = C.submitStory(a); assert(!r.ok && r.errors.some(e => e.code === 'people'));
  const b = goodPayload({ token: 'token-dddddddd' }); b.photos[0].people = 'agreed'; b.photos[0].names = ''; assert(!C.submitStory(b).ok);
  assert.strictEqual(W.tabs.first.rows.length, n);
  const c = goodPayload({ token: 'token-eeeeeeee' }); c.photos[0].people = 'none'; c.photos[0].names = ''; assert(C.submitStory(c).ok);
  const row = W.tabs.first.rows[W.tabs.first.rows.length - 1]; assert(/"people":"none"/.test(row[12]) && /No people/.test(row[12]));
});
t('submit: missing token is refused', () => assert(!C.submitStory(goodPayload({ token: '' })).ok));
t('submit: formula text in the title is defused in the sheet', () => {
  const r = C.submitStory(goodPayload({ token: 'token-cccccccc', title: '=HYPERLINK("x")' })); assert(r.ok);
  assert.strictEqual(W.tabs.first.rows[W.tabs.first.rows.length - 1][5][0], "'");
});
t('submit: repeat of an earlier article is noted', () => {
  const r = C.submitStory(goodPayload({ token: 'token-dddddddd', title: 'Pier lights', email: 'other@example.com' })); assert(r.ok && r.repeats.length >= 1);
});
t('submit: closed form refuses', () => {
  W.tabs.Settings.rows.forEach(r => { if (r[0] === 'submissionsOpen') r[1] = 'FALSE'; });
  assert(!C.submitStory(goodPayload({ token: 'token-eeeeeeee' })).ok);
  W.tabs.Settings.rows.forEach(r => { if (r[0] === 'submissionsOpen') r[1] = 'TRUE'; });
});
t('submit: lock is taken and released every time', () => assert.strictEqual(W.locks.held, 0));
t('team: listed team member sees articles with log', () => { const l = C.listForTeam(); assert(l.length >= 4); assert.strictEqual(l[0].log[0].to, 'New'); });
t('team: outsiders and blank emails are refused', () => {
  email.value = 'stranger@example.com'; assert.throws(() => C.listForTeam()); assert.throws(() => C.decide('x', 'review'));
  email.value = ''; assert.throws(() => C.listForTeam()); assert.throws(() => C.listForClient());
  email.value = 'maren.holt@example.com';
});
t('page: doGet blocks team page for outsiders, shows form to all', () => {
  email.value = ''; assert(C.doGet({ parameter: { page: 'team' } }).text); assert.strictEqual(C.doGet({ parameter: {} }).page, 'Form');
  email.value = 'maren.holt@example.com'; assert.strictEqual(C.doGet({ parameter: { page: 'team' } }).page, 'Team');
});
t('page: form page never gets the team or approver email lists', () => { const s = C.publicSettings_ ? C.publicSettings_() : null; assert(s && !('teamEmails' in s) && !('clientEmails' in s)); });
const subRow = ref => W.tabs.first.rows.filter(r => r[0] === ref)[0];
const lastLog = () => W.tabs.Log.rows[W.tabs.Log.rows.length - 1];
t('setup: an Issues tab with December published, January open, February planned', () => { const l = C.listIssues(); assert.deepStrictEqual(l.map(i => i.state), ['Published', 'Open', 'Planned']); assert.strictEqual(l[1].deadline, '2026-12-18'); });
t('decide: a new article goes to review, then is accepted for an issue, and is logged with who', () => {
  const ref = C.listForTeam()[0].ref;
  assert(C.decide(ref, 'review').ok); assert.strictEqual(subRow(ref)[7], 'In review');
  assert(C.decide(ref, 'accept', 'jan-2027', { category: 'Events' }).ok); const r = subRow(ref); assert.strictEqual(r[7], 'Accepted'); assert.strictEqual(r[17], 'jan-2027');
  assert.strictEqual(lastLog()[2], 'maren.holt@example.com'); assert.strictEqual(lastLog()[4], 'Accepted'); assert(/Accepted for January 2027 newsletter/.test(lastLog()[5]));
});
t('edit: only an editor edits, the writer original is kept, the edit is logged, and bad text is refused', () => {
  const ref = C.listForTeam()[0].ref, before = C.listForTeam()[0], body = before.story.replace(/^(\S+)/, 'Edited');
  assert(!C.editStory(ref, before.title, before.story).ok);                       // nothing changed
  assert(!C.editStory(ref, '', body).ok); assert(!C.editStory(ref, 'x'.repeat(81), body).ok); assert(!C.editStory(ref, before.title, 'too short').ok);
  assert(!C.editStory(ref, before.title, Array(700).fill('w').join(' ')).ok);       // over the 600 word limit
  const r = C.editStory(ref, before.title + ' (edited)', body); assert(r.ok, JSON.stringify(r)); assert(/^Saved: title and article text edited by maren\.holt@example\.com, 14 Dec 2026$/.test(r.message));
  const row = subRow(ref); assert.strictEqual(row[5], before.title + ' (edited)'); assert.strictEqual(row[23], before.title); assert.strictEqual(row[24], before.story); assert.strictEqual(row[25], 'maren.holt@example.com');
  assert(/Edited the title and article text/.test(lastLog()[5])); assert.strictEqual(lastLog()[2], 'maren.holt@example.com');
  assert(C.editStory(ref, before.title + ' (edited)', body + ' more').ok); assert.strictEqual(subRow(ref)[24], before.story);   // the first original stays
  const tm = C.listForTeam().filter(x => x.ref === ref)[0]; assert.strictEqual(tm.original.title, before.title);
  email.value = 'editor@client.example.com'; assert.throws(() => C.editStory(ref, 'A title', body));
  email.value = 'ilse.verhoeven@example.com'; assert.throws(() => C.editStory(ref, 'A title', body));
  email.value = 'stranger@example.com'; assert.throws(() => C.editStory(ref, 'A title', body));
  email.value = 'maren.holt@example.com';
});
t('decide: bad actions, a decided article, an unknown issue and an unknown ref are refused', () => {
  const ref = C.listForTeam()[0].ref; assert(!C.decide(ref, 'accept', 'feb-2027', { category: 'Events' }).ok); assert(!C.decide(ref, 'bogus', '').ok); assert(!C.decide('HP-nope', 'review').ok);
  const second = C.listForTeam()[1].ref; assert(!C.decide(second, 'accept', 'nope', { category: 'Events' }).ok); assert(!C.decide(second, 'accept', 'dec-2026', { category: 'Events' }).ok);
});
t('decide: changes and decline need a note, and the note is saved for the writer', () => {
  const list = C.listForTeam(), a = list[1].ref, b = list[2].ref;
  assert(!C.decide(a, 'changes', '  ').ok); assert(C.decide(a, 'changes', 'Please add the date').ok); assert.strictEqual(subRow(a)[7], 'Changes requested'); assert.strictEqual(subRow(a)[21], 'Please add the date');
  assert(!C.decide(b, 'decline', '').ok); assert(C.decide(b, 'decline', 'Ran this last month').ok); assert.strictEqual(subRow(b)[7], 'Declined'); assert.strictEqual(subRow(b)[17], '');
});
t('writer: the private link needs the right token, then the article is back as New with the new text', () => {
  const a = C.listForTeam()[1], words = Array(60).fill('x').join(' ');
  assert(!C.resendStory(a.ref, 'wrong-token', 'New title', words).ok); assert(!C.resendStory(a.ref, a.token, 'New title', 'short').ok);
  assert(C.resendStory(a.ref, a.token, 'New title', words).ok); assert.strictEqual(subRow(a.ref)[7], 'New'); assert.strictEqual(subRow(a.ref)[5], 'New title'); assert.strictEqual(subRow(a.ref)[21], '');
  assert(!C.resendStory(a.ref, a.token, 'Again', words).ok);
});
t('move: an accepted article moves to another open issue and loses its approver answer; locked issues refuse', () => {
  const ref = C.listForTeam()[0].ref; assert(C.decide(ref, 'move', 'feb-2027').ok); assert.strictEqual(subRow(ref)[17], 'feb-2027');
  assert(!C.decide(ref, 'move', 'dec-2026').ok); assert(C.decide(ref, 'move', 'jan-2027').ok);
});
t('category and pages: saved on the row, and bad values refused', () => {
  const ref = C.listForTeam()[0].ref; assert(C.setSectionAndPages(ref, 'Events', 1.4).ok); assert.strictEqual(subRow(ref)[18], 'Events'); assert.strictEqual(subRow(ref)[19], 1.5);
  assert(!C.setSectionAndPages(ref, 'Nonsense', 1).ok); assert(!C.setSectionAndPages(ref, 'Events', 99).ok);
});
t('issue: send needs categories, then the approver approves and the issue is locked', () => {
  const ref = C.listForTeam()[0].ref; C.setSectionAndPages(ref, '', 1); assert(!C.sendIssueForApproval('jan-2027').ok); C.setSectionAndPages(ref, 'Events', 1);
  email.value = 'editor@client.example.com'; assert.throws(() => C.sendIssueForApproval('jan-2027')); assert.throws(() => C.publishIssue('jan-2027'));
  email.value = 'maren.holt@example.com'; assert(C.sendIssueForApproval('jan-2027').ok); assert.strictEqual(C.listIssues()[1].state, 'Waiting for approval');
  const lk = C.editStory(ref, 'Another title', Array(50).fill('v').join(' ')); assert(!lk.ok && /Withdraw from approval/.test(lk.message));
  assert(!C.decide(C.listForTeam()[3].ref, 'accept', 'jan-2027', { category: 'Events' }).ok); assert(!C.sendIssueForApproval('jan-2027').ok); assert(!C.publishIssue('jan-2027').ok);
  email.value = 'editor@client.example.com'; assert(!C.answerIssue('jan-2027', 'change', ' ').ok);
  const blocked = C.answerIssue('jan-2027', 'approved', ''); assert(!blocked.ok && /still needs? your answer/.test(blocked.fix));
  C.listForClient('jan-2027').stories.forEach(x => assert(C.setClientAnswer(x.ref, 'approved', '').ok)); assert(C.answerIssue('jan-2027', 'approved', '').ok); assert.strictEqual(C.listIssues()[1].state, 'Approved');
  email.value = 'maren.holt@example.com'; assert(!C.decide(C.listForTeam()[3].ref, 'accept', 'jan-2027', { category: 'Events' }).ok); assert(!C.decide(ref, 'move', 'feb-2027').ok); assert(!C.setSectionAndPages(ref, 'Events', 2).ok);
  assert(C.publishIssue('jan-2027').ok); const is = C.listIssues()[1]; assert.strictEqual(is.state, 'Published'); assert(/^\d{4}-\d{2}-\d{2}$/.test(is.publishedOn)); assert(!C.publishIssue('jan-2027').ok);
});
t('issue: an approver change goes back to Open with the note, and can be sent again', () => {
  const l = C.listForTeam(), ref = l[3].ref; C.decide(ref, 'accept', 'feb-2027', { category: 'Events' }); C.setSectionAndPages(ref, 'Notices', 1);
  W.tabs.Issues.rows[3][8] = 'Open';
  assert(C.sendIssueForApproval('feb-2027').ok);
  email.value = 'editor@client.example.com'; assert(C.answerIssue('feb-2027', 'change', 'Move the notices first').ok);
  const f = C.listIssues()[2]; assert.strictEqual(f.state, 'Open'); assert.strictEqual(f.issueAnswer.comment, 'Move the notices first');
  email.value = 'maren.holt@example.com'; assert(C.sendIssueForApproval('feb-2027').ok);
});
t('approver: sees one issue, accepted articles only, no email', () => {
  email.value = 'editor@client.example.com'; const c = C.listForClient(); assert.strictEqual(c.issue.id, 'feb-2027'); assert(c.stories.length >= 1); assert(c.stories.every(x => !('email' in x)));
  assert.throws(() => C.decide('x', 'review'));
});
t('approver answer: only the approver answers an article, while its issue is not locked', () => {
  email.value = 'editor@client.example.com'; const ref = C.listForClient().stories[0].ref;
  email.value = 'maren.holt@example.com'; assert.throws(() => C.setClientAnswer(ref, 'approved', ''));
  email.value = ''; assert.throws(() => C.setClientAnswer(ref, 'approved', ''));
  email.value = 'editor@client.example.com';
  assert(!C.setClientAnswer(ref, 'change', '  ').ok);
  assert(C.setClientAnswer(ref, 'change', 'Shorten paragraph two').ok);
  let l = C.listForClient().stories[0]; assert.strictEqual(l.clientAnswer.answer, 'change'); assert.strictEqual(l.clientAnswer.comment, 'Shorten paragraph two');
  assert(C.clearClientAnswer(ref).ok); assert.strictEqual(C.listForClient().stories[0].clientAnswer, null);
  assert(C.setClientAnswer(ref, 'approved', '').ok);
  email.value = 'maren.holt@example.com'; const t0 = C.listForTeam().filter(s => s.ref === ref)[0];
  assert.strictEqual(t0.clientAnswer.answer, 'approved'); assert(t0.log.some(x => /Approver approved/.test(x.note)));
  email.value = 'editor@client.example.com'; C.answerIssue('feb-2027', 'approved', ''); assert(!C.setClientAnswer(ref, 'change', 'too late').ok);
});
t('access: Setup makes a Users tab with a first admin', () => { assert(W.tabs.Users.rows[0].includes('Role')); assert.strictEqual(W.tabs.Users.rows[1][2], 'Admin'); });
t('access: each role is checked on every call, from the Users tab', () => {
  email.value = 'maren.holt@example.com'; assert(C.listForTeam().length >= 4); assert.throws(() => C.listForClient()); assert.throws(() => C.listUsers());
  email.value = 'editor@client.example.com'; assert(C.listForClient()); assert.throws(() => C.listForTeam()); assert.throws(() => C.listUsers()); assert.throws(() => C.decide('x', 'review'));
  email.value = 'ilse.verhoeven@example.com'; assert(C.listUsers().length === 4); assert.throws(() => C.listForTeam()); assert.throws(() => C.listForClient()); assert.throws(() => C.setClientAnswer('x', 'approved', ''));
});
t('access: a removed user, an unknown email and a blank email are locked out', () => {
  ['priya.nair@example.com', 'stranger@example.com', ''].forEach(e => { email.value = e; assert.throws(() => C.listForTeam(), e); assert.throws(() => C.listForClient(), e); assert.throws(() => C.listUsers(), e); assert.throws(() => C.setStatus('x', 'New'), e); });
  assert.strictEqual(C.doGet({ parameter: { page: 'team' } }).text.includes("don't have access"), true);
});
t('access: the form stays open to everyone with no sign-in', () => { email.value = ''; assert.strictEqual(C.doGet({ parameter: {} }).page, 'Form'); });
t('access: admin invites, changes role and removes, and the changes take effect at once', () => {
  email.value = 'ilse.verhoeven@example.com';
  assert(!C.inviteUser({ name: '', email: 'bad', role: 'Boss' }).ok);
  assert(C.inviteUser({ name: 'Tess Orr', email: 'tess.orr@example.com', role: 'Editor' }).ok);
  email.value = 'tess.orr@example.com'; assert(C.listForTeam());
  email.value = 'ilse.verhoeven@example.com'; assert(C.setUserRole('tess.orr@example.com', 'Approver').ok);
  email.value = 'tess.orr@example.com'; assert.throws(() => C.listForTeam()); assert(C.listForClient());
  email.value = 'ilse.verhoeven@example.com'; assert(C.setUserRole('tess.orr@example.com', ['Admin', 'Editor']).ok);
  email.value = 'tess.orr@example.com'; assert(C.listForTeam()); assert(C.listUsers()); assert.throws(() => C.listForClient());
  email.value = 'ilse.verhoeven@example.com'; assert(C.removeUser('tess.orr@example.com').ok);
  email.value = 'tess.orr@example.com'; assert.throws(() => C.listForClient());
  email.value = 'ilse.verhoeven@example.com'; assert(!C.removeUser('ilse.verhoeven@example.com').ok); assert(!C.setUserRole('ilse.verhoeven@example.com', 'Editor').ok);
});
console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
