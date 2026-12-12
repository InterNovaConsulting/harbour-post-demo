// Run: node tests/core.test.js   (no packages needed)
const assert = require('assert');
const HP = require('../build/core.js');
let pass = 0, fail = 0;
function t(name, fn) { try { fn(); pass++; console.log('PASS ' + name); } catch (e) { fail++; console.log('FAIL ' + name + '\n   ' + e.message); } }

// pixel helpers
function px(w, h, f) { const a = new Uint8ClampedArray(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const v = f(x, y), i = (y * w + x) * 4; a[i] = a[i + 1] = a[i + 2] = v; a[i + 3] = 255; } return a; }
const checker = (x, y) => ((x >> 1) + (y >> 1)) % 2 ? 230 : 20;
const flat = () => 128;
const ramp = (w) => (x) => Math.round(x / w * 255);
function boxBlur(a, w, h, r, passes) { // blurs a grey function result
  let g = HP.toGrey(a, w, h);
  for (let p = 0; p < passes; p++) { const o = new Float64Array(g.length); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0, n = 0; for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) { const xx = x + dx, yy = y + dy; if (xx >= 0 && yy >= 0 && xx < w && yy < h) { s += g[yy * w + xx]; n++; } } o[y * w + x] = s / n; } g = o; }
  const out = new Uint8ClampedArray(w * h * 4); for (let i = 0; i < w * h; i++) { out[i * 4] = out[i * 4 + 1] = out[i * 4 + 2] = g[i]; out[i * 4 + 3] = 255; } return out;
}

t('blur: sharp checker scores high', () => assert(HP.sharpnessScore(px(64, 64, checker), 64, 64) > 500));
t('blur: flat image scores zero', () => assert.strictEqual(HP.sharpnessScore(px(64, 64, flat), 64, 64), 0));
t('blur: smooth ramp scores near zero', () => assert(HP.sharpnessScore(px(64, 64, ramp(64)), 64, 64) < 1));
t('blur: blurring lowers the score a lot', () => {
  const sharp = px(64, 64, checker), soft = boxBlur(sharp, 64, 64, 2, 2);
  assert(HP.sharpnessScore(soft, 64, 64) < HP.sharpnessScore(sharp, 64, 64) / 20);
});
t('blur: blurred checker is judged blurry at normal, sharp is not', () => {
  const sharp = px(64, 64, checker), soft = boxBlur(sharp, 64, 64, 2, 2);
  assert.strictEqual(HP.isBlurry(HP.sharpnessScore(sharp, 64, 64), {}), false);
  assert.strictEqual(HP.isBlurry(HP.sharpnessScore(soft, 64, 64), {}), true);
});
t('blur: strictness changes the threshold', () => {
  assert(HP.blurThreshold({ strictness: 'strict' }) > HP.blurThreshold({ strictness: 'normal' }));
  assert(HP.blurThreshold({ strictness: 'relaxed' }) < HP.blurThreshold({ strictness: 'normal' }));
  assert.strictEqual(HP.isBlurry(80, { strictness: 'relaxed' }), false);
  assert.strictEqual(HP.isBlurry(80, { strictness: 'strict' }), true);
});
t('blur: bad strictness falls back to normal', () => assert.strictEqual(HP.mergeSettings({ strictness: 'banana' }).strictness, 'normal'));
t('blur: bad inputs return 0 and do not throw', () => {
  assert.strictEqual(HP.sharpnessScore(null, 10, 10), 0);
  assert.strictEqual(HP.sharpnessScore(new Uint8ClampedArray(4), 1, 1), 0);
  assert.strictEqual(HP.sharpnessScore(new Uint8ClampedArray(8), 10, 10), 0);
});
t('blur: analysis size never upscales and caps at 512', () => {
  assert.deepStrictEqual(HP.analysisSize(4000, 3000), { w: 512, h: 384 });
  assert.deepStrictEqual(HP.analysisSize(240, 160), { w: 240, h: 160 });
});

