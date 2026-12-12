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
    Utilities: { base64Decode: s => Buffer.from(s, 'base64'), newBlob: (d, m, n) => ({ d, m, n }) },
    HtmlService: { createHtmlOutput: s => ({ text: s }), createTemplateFromFile: f => ({ f, evaluate() { return { setTitle() { return { addMetaTag() { return { page: f }; } }; } }; } }) }
  };
  vm.createContext(ctx);
  ['Checks.gs', 'Code.gs'].forEach(f => vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'src', f), 'utf8'), ctx, { filename: f }));
  ctx.setup();
  return { ctx, tabs, folders, props, locks };
}

const goodPayload = (over) => Object.assign({ token: 'token-12345678', name: 'Ann Lee', email: 'ann@example.com', title: 'Pier lights', story: Array(50).fill('word').join(' '), namesReread: true,
  photos: [{ name: 'a.jpg', mime: 'image/jpeg', size: 1000, width: 1600, height: 1000, sharpness: 300, caption: 'Lights', credit: 'Ann Lee', consent: true, names: 'Ann Lee', data: Buffer.from('x').toString('base64') }] }, over || {});

const email = { value: 'sam.calder@example.com' };
const W = world(email), C = W.ctx;
// settings rows written by setup
t('setup: makes three tabs, settings rows and a root folder', () => { assert(W.tabs.Log && W.tabs.Settings && W.tabs.first); assert(W.tabs.Settings.rows.length > 8); assert.strictEqual(W.props.ROOT_FOLDER_ID, 'root'); });
t('submit: good story saves a row, a log line and one folder with the photo', () => {
  const r = C.submitStory(goodPayload()); assert(r.ok); assert(/^HP-\d{6}-0001$/.test(r.ref));
  assert.strictEqual(W.tabs.first.rows.length, 2); assert.strictEqual(W.tabs.Log.rows.length, 2); assert.strictEqual(W.folders.length, 1); assert.strictEqual(W.folders[0].files.length, 1);
});
t('submit: same token twice does not save twice (double click)', () => {
  const r = C.submitStory(goodPayload()); assert(r.ok && r.duplicate); assert.strictEqual(W.tabs.first.rows.length, 2); assert.strictEqual(W.folders.length, 1);
});
t('submit: server re-checks and refuses a bad story', () => {
  const r = C.submitStory(goodPayload({ token: 'token-aaaaaaaa', story: 'short' })); assert(!r.ok && r.errors.length); assert.strictEqual(W.tabs.first.rows.length, 2);
});
t('submit: unconfirmed blur is refused, confirmed blur is saved and flagged', () => {
  const p = goodPayload({ token: 'token-bbbbbbbb' }); p.photos[0].sharpness = 3;
  assert(!C.submitStory(p).ok);
  p.photos[0].blurConfirmed = true; const r = C.submitStory(p); assert(r.ok);
  const row = W.tabs.first.rows[W.tabs.first.rows.length - 1]; assert(/soft look/.test(row[9]));
});
t('submit: missing token is refused', () => assert(!C.submitStory(goodPayload({ token: '' })).ok));
t('submit: formula text in the title is defused in the sheet', () => {
  const r = C.submitStory(goodPayload({ token: 'token-cccccccc', title: '=HYPERLINK("x")' })); assert(r.ok);
  assert.strictEqual(W.tabs.first.rows[W.tabs.first.rows.length - 1][5][0], "'");
});
t('submit: repeat of an earlier story is noted', () => {
  const r = C.submitStory(goodPayload({ token: 'token-dddddddd', title: 'Pier lights', email: 'other@example.com' })); assert(r.ok && r.repeats.length >= 1);
});
t('submit: closed form refuses', () => {
  W.tabs.Settings.rows.forEach(r => { if (r[0] === 'submissionsOpen') r[1] = 'FALSE'; });
  assert(!C.submitStory(goodPayload({ token: 'token-eeeeeeee' })).ok);
  W.tabs.Settings.rows.forEach(r => { if (r[0] === 'submissionsOpen') r[1] = 'TRUE'; });
});
t('submit: lock is taken and released every time', () => assert.strictEqual(W.locks.held, 0));
t('team: listed team member sees stories with log', () => { const l = C.listForTeam(); assert(l.length >= 4); assert.strictEqual(l[0].log[0].to, 'New'); });
t('team: outsiders and blank emails are refused', () => {
  email.value = 'stranger@example.com'; assert.throws(() => C.listForTeam()); assert.throws(() => C.setStatus('x', 'Selected'));
  email.value = ''; assert.throws(() => C.listForTeam()); assert.throws(() => C.listForClient());
  email.value = 'sam.calder@example.com';
});
t('page: doGet blocks team page for outsiders, shows form to all', () => {
  email.value = ''; assert(C.doGet({ parameter: { page: 'team' } }).text); assert.strictEqual(C.doGet({ parameter: {} }).page, 'Form');
  email.value = 'sam.calder@example.com'; assert.strictEqual(C.doGet({ parameter: { page: 'team' } }).page, 'Team');
});
t('page: form page never gets the team or client email lists', () => { const s = C.publicSettings_ ? C.publicSettings_() : null; assert(s && !('teamEmails' in s) && !('clientEmails' in s)); });
t('status: change is saved and logged with the signed-in person', () => {
  const ref = C.listForTeam()[0].ref; const r = C.setStatus(ref, 'Selected'); assert(r.ok);
  assert.strictEqual(W.tabs.first.rows[1][7], 'Selected'); const last = W.tabs.Log.rows.pop(); W.tabs.Log.rows.push(last);
  assert.strictEqual(last[2], 'sam.calder@example.com'); assert.strictEqual(last[4], 'Selected');
});
t('status: same status, bad status, unknown ref are refused', () => {
  const ref = C.listForTeam()[0].ref; assert(!C.setStatus(ref, 'Selected').ok); assert(!C.setStatus(ref, 'Bogus').ok); assert(!C.setStatus('HP-nope', 'New').ok);
});
t('client: only Selected, no email field', () => {
  email.value = 'editor@client.example.com'; const l = C.listForClient(); assert.strictEqual(l.length, 1); assert(!('email' in l[0]));
  assert.throws(() => C.setStatus('x', 'New')); // client cannot change status
});

t('client answer: only the client team can answer, and it is stored and logged', () => {
  email.value = 'editor@client.example.com'; const ref = C.listForClient()[0].ref;
  email.value = 'sam.calder@example.com'; assert.throws(() => C.setClientAnswer(ref, 'approved', ''));
  email.value = ''; assert.throws(() => C.setClientAnswer(ref, 'approved', ''));
  email.value = 'editor@client.example.com';
  assert(!C.setClientAnswer(ref, 'change', '  ').ok);
  assert(C.setClientAnswer(ref, 'change', 'Shorten paragraph two').ok);
  let l = C.listForClient()[0]; assert.strictEqual(l.clientAnswer.answer, 'change'); assert.strictEqual(l.clientAnswer.comment, 'Shorten paragraph two');
  assert(C.clearClientAnswer(ref).ok); assert.strictEqual(C.listForClient()[0].clientAnswer, null);
  assert(C.setClientAnswer(ref, 'approved', '').ok);
  email.value = 'sam.calder@example.com'; const t0 = C.listForTeam().filter(s => s.ref === ref)[0];
  assert.strictEqual(t0.clientAnswer.answer, 'approved'); assert(t0.log.some(x => /Client approved/.test(x.note)));
  assert(!C.setClientAnswer.toString().includes('isTeam_'));
});
console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