t('size: big enough passes, exact minimum passes', () => { assert(HP.checkSize(1600, 1000, {}).ok); assert(HP.checkSize(800, 600, {}).ok); });
t('size: too small in either direction fails with Fix', () => {
  const a = HP.checkSize(799, 600, {}), b = HP.checkSize(800, 599, {});
  assert(!a.ok && !b.ok && /^Fix:/.test(a.fix));
});
t('size: zero, negative and NaN are unreadable', () => { [[0, 0], [-5, 100], [NaN, 100], [undefined, 5]].forEach(([w, h]) => assert.strictEqual(HP.checkSize(w, h, {}).code, 'unreadable')); });
t('size: settings change the minimum', () => assert(!HP.checkSize(1000, 700, { minWidth: 1200, minHeight: 800 }).ok));

t('type: jpeg and png by mime pass', () => { assert(HP.checkFileType('a.jpg', 'image/jpeg').ok); assert(HP.checkFileType('a.png', 'image/png').ok); });
t('type: HEIC by extension gets the iPhone message', () => { const r = HP.checkFileType('IMG_1.HEIC', ''); assert(!r.ok && r.code === 'heic' && /Most Compatible/.test(r.fix)); });
t('type: HEIC by mime', () => assert.strictEqual(HP.checkFileType('x', 'image/heif').code, 'heic'));
t('type: HEIC hidden behind a .jpg name is caught by its first bytes', () => {
  const b = new Uint8Array([0, 0, 0, 24, 0x66, 0x74, 0x79, 0x70, 0x68, 0x65, 0x69, 0x63]);
  assert.strictEqual(HP.checkFileType('holiday.jpg', 'image/jpeg', b).code, 'heic');
});
t('type: a text file named .jpg is rejected by bytes', () => {
  const b = new Uint8Array(12).fill(65); assert.strictEqual(HP.checkFileType('a.jpg', 'image/jpeg', b).code, 'type');
});
t('type: real JPEG and PNG bytes pass', () => {
  assert.strictEqual(HP.checkFileType('a', '', new Uint8Array([0xFF, 0xD8, 0xFF, 0xE0, 0, 0, 0, 0, 0, 0, 0, 0])).type, 'jpeg');
  assert.strictEqual(HP.checkFileType('a', '', new Uint8Array([0x89, 0x50, 0x4E, 0x47, 0, 0, 0, 0, 0, 0, 0, 0])).type, 'png');
});
t('type: gif, pdf, empty name rejected', () => { ['a.gif', 'a.pdf', ''].forEach(n => assert(!HP.checkFileType(n, '').ok)); });

t('email: good and bad', () => {
  assert(HP.checkEmail('a.b@example.com').ok);
  ['', 'abc', 'a@b', 'a@@example.com', 'a b@example.com', 'a@example..com'].forEach(e => assert(!HP.checkEmail(e).ok, e));
});

t('names: split on commas, and, ampersand, dedupe', () => assert.deepStrictEqual(HP.parseNames('Ann Lee, bo  chan and Ann lee & Cy'), ['Ann Lee', 'bo chan', 'Cy']));
t('names: empty and junk give empty list', () => { assert.deepStrictEqual(HP.parseNames('  ,, ; '), []); assert.deepStrictEqual(HP.parseNames(null), []); });
t('names: review list notes one-word, lowercase and digits', () => {
  const l = HP.nameReviewList([{ names: 'Ann, bo lee, Cy 2' }]);
  assert.strictEqual(l.length, 3); assert(l[0].notes.length === 1); assert(l[1].notes.some(n => /capital/.test(n))); assert(l[2].notes.some(n => /number/.test(n)));
});

const good = () => ({ name: 'Ann Lee', email: 'ann@example.com', title: 'Pier lights', story: Array(50).fill('word').join(' '), namesReread: true,
  photos: [{ name: 'a.jpg', mime: 'image/jpeg', width: 1600, height: 1000, sharpness: 300, caption: 'Lights', names: 'Ann Lee, Bo Chan', credit: 'Ann Lee', consent: true }] });
t('form: a good form can be sent', () => assert.strictEqual(HP.checkForm(good(), {}).canSubmit, true));
t('form: each missing field blocks and has a Fix', () => {
  ['name', 'email', 'title', 'story'].forEach(k => { const f = good(); f[k] = '   '; const r = HP.checkForm(f, {}); assert(!r.canSubmit, k); assert(r.errors.every(e => /^Fix:/.test(e.fix))); });
});
t('form: short story and long story blocked', () => {
  const f = good(); f.story = 'too short'; assert(!HP.checkForm(f, {}).canSubmit);
  f.story = Array(900).fill('w').join(' '); assert(!HP.checkForm(f, {}).canSubmit);
});
t('form: missing caption and missing names block', () => {
  let f = good(); f.photos[0].caption = ''; assert(HP.checkForm(f, {}).errors.some(e => /no caption/.test(e.message)));
  f = good(); f.photos[0].names = ''; assert(HP.checkForm(f, {}).errors.some(e => /No names/.test(e.message)));
});
t('form: blurry photo blocks until confirmed, then is flagged not blocked', () => {
  const f = good(); f.photos[0].sharpness = 5; let r = HP.checkForm(f, {}); assert(!r.canSubmit);
  f.photos[0].blurConfirmed = true; r = HP.checkForm(f, {}); assert(r.canSubmit && r.flags.length === 1);
});
t('form: confirming blur does not excuse a tiny photo', () => {
  const f = good(); f.photos[0].width = 200; f.photos[0].height = 100; f.photos[0].sharpness = 5; f.photos[0].blurConfirmed = true;
  assert(!HP.checkForm(f, {}).canSubmit);
});
t('form: HEIC photo blocks and skips the other photo checks', () => {
  const f = good(); f.photos[0] = { name: 'a.heic', mime: 'image/heic', caption: '', names: '' }; const r = HP.checkForm(f, {});
  assert(!r.canSubmit); assert.strictEqual(r.photoIssues[0].length, 1);
});
t('form: names must be re-read', () => { const f = good(); f.namesReread = false; assert(HP.checkForm(f, {}).errors.some(e => e.field === 'reread')); });
t('form: no photos is allowed', () => { const f = good(); f.photos = []; f.namesReread = false; assert(HP.checkForm(f, {}).canSubmit); });
t('form: too many photos blocks', () => { const f = good(); f.photos = Array(7).fill(f.photos[0]); assert(HP.checkForm(f, {}).errors.some(e => e.field === 'photos')); });
t('form: file over the size limit blocks', () => { const f = good(); f.photos[0].size = 11 * 1048576; assert(!HP.checkForm(f, {}).canSubmit); });
t('form: off switch blocks everything', () => assert(!HP.checkForm(good(), { submissionsOpen: false }).canSubmit));
t('form: off switch read from sheet text', () => { assert.strictEqual(HP.mergeSettings({ submissionsOpen: 'FALSE' }).submissionsOpen, false); assert.strictEqual(HP.mergeSettings({ submissionsOpen: 'yes' }).submissionsOpen, true); });
t('form: empty or null input does not throw', () => { assert(!HP.checkForm({}, {}).canSubmit); assert(!HP.checkForm({ photos: null }, null).canSubmit); });
t('form: long title blocked', () => { const f = good(); f.title = 'x'.repeat(101); assert(!HP.checkForm(f, {}).canSubmit); });

const A = { ref: 'HP-1', email: 'a@example.com', title: 'Lifeboat open day raises record funds', story: 'one' };
t('repeat: near-identical title found', () => assert.deepStrictEqual(HP.findRepeats({ ref: 'HP-2', email: 'b@example.com', title: 'Open day at the lifeboat station raises record funds', story: 'two' }, [A]), ['HP-1']));
t('repeat: same person and partly matching title found', () => assert.deepStrictEqual(HP.findRepeats({ ref: 'HP-2', email: 'A@Example.com', title: 'Harbour wall repairs', story: 'x' }, [{ ref: 'HP-1', email: 'a@example.com', title: 'Update on harbour wall repairs', story: 'y' }]), ['HP-1']));
t('repeat: different stories are not matched', () => assert.deepStrictEqual(HP.findRepeats({ ref: 'HP-2', email: 'b@example.com', title: 'Choir wants new voices', story: 'z' }, [A]), []));
t('repeat: a submission is not a repeat of itself', () => assert.deepStrictEqual(HP.findRepeats(A, [A]), []));
t('repeat: empty titles do not match each other', () => assert.deepStrictEqual(HP.findRepeats({ ref: 'x', email: '', title: '', story: '' }, [{ ref: 'y', email: '', title: '', story: '' }]), []));
t('repeat: identical opening of story found', () => { const s = 'The old pier lights were switched on again last night by the harbour master and a crowd of neighbours'; assert.strictEqual(HP.findRepeats({ ref: 'b', email: 'b@example.com', title: 'Lamps', story: s }, [{ ref: 'a', email: 'c@example.com', title: 'Bright night', story: s }]).length, 1); });

t('status: change records who, when, from, to', () => {
  const s = { status: 'New', log: [] }; const r = HP.changeStatus(s, 'In review', 'Sam', '2026-12-01T10:00:00Z');
  assert(r.ok); assert.strictEqual(s.status, 'In review'); assert.deepStrictEqual(s.log[0], { when: '2026-12-01T10:00:00Z', who: 'Sam', from: 'New', to: 'In review' });
});
t('status: unknown status, no name and same status are refused and change nothing', () => {
  const s = { status: 'New', log: [] };
  assert(!HP.changeStatus(s, 'Published', 'Sam', 'x').ok); assert(!HP.changeStatus(s, 'Selected', '  ', 'x').ok); assert(!HP.changeStatus(s, 'New', 'Sam', 'x').ok);
  assert.strictEqual(s.status, 'New'); assert.strictEqual(s.log.length, 0);
});
t('status: log keeps growing in order', () => { const s = { status: 'New' }; HP.changeStatus(s, 'Selected', 'A', '1'); HP.changeStatus(s, 'Not this issue', 'B', '2'); assert.deepStrictEqual(s.log.map(l => l.to), ['Selected', 'Not this issue']); });

const subs = [{ ref: '1', title: 'Boats', name: 'Ann', status: 'Selected', email: 'a@example.com', story: 's', photos: [{ caption: 'c', names: 'n', thumb: 't' }], flags: [], repeats: [] },
  { ref: '2', title: 'Choir', name: 'Bo', status: 'New', email: 'b@example.com', story: 's', photos: [], flags: ['Soft on purpose'], repeats: ['1'] }];
t('filters: status, text, repeat, flag', () => {
  assert.strictEqual(HP.filterSubs(subs, { status: 'Selected' }).length, 1);
  assert.strictEqual(HP.filterSubs(subs, { text: 'choir' }).length, 1);
  assert.strictEqual(HP.filterSubs(subs, { repeatOnly: true })[0].ref, '2');
  assert.strictEqual(HP.filterSubs(subs, { flaggedOnly: true })[0].ref, '2');
  assert.strictEqual(HP.filterSubs(subs, {}).length, 2);
});
t('client view: Selected only, no email, no flags', () => {
  const v = HP.clientView(subs); assert.strictEqual(v.length, 1); assert(!('email' in v[0])); assert(!('flags' in v[0]));
});
t('reference: format and padding', () => { assert.strictEqual(HP.makeReference('2026-12-12T10:00:00Z', 9), 'HP-202612-0009'); assert.strictEqual(HP.makeReference('2026-01-05T10:00:00Z', 12345), 'HP-202601-12345'); });
t('safe cell: formulas are defused', () => { assert.strictEqual(HP.safeCell('=SUM(A1)'), "'=SUM(A1)"); assert.strictEqual(HP.safeCell('+1'), "'+1"); assert.strictEqual(HP.safeCell('hello'), 'hello'); assert.strictEqual(HP.safeCell(null), ''); });
t('folder name: bad characters removed', () => assert.strictEqual(HP.safeFolderName('a/b:c*?'), 'a-b-c--'));

// ---- photo credit, consent, roles, planning, reports, admin ----
t('credit: missing photo credit blocks with a Fix', () => { const f = good(); f.photos[0].credit = ''; const r = HP.checkForm(f, {}); assert(!r.canSubmit && r.errors.some(e => /photo credit/.test(e.message) && /^Fix:/.test(e.fix))); });
t('consent: people shown without consent blocks', () => { const f = good(); f.photos[0].consent = false; assert(HP.checkForm(f, {}).errors.some(e => /Consent/.test(e.message))); });
t('consent: "No people" needs no consent, in any case', () => { ['No people', 'no one', 'Nobody'].forEach(n => { const f = good(); f.photos[0].names = n; f.photos[0].consent = false; assert(HP.checkForm(f, {}).canSubmit, n); }); });
t('consent: a name plus "no people" still needs consent', () => assert(HP.hasPeople('Ann, No people')));
t('roles: access by view', () => {
  assert(HP.canAccess('Admin', 'admin') && !HP.canAccess('Editorial team', 'admin') && !HP.canAccess('Contributor', 'team'));
  assert(HP.canAccess('Client team', 'client') && !HP.canAccess('Client team', 'team') && !HP.canAccess('Client team', 'reports'));
  assert(HP.ROLES.every(r => HP.canAccess(r, 'form'))); assert(!HP.canAccess('Admin', 'nonsense'));
});
t('roles: editorial team cannot sign off, editor-in-chief can', () => {
  assert(HP.canChangeStatus('Editorial team', 'In review') && !HP.canChangeStatus('Editorial team', 'Selected') && !HP.canChangeStatus('Editorial team', 'Not this issue'));
  assert(HP.canChangeStatus('Editor-in-chief', 'Selected') && HP.canChangeStatus('Admin', 'Not this issue'));
  assert(!HP.canChangeStatus('Client team', 'In review') && !HP.canChangeStatus('Contributor', 'New') && !HP.canChangeStatus('Admin', 'Bogus'));
});
t('pages: quarter-page rounding and minimum', () => { assert.strictEqual(HP.quarterUp(0), 0.25); assert.strictEqual(HP.quarterUp(0.26), 0.5); assert.strictEqual(HP.quarterUp(1), 1); assert.strictEqual(HP.quarterUp(1.01), 1.25); });
t('pages: estimate from words and photos, or the editor figure', () => {
  const w = n => Array(n).fill('w').join(' ');
  assert.strictEqual(HP.estimatePages({ story: w(250), photos: [] }), 1);
  assert.strictEqual(HP.estimatePages({ story: w(250), photos: [{}, {}] }), 1.5);
  assert.strictEqual(HP.estimatePages({ story: w(250), photos: [{}], pages: 2 }), 2);
  assert.strictEqual(HP.estimatePages({ story: '', photos: [] }), 0.25);
});
const mkS = (ref, status, pages, issueId) => ({ ref, status, pages, issueId: issueId || 'i1', story: 'x', photos: [], name: 'N' + ref, email: ref + '@example.com', submitted: '2026-12-0' + ref.slice(-1) });
const ISS = { id: 'i1', name: 'Jan', deadline: '2026-12-18', pages: 6 };
t('issue summary: planned, undecided and gap maths', () => {
  const l = [mkS('a1', 'Selected', 1.5), mkS('a2', 'Selected', 1), mkS('a3', 'In review', 2), mkS('a4', 'New', 0.5), mkS('a5', 'Not this issue', 3), mkS('a6', 'Selected', 4, 'other')];
  const s = HP.issueSummary(ISS, l);
  assert.strictEqual(s.planned, 2.5); assert.strictEqual(s.maybe, 2.5); assert.strictEqual(s.gap, 3.5); assert.strictEqual(s.over, 0);
  assert.deepStrictEqual(s.counts, { 'New': 1, 'In review': 1, 'Selected': 2, 'Not this issue': 1 });
});
t('issue summary: over space reports the excess, gap is zero', () => { const s = HP.issueSummary(ISS, [mkS('a1', 'Selected', 7)]); assert.strictEqual(s.over, 1); assert.strictEqual(s.gap, 0); });
t('deadline: far away is on track, with the gap explained', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Selected', 1)], '2026-11-20'); assert.strictEqual(r.level, 'On track'); assert.strictEqual(r.daysLeft, 28); });
t('deadline: close and cannot be filled is at risk', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Selected', 2), mkS('a2', 'New', 1)], '2026-12-12'); assert.strictEqual(r.level, 'At risk'); assert.strictEqual(r.daysLeft, 6); assert(/stay empty/.test(r.why)); });
t('deadline: maths matches figures shown (gap, waiting pages, shortfall)', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Selected', 2), mkS('a2', 'New', 1)], '2026-12-12'); const sm = r.summary; assert.strictEqual(sm.gap - sm.maybe, r.shortfall); assert(r.why.indexOf(sm.maybe.toFixed(2)) >= 0 && r.why.indexOf(sm.gap.toFixed(2)) >= 0 && r.why.indexOf(r.shortfall.toFixed(2)) >= 0); });
t('blur message is plain words with no score numbers', () => { const r = HP.checkPhoto(Object.assign({}, good().photos[0], { sharpness: 3 }), HP.mergeSettings({})); const m = r.filter(i => i.code === 'blur')[0]; assert(m && /Too blurry, please choose a clearer photo/.test(m.message) && !/\d/.test(m.message)); });
const selSub = () => ({ ref: 'HP-1', status: 'Selected', issueId: 'i', log: [] });
t('client: only the client team can answer', () => { assert(HP.canAnswerClient('Client team')); ['Admin', 'Editor-in-chief', 'Editorial team', 'Contributor'].forEach(r => assert(!HP.canAnswerClient(r))); });
t('client: approve is saved and logged with who and when', () => { const s = selSub(); const r = HP.setClientAnswer(s, 'approved', '', 'Jonas Pike', '2026-12-12T12:00:00Z'); assert(r.ok); assert.strictEqual(s.clientAnswer.answer, 'approved'); assert.strictEqual(s.log[0].note, 'Client approved'); assert.strictEqual(s.log[0].who, 'Jonas Pike'); });
t('client: a change needs a comment, with a Fix', () => { const s = selSub(); const r = HP.setClientAnswer(s, 'change', '   ', 'Jonas Pike', 'x'); assert(!r.ok && /Fix:/.test(r.fix)); assert(!s.clientAnswer); });
t('client: a change with a comment is saved', () => { const s = selSub(); assert(HP.setClientAnswer(s, 'change', 'Shorten paragraph two', 'Jonas Pike', 'x').ok); assert.strictEqual(s.clientAnswer.comment, 'Shorten paragraph two'); });
t('client: only Selected stories can be answered', () => { const s = Object.assign(selSub(), { status: 'New' }); assert(!HP.setClientAnswer(s, 'approved', '', 'Jonas Pike', 'x').ok); });
t('client: bad answer and long comment are refused', () => { assert(!HP.setClientAnswer(selSub(), 'maybe', '', 'J', 'x').ok); assert(!HP.setClientAnswer(selSub(), 'change', 'x'.repeat(501), 'J', 'x').ok); });
t('client: answer can be withdrawn and is logged', () => { const s = selSub(); HP.setClientAnswer(s, 'approved', '', 'J', 'x'); assert(HP.clearClientAnswer(s, 'J', 'y').ok); assert.strictEqual(s.clientAnswer, null); assert.strictEqual(s.log.length, 2); assert(!HP.clearClientAnswer(s, 'J', 'z').ok); });
t('client: progress counts approved, change and waiting', () => { const a = selSub(), b = selSub(), c = selSub(), d = Object.assign(selSub(), { status: 'New' }); HP.setClientAnswer(a, 'approved', '', 'J', 'x'); HP.setClientAnswer(b, 'change', 'n', 'J', 'x'); const p = HP.clientProgress([a, b, c, d], 'i'); assert.deepStrictEqual([p.total, p.approved, p.change, p.waiting, p.allApproved], [3, 1, 1, 1, false]); HP.setClientAnswer(b, 'approved', '', 'J', 'x'); HP.setClientAnswer(c, 'approved', '', 'J', 'x'); assert(HP.clientProgress([a, b, c, d], 'i').allApproved); });
t('client: clientView passes the answer and still has no email', () => { const s = Object.assign(selSub(), { email: 'a@example.com', title: 't', name: 'n', story: 's', photos: [] }); HP.setClientAnswer(s, 'approved', '', 'J', 'x'); const v = HP.clientView([s])[0]; assert.strictEqual(v.clientAnswer.answer, 'approved'); assert(!('email' in v)); });
t('deadline: close but fillable is watch', () => assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Selected', 2), mkS('a2', 'In review', 5)], '2026-12-12').level, 'Watch'));
t('deadline: passed with empty pages is at risk, full is on track', () => {
  assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Selected', 2)], '2026-12-20').level, 'At risk');
  assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Selected', 6)], '2026-12-20').level, 'On track');
});
t('deadline: deadline day itself counts as 0 days left', () => assert.strictEqual(HP.daysBetween('2026-12-18', '2026-12-18'), 0));
t('consent gaps: lists only photos with people and no consent', () => {
  const l = [{ ref: 'r1', title: 'T', name: 'N', status: 'New', photos: [{ names: 'Ann', consent: true }, { names: 'Bo Lee', consent: false }, { names: 'No people', consent: false }] }, { ref: 'r2', photos: [] }];
  const g = HP.consentGaps(l); assert.strictEqual(g.length, 1); assert.deepStrictEqual(g[0].photos, [2]);
});
t('contributor activity: groups by email, counts, sorts', () => {
  const l = [mkS('a1', 'Selected', 1), mkS('a2', 'New', 1), mkS('b1', 'Not this issue', 1)]; l[1].email = l[0].email.toUpperCase();
  const a = HP.contributorActivity(l); assert.strictEqual(a.length, 2); assert.strictEqual(a[0].submissions, 2); assert.strictEqual(a[0].selected, 1);
});
t('admin: issue needs name, real future date and whole pages', () => {
  assert.strictEqual(HP.validateIssue({ name: 'Mar', deadline: '2027-03-01', pages: 8 }, [], '2026-12-12').length, 0);
  assert(HP.validateIssue({ name: '', deadline: '2027-03-01', pages: 8 }, [], '2026-12-12').some(e => e.field === 'name'));
  assert(HP.validateIssue({ name: 'Mar', deadline: '2026-12-01', pages: 8 }, [], '2026-12-12').some(e => e.field === 'deadline'));
  assert(HP.validateIssue({ name: 'Mar', deadline: '2027-02-30', pages: 8 }, [], '2026-12-12').some(e => e.field === 'deadline'));
  ['0', '1.5', '101', 'x', ''].forEach(p => assert(HP.validateIssue({ name: 'Mar', deadline: '2027-03-01', pages: p }, [], '2026-12-12').some(e => e.field === 'pages'), p));
  assert(HP.validateIssue({ name: 'JAN', deadline: '2027-03-01', pages: 8 }, [{ name: 'Jan' }], '2026-12-12').some(e => e.field === 'name'));
});
t('admin: category and member validation', () => {
  assert(HP.validateCategory('Events', []).ok); assert(!HP.validateCategory(' ', []).ok); assert(!HP.validateCategory('events', ['Events']).ok); assert(!HP.validateCategory('x'.repeat(41), []).ok);
  assert.strictEqual(HP.validateMember({ name: 'A B', email: 'a@example.com', role: 'Admin' }, []).length, 0);
  assert(HP.validateMember({ name: '', email: 'bad', role: 'King' }, []).length === 3);
  assert(HP.validateMember({ name: 'A', email: 'A@example.com', role: 'Admin' }, [{ email: 'a@example.com' }]).some(e => e.field === 'email'));
});
t('admin: every data check has a plain Fix or note', () => assert(HP.CHECKS.length >= 8 && HP.CHECKS.every(c => c.name && c.looksFor && c.runs && c.fix)));
t('flags: consent gap shows as a photo flag', () => assert(HP.photoFlags({ name: 'a.jpg', mime: 'image/jpeg', width: 2000, height: 1500, sharpness: 300, caption: 'c', names: 'Ann', credit: 'x', consent: false }, {}).indexOf('Consent') >= 0));

console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
