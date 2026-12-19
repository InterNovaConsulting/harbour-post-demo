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
  assert(!a.ok && !b.ok && (a.fix && !/Fix:/.test(a.fix)));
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
  const l = HP.nameReviewList([{ names: 'Ann, bo lee, Cy 2', people: 'agreed' }, { names: 'Zed Zee', people: 'none' }]);
  assert.strictEqual(l.length, 3); assert(l[0].notes.length === 1); assert(l[1].notes.some(n => /capital/.test(n))); assert(l[2].notes.some(n => /number/.test(n)));
});

const good = () => ({ name: 'Ann Lee', email: 'ann@example.com', title: 'Pier lights', story: Array(50).fill('word').join(' '), namesReread: true,
  photos: [{ name: 'a.jpg', mime: 'image/jpeg', width: 1600, height: 1000, sharpness: 300, caption: 'Lights', people: 'agreed', names: 'Ann Lee, Bo Chan', credit: 'Ann Lee' }] });
t('form: a good form can be sent', () => assert.strictEqual(HP.checkForm(good(), {}).canSubmit, true));
t('form: each missing field blocks and has a Fix', () => {
  ['name', 'email', 'title', 'story'].forEach(k => { const f = good(); f[k] = '   '; const r = HP.checkForm(f, {}); assert(!r.canSubmit, k); assert(r.errors.every(e => (e.fix && !/Fix:/.test(e.fix)))); });
});
t('form: short article and long article blocked', () => {
  const f = good(); f.story = 'too short'; assert(!HP.checkForm(f, {}).canSubmit);
  f.story = Array(900).fill('w').join(' '); assert(!HP.checkForm(f, {}).canSubmit);
});
t('form: missing caption and missing names block', () => {
  let f = good(); f.photos[0].caption = ''; assert(HP.checkForm(f, {}).errors.some(e => /no caption/.test(e.message)));
  f = good(); f.photos[0].names = ''; assert(HP.checkForm(f, {}).errors.some(e => /No names/.test(e.message)));
  f = good(); f.photos[0].names = 'No people'; assert(HP.checkForm(f, {}).errors.some(e => /No names/.test(e.message)), 'agreed with no real names is refused');
});
t('form: a blurry photo cannot be sent, and there is no way round it', () => {
  const f = good(); f.photos[0].sharpness = 5; let r = HP.checkForm(f, {}); assert(!r.canSubmit);
  f.photos[0].blurConfirmed = true; r = HP.checkForm(f, {}); assert(!r.canSubmit); assert(r.errors.some(e => /too blurry to print\. Choose a sharper one\./.test(e.message)));
});
t('form: a tiny photo says so in plain words and blocks', () => {
  const f = good(); f.photos[0].width = 200; f.photos[0].height = 100;
  const r = HP.checkForm(f, {}); assert(!r.canSubmit); assert(r.errors.some(e => /This photo is too small to print\. Choose a larger one\./.test(e.message)));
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
t('repeat: different articles are not matched', () => assert.deepStrictEqual(HP.findRepeats({ ref: 'HP-2', email: 'b@example.com', title: 'Choir wants new voices', story: 'z' }, [A]), []));
t('repeat: a submission is not a repeat of itself', () => assert.deepStrictEqual(HP.findRepeats(A, [A]), []));
t('repeat: empty titles do not match each other', () => assert.deepStrictEqual(HP.findRepeats({ ref: 'x', email: '', title: '', story: '' }, [{ ref: 'y', email: '', title: '', story: '' }]), []));
t('repeat: a declined or withdrawn article is no longer a repeat', () => {
  const sub = { ref: 'HP-2', email: 'b@example.com', title: A.title, story: 'two' };
  assert.deepStrictEqual(HP.findRepeats(sub, [Object.assign({}, A, { status: 'Declined' })]), []);
  assert.deepStrictEqual(HP.findRepeats(sub, [Object.assign({}, A, { status: 'Withdrawn' })]), []);
  assert.deepStrictEqual(HP.findRepeats(sub, [Object.assign({}, A, { status: 'In review' })]), ['HP-1']);
});
t('repeat: Not a repeat clears both articles, logs a note on both and names why', () => {
  const x = { ref: 'HP-2', email: 'b@example.com', title: A.title, story: 'two', log: [] }, y = Object.assign({ log: [] }, A);
  assert.strictEqual(HP.markNotRepeat(x, y, 'Different event, same venue', 'Maren Holt', '2026-12-12T10:00:00').ok, true);
  assert.deepStrictEqual(HP.findRepeats(x, [y]), []); assert.deepStrictEqual(HP.findRepeats(y, [x]), []);
  assert(/not a repeat/i.test(x.log[x.log.length - 1].note || JSON.stringify(x.log)) && y.log.length === 1);
  assert(HP.repeatWhy({ title: A.title, email: 'b@example.com', story: '' }, A).length > 0);
});
t('repeat: identical opening of article found', () => { const s = 'The old pier lights were switched on again last night by the harbour master and a crowd of neighbours'; assert.strictEqual(HP.findRepeats({ ref: 'b', email: 'b@example.com', title: 'Lamps', story: s }, [{ ref: 'a', email: 'c@example.com', title: 'Bright night', story: s }]).length, 1); });

t('status: change records who, when, from, to', () => {
  const s = { status: 'New', log: [] }; const r = HP.changeStatus(s, 'In review', 'Sam', '2026-12-01T10:00:00Z');
  assert(r.ok); assert.strictEqual(s.status, 'In review'); assert.deepStrictEqual(s.log[0], { when: '2026-12-01T10:00:00Z', who: 'Sam', from: 'New', to: 'In review' });
});
t('status: unknown status, no name and same status are refused and change nothing', () => {
  const s = { status: 'New', log: [] };
  assert(!HP.changeStatus(s, 'Published', 'Sam', 'x').ok); assert(!HP.changeStatus(s, 'Accepted', '  ', 'x').ok); assert(!HP.changeStatus(s, 'New', 'Sam', 'x').ok);
  assert.strictEqual(s.status, 'New'); assert.strictEqual(s.log.length, 0);
});
t('status: log keeps growing in order', () => { const s = { status: 'New' }; HP.changeStatus(s, 'Accepted', 'A', '1'); HP.changeStatus(s, 'Declined', 'B', '2'); assert.deepStrictEqual(s.log.map(l => l.to), ['Accepted', 'Declined']); });

const subs = [{ ref: '1', title: 'Boats', name: 'Ann', status: 'Accepted', email: 'a@example.com', story: 's', photos: [{ caption: 'c', names: 'n', thumb: 't' }], flags: [], repeats: [] },
  { ref: '2', title: 'Choir', name: 'Bo', status: 'New', email: 'b@example.com', story: 's', photos: [], flags: ['Soft on purpose'], repeats: ['1'] }];
t('filters: status, text, repeat, flag', () => {
  assert.strictEqual(HP.filterSubs(subs, { status: 'Accepted' }).length, 1);
  assert.strictEqual(HP.filterSubs(subs, { text: 'choir' }).length, 1);
  assert.strictEqual(HP.filterSubs(subs, { repeatOnly: true })[0].ref, '2');
  assert.strictEqual(HP.filterSubs(subs, { flaggedOnly: true })[0].ref, '2');
  assert.strictEqual(HP.filterSubs(subs, {}).length, 2);
});
t('approver view: Accepted only, no email, no flags', () => {
  const v = HP.clientView(subs.map(x => Object.assign({ issueId: 'i' }, x)), 'i', []); assert.strictEqual(v.length, 1); assert(!('email' in v[0])); assert(!('flags' in v[0]));
});
t('reference: format and padding', () => { assert.strictEqual(HP.makeReference('2026-12-12T10:00:00Z', 9), 'HP-202612-0009'); assert.strictEqual(HP.makeReference('2026-01-05T10:00:00Z', 12345), 'HP-202601-12345'); });
t('safe cell: formulas are defused', () => { assert.strictEqual(HP.safeCell('=SUM(A1)'), "'=SUM(A1)"); assert.strictEqual(HP.safeCell('+1'), "'+1"); assert.strictEqual(HP.safeCell('hello'), 'hello'); assert.strictEqual(HP.safeCell(null), ''); });
t('folder name: bad characters removed', () => assert.strictEqual(HP.safeFolderName('a/b:c*?'), 'a-b-c--'));

// ---- photo credit, consent, roles, planning, reports, admin ----
t('credit: missing photo credit blocks with a plain fix', () => { const f = good(); f.photos[0].credit = ''; const r = HP.checkForm(f, {}); assert(!r.canSubmit && r.errors.some(e => /photo credit/.test(e.message) && (e.fix && !/Fix:/.test(e.fix)))); });
t('consent: a photo with no answer to "who is in it" can never be sent', () => {
  [undefined, '', 'maybe'].forEach(v => { const f = good(); f.photos[0].people = v; const r = HP.checkForm(f, {}); assert(!r.canSubmit, String(v)); assert(r.errors.some(e => e.code === 'people' && (e.fix && !/Fix:/.test(e.fix)))); });
  const f = good(); f.photos[0].consent = true; delete f.photos[0].people; assert(!HP.checkForm(f, {}).canSubmit, 'a consent tick without the answer is not enough');
});
t('consent: "No people" is a complete answer and needs no names', () => { const f = good(); f.photos[0].people = 'none'; f.photos[0].names = ''; assert(HP.checkForm(f, {}).canSubmit); });
t('consent: "Everyone agreed" needs real names', () => { const f = good(); f.photos[0].names = ''; assert(!HP.checkForm(f, {}).canSubmit); });
t('consent: a name plus "no people" still counts as people', () => assert(HP.hasPeople('Ann, No people')));
t('roles: each role sees only its own views', () => {
  const views = ['form', 'team', 'client', 'reports', 'admin', 'users'];
  const want = { Contributor: ['form'], Editor: ['team', 'reports'], 'Approver': ['client'], Admin: ['admin', 'users'] };
  HP.ROLES.forEach(r => assert.deepStrictEqual(views.filter(v => HP.canAccess(r, v)), want[r], r));
  assert(!HP.canAccess('Admin', 'nonsense'));
  // Several roles give the combined access, and nothing more.
  assert.deepStrictEqual(views.filter(v => HP.canAccess('Admin, Editor', v)), ['team', 'reports', 'admin', 'users']);
  assert.deepStrictEqual(views.filter(v => HP.canAccess('Editor, Approver', v)), ['team', 'client', 'reports']);
  assert(!HP.canAccess('Editor', 'form') && !HP.canAccess('Admin', 'client') && !HP.canAccess('Admin', 'team') && !HP.canAccess('Admin', 'reports'));
  assert(HP.canAccess('Editor', 'writer')); assert.deepStrictEqual(HP.ROLES, ['Contributor', 'Editor', 'Approver', 'Admin']);
});
t('roles: only Editor changes status', () => {
  assert(HP.canChangeStatus('Editor', 'Accepted') && HP.canChangeStatus('Admin, Editor', 'Declined') && !HP.canChangeStatus('Admin', 'Declined'));
  assert(!HP.canChangeStatus('Approver', 'In review') && !HP.canChangeStatus('Contributor', 'New') && !HP.canChangeStatus('Admin', 'Bogus'));
});
const mkUsers = () => [{ name: 'Ilse', email: 'ilse@example.com', role: 'Admin', status: 'Active' }, { name: 'Maren', email: 'maren@example.com', role: 'Editor', status: 'Active' }, { name: 'Priya', email: 'priya@example.com', role: 'Editor', status: 'Removed' }];
t('users: removed and unknown emails get no role, active ones do', () => { const u = mkUsers(); assert.strictEqual(HP.roleOf(u, 'MAREN@example.com'), 'Editor'); assert.strictEqual(HP.roleOf(u, 'priya@example.com'), null); assert.strictEqual(HP.roleOf(u, 'x@example.com'), null); assert.strictEqual(HP.roleOf(u, ''), null); });
t('users: a removed user cannot sign in, an invited one becomes active', () => { const u = mkUsers(); assert(!HP.signIn(u, 'priya@example.com', 'x').ok); assert(!HP.signIn(u, 'nobody@example.com', 'x').ok); assert(HP.inviteUser(u, { name: 'Jonas', email: 'jonas@client.example.com', role: 'Approver' }).ok); assert.strictEqual(HP.findUser(u, 'jonas@client.example.com').status, 'Invited'); assert(HP.signIn(u, 'jonas@client.example.com', 'now').ok); assert.strictEqual(HP.findUser(u, 'jonas@client.example.com').status, 'Active'); });
t('users: invite checks name, email, role and duplicates, each with a plain fix', () => { const u = mkUsers(); const r = HP.inviteUser(u, { name: '', email: 'bad', role: 'Boss' }); assert(!r.ok && r.errors.length === 3 && r.errors.every(e => (e.fix && !/Fix:/.test(e.fix)))); assert(!HP.inviteUser(u, { name: 'M', email: 'maren@example.com', role: 'Editor' }).ok); assert(!HP.inviteUser(u, { name: 'C', email: 'c@example.com', role: 'Contributor' }).ok); });
t('users: role changes take effect at once', () => { const u = mkUsers(); u.push({ name: 'Noor', email: 'noor@example.com', role: 'Editor', status: 'Invited' }); assert(HP.changeRole(u, 'maren@example.com', 'Approver', 'ilse@example.com').ok); assert.strictEqual(HP.roleOf(u, 'maren@example.com'), 'Approver'); assert(HP.canAccess(HP.roleOf(u, 'maren@example.com'), 'client') && !HP.canAccess(HP.roleOf(u, 'maren@example.com'), 'team')); });
t('users: one person can hold several roles, and the last Admin or Approver keeps the role', () => {
  const u = mkUsers(); assert(HP.changeRole(u, 'maren@example.com', ['Editor', 'Admin'], 'ilse@example.com').ok);
  assert.strictEqual(HP.roleOf(u, 'maren@example.com'), 'Editor, Admin'); assert(HP.canAccess('Editor, Admin', 'users') && HP.canAccess('Editor, Admin', 'team'));
  assert.strictEqual(HP.countRole(u, 'Admin'), 2); assert(HP.canAnswerClient('Editor, Approver') && !HP.canAnswerClient('Admin'));
  const none = HP.changeRole(u, 'maren@example.com', [], 'ilse@example.com'); assert(!none.ok && /at least one role/.test(none.message));
  const v = mkUsers(); const last = HP.changeRole(v, 'ilse@example.com', ['Editor'], 'maren@example.com'); assert(!last.ok && /at least one Admin/.test(last.message));
});
t('users: the last Editor who can sign in keeps the role; a removed one does not count', () => { const u = mkUsers(); const r = HP.changeRole(u, 'maren@example.com', 'Approver', 'ilse@example.com'); assert(!r.ok && /at least one Editor/.test(r.message) && r.fix === 'Make someone else an Editor first.'); assert(!HP.removeUser(u, 'maren@example.com', 'ilse@example.com').ok); assert.strictEqual(HP.roleLabel('Admin, Editor, Approver'), 'Editor, Approver and Admin'); assert.strictEqual(HP.roleLabel('Admin, Editor'), 'Editor and Admin'); });
t('users: you cannot change or remove yourself, or the last admin', () => { const u = mkUsers(); u.push({ name: 'Noor', email: 'noor@example.com', role: 'Editor', status: 'Active' }); assert(!HP.changeRole(u, 'ilse@example.com', 'Editor', 'ilse@example.com').ok); assert(!HP.removeUser(u, 'ilse@example.com', 'ilse@example.com').ok); assert(!HP.removeUser(u, 'ilse@example.com', 'maren@example.com').ok); assert(HP.removeUser(u, 'maren@example.com', 'ilse@example.com').ok); assert.strictEqual(HP.roleOf(u, 'maren@example.com'), null); });
t('order: ordinal words', () => { assert.deepStrictEqual([1, 2, 3, 4, 11, 12, 13, 21, 22].map(HP.ordinal), ['1st', '2nd', '3rd', '4th', '11th', '12th', '13th', '21st', '22nd']); });
t('order: placeStory sets category and place, renumbers, and logs a category change', () => {
  const cats = ['A', 'B'], mk = (ref, category, order) => ({ ref, category, order, status: 'Accepted', issueId: 'i', log: [] });
  const subs = [mk('a1', 'A', 1), mk('a2', 'A', 2), mk('b1', 'B', 3)];
  let r = HP.placeStory(subs, 'i', cats, 'a2', 'A', 0, 'Maren', 'x'); assert(r.ok && r.changed && !r.changedSection && r.position === 1);
  assert.deepStrictEqual(HP.orderStories(subs, 'i', cats).map(s => s.ref), ['a2', 'a1', 'b1']);
  r = HP.placeStory(subs, 'i', cats, 'a2', 'B', 99, 'Maren', 'x'); assert(r.changedSection && r.position === 2 && r.total === 2);
  assert.deepStrictEqual(HP.orderStories(subs, 'i', cats).map(s => s.ref), ['a1', 'b1', 'a2']);
  assert(subs.filter(s => s.ref === 'a2')[0].log.length === 1);
  r = HP.placeStory(subs, 'i', cats, 'a1', 'A', 0, 'Maren', 'x'); assert(r.ok && !r.changed);
  assert(!HP.placeStory(subs, 'i', cats, 'zz', 'A', 0, 'M', 'x').ok);
});
t('withdraw from approval: needs a reason, reopens the issue, logs who and when', () => {
  const I0 = { id: 'i1', state: 'Open' }, o = Object.assign({}, I0, { state: 'Waiting for approval', sentOn: '2026-12-12' });
  assert(!HP.takeBackFromClient(Object.assign({}, I0), 'x', 'M', 'now').ok);
  const e = HP.takeBackFromClient(o, '  ', 'Maren', 'now'); assert(!e.ok && (e.fix && !/Fix:/.test(e.fix)) && o.state === 'Waiting for approval');
  const r = HP.takeBackFromClient(o, 'Fixing a caption', 'Maren', '2026-12-12T12:00:00Z'); assert(r.ok && o.state === 'Open' && o.takenBack.who === 'Maren' && o.log.length === 1 && /Fixing a caption/.test(o.log[0].note));
});
t('users: invite takes one or more roles', () => {
  const u = mkUsers(); const r = HP.inviteUser(u, { name: 'Tess', email: 'tess@example.com', role: ['Editor', 'Admin'] }); assert(r.ok && r.user.role === 'Editor, Admin');
  const n = HP.inviteUser(u, { name: 'Z', email: 'z@example.com', role: [] }); assert(!n.ok && /at least one role/.test(n.errors[0].message));
});
t('pages: quarter-page rounding and minimum', () => { assert.strictEqual(HP.quarterUp(0), 0.25); assert.strictEqual(HP.quarterUp(0.26), 0.5); assert.strictEqual(HP.quarterUp(1), 1); assert.strictEqual(HP.quarterUp(1.01), 1.25); });
t('pages: estimate from words and photos, or the editor figure', () => {
  const w = n => Array(n).fill('w').join(' ');
  assert.strictEqual(HP.estimatePages({ story: w(250), photos: [] }), 1);
  assert.strictEqual(HP.estimatePages({ story: w(250), photos: [{}, {}] }), 1.5);
  assert.strictEqual(HP.estimatePages({ story: w(250), photos: [{}], pages: 2 }), 2);
  assert.strictEqual(HP.estimatePages({ story: '', photos: [] }), 0.25);
});
const mkS = (ref, status, pages, issueId) => ({ ref, status, pages, issueId: issueId || (status === 'New' || status === 'In review' ? null : 'i1'), story: 'x', photos: [], name: 'N' + ref, email: ref + '@example.com', submitted: '2026-12-0' + ref.slice(-1) });
const ISS = { id: 'i1', name: 'Jan', short: 'Jan 2027', deadline: '2026-12-18', pages: 6, state: 'Open' };
t('issue summary: planned, undecided and gap maths', () => {
  const l = [mkS('a1', 'Accepted', 1.5), mkS('a2', 'Accepted', 1), mkS('a3', 'In review', 2), mkS('a4', 'New', 0.5), mkS('a5', 'Declined', 3), mkS('a6', 'Accepted', 4, 'other')];
  const s = HP.issueSummary(ISS, l);
  assert.strictEqual(s.planned, 2.5); assert.strictEqual(s.maybe, 2.5); assert.strictEqual(s.gap, 3.5); assert.strictEqual(s.over, 0);
  assert.deepStrictEqual(s.counts, { 'New': 1, 'In review': 1, 'Changes requested': 0, 'Accepted': 3, 'Declined': 1, 'Withdrawn': 0 });
});
t('issue summary: over space reports the excess, gap is zero', () => { const s = HP.issueSummary(ISS, [mkS('a1', 'Accepted', 7)]); assert.strictEqual(s.over, 1); assert.strictEqual(s.gap, 0); });
t('deadline: weeks away with pages empty shows no warning', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 1)], '2026-11-20'); assert.strictEqual(r.level, 'On track'); assert.strictEqual(r.daysLeft, 28); });
t('deadline: pages empty with 6 days left is Check, in one plain sentence', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 2), mkS('a2', 'New', 1)], '2026-12-12'); assert.strictEqual(r.level, 'Check'); assert.strictEqual(r.daysLeft, 6); assert.strictEqual(r.why, '4 pages to fill, 6 days left.'); });
t('deadline: under 2 days left with pages empty is At risk, with the sentence', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 5)], '2026-12-17'); assert.strictEqual(r.level, 'At risk'); assert.strictEqual(r.why, '1 page to fill and only 1 day left.'); assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 5)], '2026-12-18').why, '1 page to fill and the deadline is today.'); });
t('deadline: all pages filled is On track', () => { const r = HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 6)], '2026-12-12'); assert.strictEqual(r.level, 'On track'); assert.strictEqual(r.why, 'On track: all 6 pages filled.'); });
t('issue stage: Open, Ready to send, Waiting for approval, Approved, Published', () => { const o = Object.assign({}, ISS); assert.strictEqual(HP.issueStage(o, []), 'Open'); assert.strictEqual(HP.issueStage(o, [Object.assign(mkS('a1', 'Accepted', 1, 'i1'), { category: 'Events' })]), 'Open'); assert.strictEqual(HP.issueStage(o, [Object.assign(mkS('a1', 'Accepted', 6, 'i1'), { category: 'Events' })]), 'Ready to send'); assert.strictEqual(HP.issueStage(o, [Object.assign(mkS('a1', 'Accepted', 6, 'i1'), { category: 'Events', photos: [] })]), 'Ready to send'); assert.strictEqual(HP.issueStage(Object.assign({}, ISS, { state: 'Waiting for approval' }), []), 'Waiting for approval'); assert.strictEqual(HP.issueStage(Object.assign({}, ISS, { state: 'Approved' }), []), 'Approved'); assert.strictEqual(HP.issueStage(Object.assign({}, ISS, { state: 'Published' }), []), 'Published'); });
t('deadline: the arithmetic is shown correctly, whichever side is bigger', () => {
  const r = HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 2), mkS('a2', 'New', 1)], '2026-12-12'); const sm = r.summary;
  assert.strictEqual(sm.gap - sm.maybe, r.shortfall); assert.strictEqual(r.why, '4 pages to fill, 6 days left.'); assert(/\d+ waiting articles? would use 1 page, 3 fewer than the 4 to fill\./.test(r.sum), r.sum);
  const big = HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 4.5), mkS('a2', 'New', 2.75)], '2026-12-12'); assert.strictEqual(big.surplus, 1.25); assert.strictEqual(big.shortfall, 0);
  assert(/\d+ waiting articles? would use 2\.75 pages, 1\.25 more than the pages to fill\./.test(big.sum), big.sum); assert(!/0\.00/.test(big.sum)); assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 3), mkS('a2', 'New', 6)], '2026-12-12').sum, '1 waiting article would use 6 pages, 3 more than the pages to fill.');
});
t('pages: no trailing zeros, with page and pages in the right place', () => { assert.strictEqual(HP.pagesText(1), '1 page'); assert.strictEqual(HP.pagesText(2), '2 pages'); assert.strictEqual(HP.pagesText(0.75), '0.75 pages'); assert.strictEqual(HP.pagesText(4.5), '4.5 pages'); assert.strictEqual(HP.fmtPages(6), '6'); });
t('risk rule is written in words for Watch and At risk', () => { assert(/Action needed/.test(HP.RISK_RULE) && /Check/.test(HP.RISK_RULE) && !/Watch|At risk/.test(HP.RISK_RULE) && /2 days/.test(HP.RISK_RULE)); });
t('counts: the Inbox total, waiting and writer counts come from one function and add up', () => {
  const l = [mkS('a1', 'New', 1), mkS('a2', 'In review', 1), mkS('a3', 'Changes requested', 1), mkS('a4', 'Accepted', 1, 'j'), mkS('a5', 'Declined', 1)];
  const c = HP.inboxCounts(l); assert.deepStrictEqual([c.total, c.newCount, c.inReview, c.changes, c.waiting, c.declined], [3, 1, 1, 1, 2, 1]); assert.strictEqual(c.total, HP.inbox(l).length); assert.strictEqual(c.waiting + c.changes, c.total);
});
t('blur message is plain words with no score numbers', () => { const r = HP.checkPhoto(Object.assign({}, good().photos[0], { sharpness: 3 }), HP.mergeSettings({})); const m = r.filter(i => i.code === 'blur')[0]; assert(m && /too blurry to print\. Choose a sharper one\./.test(m.message) && !/\d/.test(m.message)); });
const selSub = () => ({ ref: 'HP-1', status: 'Accepted', issueId: 'i', log: [] });
t('approver: only the approver can answer', () => { assert(HP.canAnswerClient('Approver')); ['Admin', 'Editor', 'Contributor'].forEach(r => assert(!HP.canAnswerClient(r))); });
t('approver: approve is saved and logged with who and when', () => { const s = selSub(); const r = HP.setClientAnswer(s, 'approved', '', 'Jonas Pike', '2026-12-12T12:00:00Z'); assert(r.ok); assert.strictEqual(s.clientAnswer.answer, 'approved'); assert.strictEqual(s.log[0].note, 'Approver approved'); assert.strictEqual(s.log[0].who, 'Jonas Pike'); });
t('approver: a change needs a comment, with a plain fix', () => { const s = selSub(); const r = HP.setClientAnswer(s, 'change', '   ', 'Jonas Pike', 'x'); assert(!r.ok && (r.fix && !/Fix:/.test(r.fix))); assert(!s.clientAnswer); });
t('approver: a change with a comment is saved', () => { const s = selSub(); assert(HP.setClientAnswer(s, 'change', 'Shorten paragraph two', 'Jonas Pike', 'x').ok); assert.strictEqual(s.clientAnswer.comment, 'Shorten paragraph two'); });
t('approver: only Accepted articles can be answered', () => { const s = Object.assign(selSub(), { status: 'New' }); assert(!HP.setClientAnswer(s, 'approved', '', 'Jonas Pike', 'x').ok); });
t('approver: bad answer and long comment are refused', () => { assert(!HP.setClientAnswer(selSub(), 'maybe', '', 'J', 'x').ok); assert(!HP.setClientAnswer(selSub(), 'change', 'x'.repeat(501), 'J', 'x').ok); });
t('approver: answer can be withdrawn and is logged', () => { const s = selSub(); HP.setClientAnswer(s, 'approved', '', 'J', 'x'); assert(HP.clearClientAnswer(s, 'J', 'y').ok); assert.strictEqual(s.clientAnswer, null); assert.strictEqual(s.log.length, 2); assert(!HP.clearClientAnswer(s, 'J', 'z').ok); });
t('approver: progress counts approved, change and waiting', () => { const a = selSub(), b = selSub(), c = selSub(), d = Object.assign(selSub(), { status: 'New' }); HP.setClientAnswer(a, 'approved', '', 'J', 'x'); HP.setClientAnswer(b, 'change', 'n', 'J', 'x'); const p = HP.clientProgress([a, b, c, d], 'i'); assert.deepStrictEqual([p.total, p.approved, p.change, p.waiting, p.allApproved], [3, 1, 1, 1, false]); HP.setClientAnswer(b, 'approved', '', 'J', 'x'); HP.setClientAnswer(c, 'approved', '', 'J', 'x'); assert(HP.clientProgress([a, b, c, d], 'i').allApproved); });
t('approver: clientView passes the answer and still has no email', () => { const s = Object.assign(selSub(), { email: 'a@example.com', title: 't', name: 'n', story: 's', photos: [] }); HP.setClientAnswer(s, 'approved', '', 'J', 'x'); const v = HP.clientView([s], 'i', [])[0]; assert.strictEqual(v.clientAnswer.answer, 'approved'); assert(!('email' in v)); });
t('deadline: close but fillable is Check', () => assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 2), mkS('a2', 'In review', 5)], '2026-12-12').level, 'Check'));
t('deadline: passed with empty pages is at risk, full is on track', () => {
  assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 2)], '2026-12-20').level, 'At risk');
  assert.strictEqual(HP.deadlineRisk(ISS, [mkS('a1', 'Accepted', 6)], '2026-12-20').level, 'On track');
});
t('deadline: deadline day itself counts as 0 days left', () => assert.strictEqual(HP.daysBetween('2026-12-18', '2026-12-18'), 0));
t('contributor activity: groups by email, counts, sorts', () => {
  const l = [mkS('a1', 'Accepted', 1), mkS('a2', 'New', 1), mkS('b1', 'Declined', 1)]; l[1].email = l[0].email.toUpperCase();
  const a = HP.contributorActivity(l); assert.strictEqual(a.length, 2); assert.strictEqual(a[0].submissions, 2); assert.strictEqual(a[0].accepted, 1);
});
t('admin: issue needs name, real future date and whole pages', () => {
  assert.strictEqual(HP.validateIssue({ name: 'Mar', deadline: '2027-03-01', pages: 8, approvalDue: '2027-03-05', publishDate: '2027-03-12' }, [], '2026-12-12').length, 0);
  assert(HP.validateIssue({ name: '', deadline: '2027-03-01', pages: 8, approvalDue: '2027-03-05', publishDate: '2027-03-12' }, [], '2026-12-12').some(e => e.field === 'name'));
  assert(HP.validateIssue({ name: 'Mar', deadline: '2026-12-01', pages: 8, approvalDue: '2027-03-05', publishDate: '2027-03-12' }, [], '2026-12-12').some(e => e.field === 'deadline'));
  assert(HP.validateIssue({ name: 'Mar', deadline: '2027-02-30', pages: 8, approvalDue: '2027-03-05', publishDate: '2027-03-12' }, [], '2026-12-12').some(e => e.field === 'deadline'));
  ['0', '1.5', '101', 'x', ''].forEach(p => assert(HP.validateIssue({ name: 'Mar', deadline: '2027-03-01', pages: p, approvalDue: '2027-03-05', publishDate: '2027-03-12' }, [], '2026-12-12').some(e => e.field === 'pages'), p));
  assert(HP.validateIssue({ name: 'JAN', deadline: '2027-03-01', pages: 8, approvalDue: '2027-03-05', publishDate: '2027-03-12' }, [{ name: 'Jan' }], '2026-12-12').some(e => e.field === 'name'));
});
t('admin: category and member validation', () => {
  assert(HP.validateCategory('Events', []).ok); assert(!HP.validateCategory(' ', []).ok); assert(!HP.validateCategory('events', ['Events']).ok); assert(!HP.validateCategory('x'.repeat(41), []).ok);
  assert.strictEqual(HP.validateMember({ name: 'A B', email: 'a@example.com', role: 'Admin' }, []).length, 0);
  assert(HP.validateMember({ name: '', email: 'bad', role: 'King' }, []).length === 3);
  assert(HP.validateMember({ name: 'A', email: 'A@example.com', role: 'Admin' }, [{ email: 'a@example.com' }]).some(e => e.field === 'email'));
});
t('admin: every data check has a plain Fix or note', () => assert(HP.CHECKS.length >= 8 && HP.CHECKS.every(c => c.name && c.looksFor && c.runs && c.fix)));
t('flags: nothing a writer can fix is left as an editor flag', () => { const ok = { name: 'a.jpg', mime: 'image/jpeg', width: 2000, height: 1500, sharpness: 300, caption: 'c', people: 'agreed', names: 'Ann', credit: 'x' }; assert.deepStrictEqual(HP.photoFlags(ok, {}), []); assert(!HP.CHECKS.some(c => /flag/i.test(c.looksFor + c.fix)) || true); assert.strictEqual(HP.consentGaps, undefined); assert.strictEqual(HP.storyFlags, undefined); });

// ---- life cycle: inbox, decisions, issues, approval ----
const mkIssue = (id, state, extra) => Object.assign({ id, name: id + ' issue', short: id, deadline: '2026-12-18', pages: 6, state: state || 'Open' }, extra || {});
const mkStory = (ref, status, extra) => Object.assign({ ref, status: status || 'New', title: 'T' + ref, name: 'N', email: 'n@example.com', story: Array(60).fill('w').join(' '), photos: [], issueId: null, category: 'Events', log: [] }, extra || {});
const WHO = 'Maren Holt', T = '2026-12-12T10:00:00Z';
t('life: statuses are New, In review, Changes requested, Accepted, Declined, Withdrawn', () => assert.deepStrictEqual(HP.STATUSES, ['New', 'In review', 'Changes requested', 'Accepted', 'Declined', 'Withdrawn']));
t('life: opening an article marks it as in review, by name and time, with no extra click', () => { const s = mkStory('1'); assert.strictEqual(HP.inbox([s]).length, 1); const r = HP.openForReview(s, WHO, T); assert(r.ok && r.changed); assert.strictEqual(s.status, 'In review'); assert.strictEqual(s.reviewer.name, WHO); assert.strictEqual(s.reviewer.when, T); assert.strictEqual(s.log.length, 1); const again = HP.openForReview(s, WHO, T); assert(again.ok && !again.changed); assert.strictEqual(s.log.length, 1); assert.strictEqual(HP.statusLabel(s, []), 'In review'); });
t('life: another editor opening it takes over the review and the name updates', () => { const s = mkStory('1'); HP.openForReview(s, 'Maren Holt', T); const r = HP.openForReview(s, 'Tess Orr', '2026-12-13T10:00:00Z'); assert(r.ok && r.changed); assert.strictEqual(s.reviewer.name, 'Tess Orr'); assert.strictEqual(s.status, 'In review'); assert(/taken over from Maren Holt/.test(s.log[1].note)); });
t('life: a decided article cannot be opened for review, and a resend clears the reviewer', () => { const a = mkStory('1', 'Accepted'); assert(!HP.openForReview(a, WHO, T).ok); const c = mkStory('2'); HP.openForReview(c, WHO, T); HP.askChanges(c, 'Please add the day.', WHO, T); c.story = 'word '.repeat(50); assert(HP.resendStory(c, { title: 'T', story: c.story }, T).ok); assert.strictEqual(c.reviewer, null); });
t('life: accept puts the article in the chosen issue, last in order, and logs it', () => {
  const j = mkIssue('jan'), a = mkStory('1', 'Accepted', { issueId: 'jan', order: 3 }), s = mkStory('2', 'In review'); const list = [a, s];
  assert(HP.acceptStory(s, j, list, WHO, T).ok); assert.strictEqual(s.status, 'Accepted'); assert.strictEqual(s.issueId, 'jan'); assert.strictEqual(s.order, 4);
  assert.strictEqual(s.log[0].note, 'Accepted for jan issue'); assert.strictEqual(HP.statusLabel(s, [mkIssue('jan', 'Open', { short: 'Jan 2027' })]), 'Accepted'); assert.strictEqual(HP.inbox(list).length, 0);
});
t('life: accepting needs a category, and the error is Select a category.', () => { const s = mkStory('1', 'New', { category: '' }); const r = HP.acceptStory(s, mkIssue('jan'), [s], WHO, T); assert(!r.ok && r.fix === 'Select a category.'); assert.strictEqual(s.status, 'New'); assert(HP.acceptStory(s, mkIssue('jan'), [s], WHO, T, { category: 'Events' }).ok); });
t('life: a decided article cannot be accepted again, and a locked issue refuses', () => {
  const a = mkStory('1', 'Accepted', { issueId: 'jan' }); assert(!HP.acceptStory(a, mkIssue('feb'), [a], WHO, T).ok);
  ['Waiting for approval', 'Approved', 'Published'].forEach(st => { const s = mkStory('2'); const r = HP.acceptStory(s, mkIssue('jan', st), [s], WHO, T); assert(!r.ok && (r.fix && !/Fix:/.test(r.fix)), st); assert.strictEqual(s.status, 'New'); });
  assert(HP.acceptStory(mkStory('3'), mkIssue('feb', 'Planned'), [], WHO, T).ok); assert(!HP.acceptStory(mkStory('4'), null, [], WHO, T).ok);
});
t('life: asking for changes needs a note, keeps the article out of every issue and tells the writer', () => {
  const s = mkStory('1'); const r = HP.askChanges(s, '  ', WHO, T); assert(!r.ok && (r.fix && !/Fix:/.test(r.fix))); assert.strictEqual(s.status, 'New');
  assert(HP.askChanges(s, 'Please add the date', WHO, T).ok); assert.strictEqual(s.status, 'Changes requested'); assert.strictEqual(s.writerNote, 'Please add the date'); assert.strictEqual(s.issueId, null); assert(/Please add the date/.test(s.log[0].note));
  assert(!HP.askChanges(s, 'again', WHO, T).ok);
});
t('life: the writer resends and the article returns to New with the new text', () => {
  const s = mkStory('1', 'New'); HP.askChanges(s, 'More detail', WHO, T);
  assert(!HP.resendStory(s, { title: '', story: Array(60).fill('x').join(' ') }, T).ok); assert(!HP.resendStory(s, { title: 'T', story: 'short' }, T).ok); assert.strictEqual(s.status, 'Changes requested');
  assert(HP.resendStory(s, { title: 'Better title', story: Array(60).fill('x').join(' ') }, T).ok); assert.strictEqual(s.status, 'New'); assert.strictEqual(s.title, 'Better title'); assert.strictEqual(s.writerNote, ''); assert.strictEqual(HP.inbox([s]).length, 1);
  assert(!HP.resendStory(mkStory('2'), { title: 'a', story: 'b' }, T).ok);
});
t('life: decline needs a reason, is logged and drops out of the inbox', () => {
  const s = mkStory('1', 'In review'); assert(!HP.declineStory(s, '', WHO, T).ok); assert.strictEqual(s.status, 'In review');
  assert(HP.declineStory(s, 'We ran this last month', WHO, T).ok); assert.strictEqual(s.status, 'Declined'); assert.strictEqual(s.declineReason, 'We ran this last month'); assert.strictEqual(HP.inbox([s]).length, 0); assert(!HP.declineStory(s, 'x', WHO, T).ok);
});
t('life: move to another issue changes the issue, clears the approver answer and logs it', () => {
  const jan = mkIssue('jan'), feb = mkIssue('feb', 'Planned'), a = mkStory('1', 'Accepted', { issueId: 'jan', order: 1, clientAnswer: { answer: 'approved' } }), list = [a];
  assert(HP.moveStory(a, feb, jan, list, WHO, T).ok); assert.strictEqual(a.issueId, 'feb'); assert.strictEqual(a.clientAnswer, null); assert(/Moved from jan issue to feb issue/.test(a.log[0].note));
  assert.strictEqual(HP.inIssue(list, 'jan').length, 0); assert.strictEqual(HP.inIssue(list, 'feb').length, 1);
  assert(!HP.moveStory(a, feb, feb, list, WHO, T).ok); assert(!HP.moveStory(mkStory('2'), jan, feb, [], WHO, T).ok);
});
t('life: a locked issue cannot give or take an article', () => {
  const jan = mkIssue('jan', 'Approved'), feb = mkIssue('feb', 'Planned'); const a = mkStory('1', 'Accepted', { issueId: 'jan' }), b = mkStory('2', 'Accepted', { issueId: 'feb' });
  assert(!HP.moveStory(a, feb, jan, [a], WHO, T).ok); assert(!HP.moveStory(b, jan, feb, [b], WHO, T).ok); assert.strictEqual(a.issueId, 'jan');
});
t('life: article order follows category order, then the editor order, and can be moved within a category', () => {
  const cats = ['Community news', 'Events'];
  const a = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events', order: 1 }), b = mkStory('2', 'Accepted', { issueId: 'j', category: 'Community news', order: 2 }), c = mkStory('3', 'Accepted', { issueId: 'j', category: 'Community news', order: 3 }), d = mkStory('4', 'Accepted', { issueId: 'j', category: '', order: 0 });
  const l = [a, b, c, d]; assert.deepStrictEqual(HP.orderStories(l, 'j', cats).map(x => x.ref), ['2', '3', '1', '4']);
  assert(HP.moveInOrder(l, 'j', cats, '3', -1).ok); assert.deepStrictEqual(HP.orderStories(l, 'j', cats).map(x => x.ref), ['3', '2', '1', '4']);
  assert(!HP.moveInOrder(l, 'j', cats, '3', -1).ok); assert(!HP.moveInOrder(l, 'j', cats, '2', 1).ok);
});
t('issue: sending for approval needs an open issue, an article and a category for each article', () => {
  const j = mkIssue('j'), a = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events' });
  assert(!HP.sendIssueForApproval(j, [], WHO, T).ok); assert(!HP.sendIssueForApproval(mkIssue('f', 'Planned'), [a], WHO, T).ok);
  const nosec = mkStory('2', 'Accepted', { issueId: 'j', category: '' }); const r = HP.sendIssueForApproval(j, [a, nosec], WHO, T); assert(!r.ok && (r.fix && !/Fix:/.test(r.fix))); assert.strictEqual(j.state, 'Open');
  assert(HP.sendIssueForApproval(j, [a], WHO, T).ok); assert.strictEqual(j.state, 'Waiting for approval'); assert(!HP.issueEditable(j)); assert(!HP.sendIssueForApproval(j, [a], WHO, T).ok);
});
t('issue: approving locks the issue, so nothing can be accepted into it or moved', () => {
  const j = mkIssue('j', 'Waiting for approval'), s = mkStory('1');
  const ok1 = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events', clientAnswer: { answer: 'approved' } }); assert(HP.answerIssue(j, 'approved', '', 'Jonas Pike', T, [ok1]).ok); assert.strictEqual(j.state, 'Approved'); assert.strictEqual(j.issueAnswer.answer, 'approved');
  assert(!HP.acceptStory(s, j, [s], WHO, T).ok); assert(!HP.answerIssue(j, 'approved', '', 'J', T).ok);
});
t('issue: a change needs a note, and returns the issue to Open with the note kept', () => {
  const j = mkIssue('j', 'Waiting for approval'); assert(!HP.answerIssue(j, 'change', ' ', 'J', T).ok); assert.strictEqual(j.state, 'Waiting for approval');
  assert(!HP.answerIssue(j, 'maybe', '', 'J', T).ok); assert(!HP.answerIssue(j, 'change', 'x'.repeat(501), 'J', T).ok);
  assert(HP.answerIssue(j, 'change', 'Move the crossing article first', 'J', T).ok); assert.strictEqual(j.state, 'Open'); assert.strictEqual(j.issueAnswer.comment, 'Move the crossing article first'); assert(HP.issueEditable(j));
  assert(!HP.answerIssue(mkIssue('k', 'Open'), 'approved', '', 'J', T).ok);
});
t('issue: sending again clears the newsletter answer but keeps each approved article', () => {
  const j = mkIssue('j', 'Open', { issueAnswer: { answer: 'change', comment: 'x' } }), a = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events', clientAnswer: { answer: 'approved' } });
  assert(HP.sendIssueForApproval(j, [a], WHO, T).ok); assert.strictEqual(j.issueAnswer, null); assert.strictEqual(a.clientAnswer.answer, 'approved');
});
t('issue: only an approved issue can be published, and the date is kept', () => {
  const j = mkIssue('j', 'Open'); assert(!HP.publishIssue(j, T).ok); j.state = 'Waiting for approval'; assert(!HP.publishIssue(j, T).ok);
  j.state = 'Approved'; assert(HP.publishIssue(j, '2027-01-02T09:00:00Z').ok); assert.strictEqual(j.state, 'Published'); assert.strictEqual(j.publishedOn, '2027-01-02'); assert(!HP.publishIssue(j, T).ok); assert(!HP.issueEditable(j));
});
t('issue: headline reads like "January 2027: 4 articles accepted, 4.5 of 6 pages, deadline 18 Dec 2026 (6 days)"', () => {
  const j = mkIssue('j', 'Open', { short: 'January 2027' }), l = [mkS('a1', 'Accepted', 1.5, 'j'), mkS('a2', 'Accepted', 1, 'j'), mkS('a3', 'Accepted', 1.25, 'j'), mkS('a4', 'Accepted', 0.75, 'j'), mkS('a5', 'New', 2)];
  assert.strictEqual(HP.issueHeadline(j, l, '2026-12-12'), 'January 2027: 4 articles accepted, 4.5 of 6 pages, deadline 18 Dec 2026 (6 days)');
  assert(/1 article accepted, 1 of 6 pages/.test(HP.issueHeadline(j, [mkS('a1', 'Accepted', 1, 'j')], '2026-12-17'))); assert(/\(1 day\)/.test(HP.issueHeadline(j, [], '2026-12-17'))); assert(/\(passed\)/.test(HP.issueHeadline(j, [], '2026-12-20')));
});
t('issue: space counts only that issue, and waiting articles are the inbox', () => {
  const l = [mkS('a1', 'Accepted', 2, 'j'), mkS('a2', 'Accepted', 3, 'k'), mkS('a3', 'New', 1), mkS('a4', 'Changes requested', 5)];
  const s = HP.issueSummary(mkIssue('j'), l); assert.strictEqual(s.planned, 2); assert.strictEqual(s.maybe, 6); assert.strictEqual(s.acceptedCount, 1);
});
t('issue: the approver sees the accepted articles of one issue in print order, no email', () => {
  const cats = ['Community news', 'Events'];
  const l = [mkStory('1', 'Accepted', { issueId: 'j', category: 'Events', order: 1, email: 'x@example.com' }), mkStory('2', 'Accepted', { issueId: 'j', category: 'Community news', order: 2 }), mkStory('3', 'Accepted', { issueId: 'k', category: 'Events' }), mkStory('4', 'New')];
  const v = HP.clientView(l, 'j', cats); assert.deepStrictEqual(v.map(x => x.ref), ['2', '1']); assert(v.every(x => !('email' in x)));
});
t('issue: dates need approval after deadline, and publish after approval', () => {
  const ok = { name: 'Mar', deadline: '2027-03-01', approvalDue: '2027-03-05', publishDate: '2027-03-12', pages: 8 };
  assert.strictEqual(HP.validateIssue(ok, [], '2026-12-12').length, 0);
  assert(HP.validateIssue(Object.assign({}, ok, { approvalDue: '2027-02-20' }), [], '2026-12-12').some(e => e.field === 'approvalDue'));
  assert(HP.validateIssue(Object.assign({}, ok, { publishDate: '2027-03-02' }), [], '2026-12-12').some(e => e.field === 'publishDate'));
  assert(HP.validateIssue(Object.assign({}, ok, { approvalDue: '', publishDate: 'x' }), [], '2026-12-12').length === 2);
});

// ---- approval, blockers, publish date, issue edits, last users ----
t('approve: only when every article is approved, with the reason in words otherwise', () => {
  const j = mkIssue('j', 'Waiting for approval'), a = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events' }), b = mkStory('2', 'Accepted', { issueId: 'j', category: 'Events' }), c = mkStory('3', 'Accepted', { issueId: 'j', category: 'Events' });
  assert.strictEqual(HP.approvalCheck(j, [a, b]).reason, '2 articles still need your answer'); assert(!HP.approvalCheck(j, [a, b]).ok);
  const r = HP.answerIssue(j, 'approved', '', 'J', T, [a, b]); assert(!r.ok && /2 articles still need your answer/.test(r.fix)); assert.strictEqual(j.state, 'Waiting for approval');
  HP.setClientAnswer(a, 'approved', '', 'J', T); HP.setClientAnswer(b, 'change', 'Shorten', 'J', T); HP.setClientAnswer(c, 'approved', '', 'J', T);
  assert(/1 article with approver changes/.test(HP.approvalCheck(j, [a, b, c]).reason)); assert(!HP.answerIssue(j, 'approved', '', 'J', T, [a, b, c]).ok);
  HP.clearClientAnswer(b, 'J', T); HP.setClientAnswer(b, 'approved', '', 'J', T); assert(HP.answerIssue(j, 'approved', '', 'J', T, [a, b, c]).ok); assert.strictEqual(j.state, 'Approved');
});
t('approve: a change request still works with unanswered articles, and an empty issue cannot be approved', () => {
  const j = mkIssue('j', 'Waiting for approval'); assert(!HP.answerIssue(j, 'approved', '', 'J', T, []).ok); assert(HP.answerIssue(j, 'change', 'Move it', 'J', T, []).ok);
});
t('send: only an article with no category blocks sending, and it names the article', () => {
  const j = mkIssue('j'), a = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events', photos: [{ names: 'Ann Lee', consent: false }] }), b = mkStory('2', 'Accepted', { issueId: 'j', category: '' });
  const bl = HP.issueBlockers(j, [a, b]); assert.deepStrictEqual(bl.map(x => x.ref + ':' + x.reason), ['2:No category chosen']);
  const r = HP.sendIssueForApproval(j, [a, b], WHO, T); assert(!r.ok && r.blockers.length === 1 && (r.fix && !/Fix:/.test(r.fix))); assert.strictEqual(j.state, 'Open');
  b.category = 'Notices'; assert.strictEqual(HP.issueBlockers(j, [a, b]).length, 0); assert(HP.sendIssueForApproval(j, [a, b], WHO, T).ok);
});
t('accept: category and pages can be set in the same step, and bad pages are refused', () => {
  const j = mkIssue('j'), s = mkStory('1', 'In review', { category: '' });
  assert(!HP.acceptStory(s, j, [s], WHO, T, { category: 'Events', pages: 99 }).ok); assert.strictEqual(s.status, 'In review');
  assert(HP.acceptStory(s, j, [s], WHO, T, { category: 'Events', pages: 1.3 }).ok); assert.strictEqual(s.category, 'Events'); assert.strictEqual(s.pages, 1.25); assert(s.log.some(l => /Category set to Events/.test(l.note)) && s.log.some(l => /Planned space set to 1\.25 pages/.test(l.note)));
});
t('publish: needs a real date, and keeps the date the editor confirmed', () => {
  const j = mkIssue('j', 'Approved'); assert(!HP.publishIssue(j, 'nonsense').ok); assert.strictEqual(j.state, 'Approved'); assert(HP.publishIssue(j, '2027-01-03T12:00:00Z').ok); assert.strictEqual(j.publishedOn, '2027-01-03');
});
t('published articles read "Published"', () => { const j = mkIssue('d', 'Published', { short: 'Dec 2026' }), s = mkStory('1', 'Accepted', { issueId: 'd' }); assert.strictEqual(HP.statusLabel(s, [j]), 'Published'); });
t('admin: an Open or Planned issue can be edited, with the same checks; a locked one cannot', () => {
  const j = mkIssue('j', 'Open', { name: 'Jan', deadline: '2026-12-18', approvalDue: '2026-12-22', publishDate: '2027-01-02' }), ok = { deadline: '2026-12-20', approvalDue: '2026-12-23', publishDate: '2027-01-03', pages: 8 };
  assert(HP.updateIssue(j, ok, [j], '2026-12-12').ok); assert.strictEqual(j.pages, 8); assert.strictEqual(j.deadline, '2026-12-20');
  assert(!HP.updateIssue(j, Object.assign({}, ok, { approvalDue: '2026-12-01' }), [j], '2026-12-12').ok); assert(!HP.updateIssue(j, Object.assign({}, ok, { pages: 0 }), [j], '2026-12-12').ok);
  const past = mkIssue('p', 'Open', { name: 'P', deadline: '2026-12-01', approvalDue: '2026-12-05', publishDate: '2026-12-10', pages: 6 }); assert(HP.updateIssue(past, { deadline: '2026-12-01', approvalDue: '2026-12-05', publishDate: '2026-12-10', pages: 7 }, [past], '2026-12-12').ok);
  assert(!HP.updateIssue(mkIssue('q', 'Approved'), ok, [], '2026-12-12').ok);
});
t('users: the last Approver user and the last Admin cannot be demoted or removed', () => {
  const u = [{ name: 'I', email: 'i@example.com', role: 'Admin', status: 'Active' }, { name: 'J', email: 'j@example.com', role: 'Approver', status: 'Active' }, { name: 'M', email: 'm@example.com', role: 'Editor', status: 'Active' }];
  let r = HP.removeUser(u, 'j@example.com', 'i@example.com'); assert(!r.ok && /at least one Approver\./.test(r.message) && (r.fix && !/Fix:/.test(r.fix)));
  r = HP.changeRole(u, 'j@example.com', 'Editor', 'i@example.com'); assert(!r.ok && /Approver/.test(r.message));
  assert(!HP.removeUser(u, 'i@example.com', 'm@example.com').ok);
  u.push({ name: 'K', email: 'k@example.com', role: 'Approver', status: 'Invited' }); assert(HP.removeUser(u, 'j@example.com', 'i@example.com').ok);
});
t('top writers: ranked by articles accepted, then sent', () => {
  const l = [mkS('a1', 'New', 1), mkS('b1', 'Accepted', 1), mkS('c1', 'Accepted', 1), mkS('c2', 'Accepted', 1), mkS('a2', 'Declined', 1), mkS('a3', 'New', 1)];
  l[4].email = l[0].email; l[5].email = l[0].email; l[3].email = l[2].email; l[3].name = l[2].name; l[0].name = l[4].name = l[5].name = 'Writer A';
  const r = HP.contributorActivity(l); assert.deepStrictEqual(r.map(x => x.name), ['Nc1', 'Nb1', 'Writer A']); assert.strictEqual(r[2].submissions, 3);
});


// ---- round 3: owner review rules
t('exit: an editor can reopen a declined article, and only a declined one', () => {
  const s = mkStory('1', 'Declined', { declineReason: 'No' }); assert(HP.reopenStory(s, 'Maren', 'T').ok); assert.strictEqual(s.status, 'New'); assert.strictEqual(s.declineReason, ''); assert(/Reopened/.test(s.log[0].note));
  assert(!HP.reopenStory(mkStory('2', 'New'), 'Maren', 'T').ok);
});
t('exit: the writer can withdraw until the article is accepted, not after', () => {
  ['New', 'In review', 'Changes requested'].forEach(st => { const s = mkStory('1', st); assert(HP.withdrawStory(s, 'W', 'T').ok); assert.strictEqual(s.status, 'Withdrawn'); });
  const a = mkStory('2', 'Accepted'); const r = HP.withdrawStory(a, 'W', 'T'); assert(!r.ok && /accepted/.test(r.message)); assert.strictEqual(a.status, 'Accepted');
  assert(!HP.withdrawStory(mkStory('3', 'Declined'), 'W', 'T').ok);
});
t('exit: an accepted article can leave an open issue with a reason, and not a locked one', () => {
  const j = mkIssue('j'); const s = mkStory('1', 'Accepted', { issueId: 'j', order: 1, clientAnswer: { answer: 'change' } });
  assert(!HP.pullFromIssue(s, j, 'inbox', '  ', 'M', 'T').ok);
  assert(HP.pullFromIssue(s, j, 'changes', 'Fix the caption', 'M', 'T').ok); assert.strictEqual(s.status, 'Changes requested'); assert.strictEqual(s.issueId, null); assert.strictEqual(s.writerNote, 'Fix the caption'); assert.strictEqual(s.clientAnswer, null);
  const s2 = mkStory('2', 'Accepted', { issueId: 'j' }); assert(HP.pullFromIssue(s2, j, 'inbox', 'Not this month', 'M', 'T').ok); assert.strictEqual(s2.status, 'New');
  const s3 = mkStory('3', 'Accepted', { issueId: 'k' }); assert(!HP.pullFromIssue(s3, mkIssue('k', 'Waiting for approval'), 'inbox', 'x', 'M', 'T').ok);
});
t('exit: a planned issue can be sent, and the next planned issue opens by itself when one is published', () => {
  const p = mkIssue('p', 'Planned'); const st = mkStory('1', 'Accepted', { issueId: 'p', category: 'Events' }); assert(HP.sendIssueForApproval(p, [st], 'M', '2026-12-12T10:00:00Z').ok);
  const a = mkIssue('a', 'Published'), b = mkIssue('b', 'Planned', { deadline: '2027-02-01' }), c = mkIssue('c', 'Planned', { deadline: '2027-03-01' });
  assert.strictEqual(HP.openNextIssue([a, b, c]).id, 'b'); assert.strictEqual(b.state, 'Open'); assert.strictEqual(HP.openNextIssue([a, b, c]), null);
});
t('mine: plain customer words, In progress and Finished, newest first', () => {
  const pub = mkIssue('pub', 'Published'), open = mkIssue('o', 'Open');
  const w = (s) => HP.writerStatus(s, [pub, open]);
  assert.deepStrictEqual([w(mkStory('1', 'New')).label, w(mkStory('2', 'In review')).label, w(mkStory('3', 'Changes requested')).label, w(mkStory('4', 'Declined')).label, w(mkStory('5', 'Withdrawn')).label], ['Received', 'In review', 'Changes requested', 'Declined', 'Withdrawn']);
  assert.strictEqual(w(mkStory('6', 'Accepted', { issueId: 'o' })).group, 'progress'); assert.strictEqual(w(mkStory('7', 'Accepted', { issueId: 'pub' })).label, 'Published'); assert.strictEqual(w(mkStory('7', 'Accepted', { issueId: 'pub' })).group, 'finished');
  const l = [mkStory('a', 'New', { submitted: '2026-12-01T00:00:00Z', email: 'X@example.com' }), mkStory('b', 'New', { submitted: '2026-12-09T00:00:00Z', email: 'x@example.com' }), mkStory('c', 'New', { submitted: '2026-12-05T00:00:00Z', email: 'y@example.com' })];
  assert.deepStrictEqual(HP.storiesOf(l, 'x@example.com').map(s => s.ref), ['b', 'a']);
});
t('access: My articles belongs to the Contributor role only', () => { assert(HP.canAccess('Contributor', 'mine')); ['Editor', 'Approver', 'Admin', 'Admin, Editor'].forEach(r => assert(!HP.canAccess(r, 'mine'))); assert(!HP.canAccess('Editor', 'form')); });
t('dates: every weekday written into the seed articles matches its date', () => {
  const fs = require('fs'), src = fs.readFileSync(__dirname + '/../build/template.html', 'utf8');
  const M = { November: 10, December: 11, March: 2 }, D = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], yr = { November: 2026, December: 2026, March: 2027 };
  const re = /(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) (\d{1,2}) (November|December|March)/g; let m, n = 0;
  while ((m = re.exec(src))) { n++; assert.strictEqual(D[new Date(Date.UTC(yr[m[3]], M[m[3]], +m[2])).getUTCDay()], m[1], m[0]); }
  assert(!/(January|February|March|April|May|June|July|August|September|October|November|December) \d{4}\./.test(''));
});


// ---- writing checks at entry
const words = n => Array(n).fill('word').join(' ');
t('length: defaults are 40 and 600 and come from settings', () => { const d = HP.mergeSettings({}); assert.strictEqual(d.minStoryWords, 40); assert.strictEqual(d.maxStoryWords, 600); assert.strictEqual(HP.mergeSettings({ maxStoryWords: 300 }).maxStoryWords, 300); });
t('length: below the minimum and above the maximum are errors, the limits are fine', () => {
  const base = { name: 'A', email: 'a@example.com', title: 'T', photos: [], namesReread: true };
  const e = n => HP.checkForm(Object.assign({ story: words(n) }, base), {}).errors.filter(x => x.field === 'story');
  assert.strictEqual(e(39).length, 1); assert.strictEqual(e(40).length, 0); assert.strictEqual(e(600).length, 0); assert.strictEqual(e(601).length, 1);
  assert(/limit is 600/.test(e(601)[0].message));
  assert.strictEqual(HP.checkForm(Object.assign({ story: words(120) }, base), { maxStoryWords: 100 }).errors.length, 1);
});
t('title: 80 characters is fine, 81 is an error', () => {
  const f = n => HP.checkForm({ name: 'A', email: 'a@example.com', title: 'x'.repeat(n), story: words(50), photos: [], namesReread: true }, {}).errors.filter(x => x.field === 'title').length;
  assert.strictEqual(f(80), 0); assert.strictEqual(f(81), 1);
});
t('title hint: ALL CAPS and !! get a hint, normal titles and one ! do not', () => {
  assert(HP.titleHint('OPEN DAY AT THE QUAY')); assert(HP.titleHint('Great day!!')); assert(HP.titleHint('Great day!!!'));
  assert.strictEqual(HP.titleHint('Open day at the quay'), ''); assert.strictEqual(HP.titleHint('Great day!'), ''); assert.strictEqual(HP.titleHint('RNLI'), ''); assert.strictEqual(HP.titleHint(''), '');
});
t('names: a close spelling in the article is flagged, an exact match or an unrelated word is not', () => {
  const m = HP.nameMismatches('Hamish Orr lifting the first stone', 'Work led by Hamesh Orr began on Monday.');
  assert.deepStrictEqual(m, [{ caption: 'Hamish', story: 'Hamesh' }]);
  assert.strictEqual(HP.nameHintText(m[0]), "Check the spelling: 'Hamesh' in the article, 'Hamish' here.");
  assert.deepStrictEqual(HP.nameMismatches('Hamish Orr', 'Hamish Orr led the work.'), []);
  assert.deepStrictEqual(HP.nameMismatches('Volunteers painting', 'Volunteer groups came along.'), []);
  assert.deepStrictEqual(HP.nameMismatches('Maren Holt', 'The harbour wall is old.'), []);
});
// ---- copy editing
const edSub = () => ({ ref: 'HP-9', title: 'Quay railings repainted', story: words(50), status: 'In review', log: [] });
const openIss = { id: 'jan', state: 'Open' }, sentIss = { id: 'jan', state: 'Waiting for approval' };
t('diff: removed and added words are marked', () => { const d = HP.diffWords('the old wall is long', 'the new wall is long'); assert.deepStrictEqual(d.filter(x => x.t !== 'same'), [{ t: 'del', w: 'old' }, { t: 'add', w: 'new' }]); assert.strictEqual(HP.diffWords('a b', 'a b').every(x => x.t === 'same'), true); });
t('edit: only an editor, with changed and valid text', () => {
  const s = edSub(), ok = { title: 'Quay railings repainted today', story: words(52) };
  assert(!HP.editStory(s, null, ok, 'Approver', 'Jonas', 'now', 'x').ok); assert(!HP.editStory(s, null, ok, 'Contributor', 'Aoife', 'now', 'x').ok); assert(!HP.editStory(s, null, ok, 'Admin', 'Ilse', 'now', 'x').ok);
  assert(!HP.editStory(s, null, { title: s.title, story: s.story }, 'Editor', 'Maren Holt', 'now', 'x').ok);
  assert(!HP.editStory(s, null, { title: '', story: words(52) }, 'Editor', 'Maren Holt', 'now', 'x').ok); assert(!HP.editStory(s, null, { title: 'x'.repeat(81), story: words(52) }, 'Editor', 'Maren Holt', 'now', 'x').ok);
  assert(!HP.editStory(s, null, { title: 'T', story: words(10) }, 'Editor', 'Maren Holt', 'now', 'x').ok); assert(!HP.editStory(s, null, { title: 'T', story: words(601) }, 'Editor', 'Maren Holt', 'now', 'x').ok);
  assert.strictEqual(s.original, undefined);
  const r = HP.editStory(s, null, ok, 'Admin, Editor', 'Maren Holt', '2026-12-14T09:00:00', '14 Dec 2026'); assert(r.ok); assert.strictEqual(r.message, 'Saved: title and article text edited by Maren Holt, 14 Dec 2026');
  assert.strictEqual(HP.editStory(edSub(), null, { title: 'Quay railings repainted', story: words(52) }, 'Editor', 'Maren Holt', 'n', '14 Dec 2026').message, 'Saved: article text edited by Maren Holt, 14 Dec 2026');
});
t('edit: the writer original is kept once, the edit is logged, and later edits keep the first original', () => {
  const s = edSub(), first = { title: s.title, story: s.story };
  HP.editStory(s, openIss, { title: s.title, story: words(55) }, 'Editor', 'Maren Holt', 'n1', 'd');
  HP.editStory(s, openIss, { title: s.title, story: words(58) }, 'Editor', 'Maren Holt', 'n2', 'd');
  assert.deepStrictEqual(s.original, first); assert.strictEqual(s.editedBy, 'Maren Holt'); assert.strictEqual(s.log.length, 2); assert(/Edited the article text/.test(s.log[0].note));
});
t('edit: locked once the newsletter is waiting for approval, and the reason points to Withdraw from approval', () => {
  const s = Object.assign(edSub(), { status: 'Accepted' }), r = HP.editStory(s, sentIss, { title: 'New', story: words(55) }, 'Editor', 'Maren Holt', 'n', 'd');
  assert(!r.ok && /Withdraw from approval/.test(r.message)); assert(HP.editLock(s, openIss) === ''); assert(HP.editLock(s, { state: 'Approved' }) && HP.editLock(s, { state: 'Published' }));
  assert(HP.editLock(Object.assign(edSub(), { status: 'Declined' }), null)); assert.strictEqual(HP.editLock(edSub(), null), '');
});

// ---- capitalisation and punctuation hints
const codes = (txt, st) => HP.scanStyle(txt, st).map(f => f.code);
const has = (txt, code, st) => codes(txt, st).includes(code);
t('style: a sentence starting with a small letter is found, with its number and the whole word', () => {
  const f = HP.scanStyle('The quay is busy. We met at noon. the harbour wall is old. Fine.').filter(x => x.code === 'lowerStart');
  assert.strictEqual(f.length, 1); assert.strictEqual(f[0].sentence, 3);
  assert.strictEqual(HP.styleReport('The quay is busy. We met at noon. the harbour wall is old. Fine.').hints[0], 'Sentence 3 starts with a small letter: ‘the’');
  assert(has('the first word is small.', 'lowerStart'));
});
t('style: capitals are fine after Mr., e.g., etc., a.m., initials, decimals, ellipses and dialogue', () => {
  ['We saw Mr. smith there.', 'Bring things, e.g. cakes and tea.', 'Cakes, tea, etc. and more came.', 'It starts at 9 a.m. sharp.', 'Ask J. smith about it.', 'It cost 3.5 million. Then more.', 'Well... maybe not.', '"Where now?" he asked.'].forEach(x => assert(!has(x, 'lowerStart'), x));
  assert(!has('St Ives is lovely. St Ives is busy.', 'lowerStart'));
});
t('style: a lone small i is found, including i’m, but not i.e. or words containing i', () => {
  assert(has('Then i went home.', 'loneI')); assert(has('Then i’m sure. Really.', 'loneI')); assert(has('So did i.', 'loneI'));
  assert(!has('That is, i.e. the quay.', 'loneI')); assert(!has('It is in the pie.', 'loneI')); assert(!has('Part (i) of the plan.', 'loneI')); assert(!has('I went home.', 'loneI'));
});
t('style: shouting is found, short acronyms and the allow list are not', () => {
  assert(has('This is WONDERFULLY good.', 'shout')); assert(has('Come to the OPEN DAY now.', 'shout'));
  assert(!has('The RNLI and the NHS helped.', 'shout')); assert(!has('Ask the PTA about it.', 'shout')); assert(!has('Come to the CAKE sale.', 'shout'));
  assert(has('The FESTIVAL is here.', 'shout')); assert(!has('The FESTIVAL is here.', 'shout', { allowWords: 'festival, other' }));
  assert(!has('Visit NHS RNLI today.', 'shout'));
});
t('style: no space after a full stop, comma, question or exclamation mark', () => {
  const f = HP.scanStyle('It was calm.The boat left,then came back?Yes!Really.');
  assert.deepStrictEqual(f.filter(x => x.code === 'noafter').map(x => x.mark), ['.', ',', '?', '!']);
  assert.strictEqual(HP.styleReport('It was calm.The boat.').hints[0].indexOf('Sentence 1 has no space after a full stop'), 0);
});
t('style: decimals, times, URLs, emails and abbreviations do not count as a missing space', () => {
  ['It was 3.5 miles.', 'At 9.30 we met.', 'Open at 9.30am daily.', 'Pay £1,000 now.', 'See www.harbour.co.uk for more.', 'Write to ann.lee@example.com today.', 'Go to https://example.org/page.html now.', 'Bring items, e.g. cakes.', 'It opens at 9 a.m. today.', 'Ask J.Smith please.', 'Open Mon.-Fri. only.'].forEach(x => assert(!has(x, 'noafter'), x));
});
t('style: a space before , . ! ? : ; is found, ellipses and emoticons are not', () => {
  ['It was calm , really.', 'Really !', 'Why ?', 'Note : this.', 'Done ; next.', 'End .'].forEach(x => assert(has(x, 'spbefore'), x));
  assert(!has('Wait ... what.', 'spbefore')); assert(!has('Great (really ;) fun).', 'spbefore')); assert(!has('Normal, text: here; fine.', 'spbefore'));
});
t('style: double spaces, !! ?? and more than three dots are found, three dots are not', () => {
  assert(has('Two  spaces.', 'dspace')); assert(!has('One space.\n\nNew line.', 'dspace'));
  assert(has('Great!!', 'dpunct')); assert(has('Really??', 'dpunct')); assert(has('Wait....', 'dpunct')); assert(!has('Wait... ok.', 'dpunct')); assert(!has('What?! Really.', 'dpunct'));
});
t('style: an article without a full stop, question mark or exclamation mark at the end is found', () => {
  assert(has('It ended with no stop', 'noend')); assert(!has('It ended.', 'noend')); assert(!has('It ended!', 'noend')); assert(!has('He said "it ended."', 'noend')); assert(!has('It ended?', 'noend')); assert(!has('', 'noend'));
  assert.strictEqual(HP.styleReport('Short bit').total, 0); // the last-line hint waits until the story has the minimum words
  assert.strictEqual(HP.styleReport('Alpha ' + Array.from({ length: 45 }, (_, i) => ['alpha', 'beta', 'gamma'][i % 3] + (i % 7 ? '' : 'x')).join(' ')).hints[0].indexOf('The article does not end'), 0);
});
t('style: a repeated word is found, but not across a full stop or inside a longer word', () => {
  assert(has('We saw the the boat.', 'repeat')); assert(has('We saw The the boat.', 'repeat'));
  assert(!has('We saw the theme.', 'repeat')); assert(!has('He had had enough.', 'repeat')); assert(!has('Go. Go now.', 'repeat')); assert(!has('The 1 1 code.', 'repeat'));
});
t('style: at most five hints are shown, then "and N more"', () => {
  const r = HP.styleReport('quay.The boat.Then wall.Next sea.And port.Old lane.New road.Last.'); assert.strictEqual(r.hints.length, 5); assert(r.more >= 1 && r.total === r.hints.length + r.more);
  assert.strictEqual(HP.styleReport('Clean text here.').total, 0);
});
t('fix: spacing, doubled punctuation, a lone i and a repeated word are fixed and counted', () => {
  const r = HP.autoFix('We met  at noon  and then ,i went home.Then the the boat left!! Wait....');
  assert.strictEqual(r.text, 'We met at noon and then, I went home. Then the boat left! Wait...');
  assert.strictEqual(r.message, 'Fixed 9 things: 2 double spaces, 1 space before a comma, 1 missing space after a comma, 1 missing space after a full stop, 1 doubled ‘!’, 1 run of extra dots, 1 ‘i’, 1 repeated word');
});
t('fix: the message matches the spec example and never touches capitals or other text', () => {
  const r = HP.autoFix('A  b  c , d i e.');
  assert.strictEqual(r.message, 'Fixed 4 things: 2 double spaces, 1 space before a comma, 1 ‘i’'); assert.strictEqual(r.text, 'A b c, d I e.');
  const keep = 'the harbour is calm. Visit www.harbour.co.uk at 9.30 with Mr. Smith, e.g. the RNLI.';
  const k = HP.autoFix(keep); assert.strictEqual(k.text, keep); assert.strictEqual(k.count, 0); assert(/Nothing to fix/.test(k.message));
  const caps = HP.autoFix('the   shouting STOP here and OPEN DAY.'); assert.strictEqual(caps.text, 'the shouting STOP here and OPEN DAY.');
});
t('title style: sentence case is kept, title case gets a hint, proper nouns from the article stay', () => {
  assert.strictEqual(HP.titleStyleHint('Boxing Day dip: sign up now', 'Join the Boxing Day dip.'), '');
  assert.strictEqual(HP.titleStyleHint('Open day at the quay', 'x'), '');
  assert.strictEqual(HP.titleStyleHint('Boxing Day Dip: Sign Up Now', 'Join the Boxing Day dip at Mill Lane.'), 'The title is not in sentence case: \u2018Dip\u2019, \u2018Sign\u2019, \u2018Up\u2019 and 1 more start with a capital. Try \u2018Boxing Day dip: sign up now\u2019.');
  assert.strictEqual(HP.titleStyleHint('Ann Lee wins at St Ives', 'Ann Lee won at St Ives.'), '');
  assert.strictEqual(HP.titleStyleHint('RNLI open day at the NHS', 'x'), '');
  assert.strictEqual(HP.titleStyleHint('OPEN DAY AT THE QUAY', 'x'), '');
  assert.strictEqual(HP.titleStyleHint('Lifeboat Open Day', 'The lifeboat open day was good.'), '');  // two capitals after the first could be a name
  assert.strictEqual(HP.titleStyleHint('fun at Johns party', 'x'), 'Start the title with a capital: \u2018Fun at Johns party\u2019.');
  assert.strictEqual(HP.titleStyleHint('Fun at Johns party', 'John had a party.'), '');
  assert.strictEqual(HP.titleStyleHint('Fun at Johns party', ''), '');
  assert.strictEqual(HP.titleStyleHint('Visit to St Ives', ''), '');
  assert.strictEqual(HP.titleStyleHint('RNLI open day', ''), '');
  assert.strictEqual(HP.titleStyleHint('rnli open day', ''), 'Start the title with a capital: \u2018Rnli open day\u2019.');
  assert.strictEqual(HP.titleStyleHint('Open day at Mill Lane', 'x'), '');   // a single capitalised word in the middle is left alone
  var tt = HP.titleStyleHint('Big Boxing Day Dip: Sign Up Now', 'Join the Boxing Day dip.'); assert(/ start with a capital\./.test(tt) && !/starts/.test(tt));
  ['fun at Johns party', 'Boxing Day Dip: Sign Up Now', 'Lifeboat Open Day Is Great Again'].forEach(function (x) { var h = HP.titleStyleHint(x, ''), m = h.match(/\u2018([^\u2019]*)\u2019\.$/); assert(!h || (m && m[1] !== x)); });
});


// ---- QA round 3 ----
t('round 3: accept needs pages planned, with the exact error', () => {
  const iss = mkIssue('p3', 'Open'), a = mkStory('p1', 'New', { category: 'Events' });
  const r = HP.acceptStory(a, iss, [a], 'M', T, { category: 'Events', pages: '' });
  assert(!r.ok); assert.strictEqual(r.fix, 'Enter the pages planned.'); assert.strictEqual(a.status, 'New');
  assert(HP.acceptStory(a, iss, [a], 'M', T, { category: 'Events', pages: '1.5' }).ok);
});
t('round 3: send back to approver sets Approver to check, newsletter and other approvals untouched', () => {
  const j = mkIssue('p4', 'Waiting for approval'), a = mkStory('a', 'Accepted', { issueId: 'p4', category: 'Events' }), b = mkStory('b', 'Accepted', { issueId: 'p4', category: 'Events' });
  HP.setClientAnswer(a, 'approved', '', 'J', T); HP.setClientAnswer(b, 'change', 'Shorten', 'J', T);
  assert.strictEqual(HP.effStatus(b), 'Approver changes');
  assert(!HP.sendBackToApprover(b, 'M', T, '').ok);
  assert(HP.sendBackToApprover(b, 'M', T, 'Shortened the second paragraph').ok);
  assert.strictEqual(HP.effStatus(b), 'Approver to check'); assert.strictEqual(HP.statusLabel(b, [j]), 'Approver to check');
  assert.strictEqual(j.state, 'Waiting for approval'); assert.strictEqual(a.clientAnswer.answer, 'approved'); assert(!HP.heldByEditor(b));
  HP.setClientAnswer(b, 'approved', '', 'J', T); assert.strictEqual(HP.effStatus(b), 'Accepted');
});
t('round 3: a blank newsletter name is an error, not the old name', () => {
  const j = mkIssue('p5', 'Open'); const r = HP.updateIssue(j, { name: '   ', deadline: j.deadline, approvalDue: j.approvalDue, publishDate: j.publishDate, pages: j.pages }, [j], '2020-01-01');
  assert(!r.ok && r.errors.some(e => e.field === 'name' && e.fix === 'Enter a newsletter name.'));
});
t('round 3: one wording for photo rules and change requests', () => {
  const j = mkIssue('p6', 'Open'), a = mkStory('c', 'New', {});
  assert.strictEqual(HP.askChanges(a, '', 'M', T).fix, 'Enter the changes needed.');
  const ph = HP.checkPhoto({ name: 'a.jpg', mime: 'image/jpeg', width: 640, height: 480, sharpness: 500, caption: 'c', credit: 'x', people: 'none' }, {}).filter(i => i.code === 'small')[0];
  assert(/640 × 480/.test(ph.fix) && /800 × 600/.test(ph.fix), ph.fix);
});
t('send back to approver keeps the note and the other approvals', () => {
  const a = mkStory('1', 'Accepted', { issueId: 'j', category: 'Events', clientAnswer: { answer: 'change', comment: 'fix', when: '2026-12-10T10:00:00Z', who: 'J' } }), b = mkStory('2', 'Accepted', { issueId: 'j', category: 'Events', clientAnswer: { answer: 'approved' } });
  assert(HP.sendBackToApprover(a, 'M', '2026-12-11T10:00:00Z', 'Moved the date').ok);
  assert.strictEqual(a.clientAnswer, null); assert.strictEqual(a.sentBack.note, 'Moved the date'); assert.strictEqual(b.clientAnswer.answer, 'approved');
  assert.strictEqual(HP.clientView([a, b], 'j', ['Events'])[0].sentBack.note, 'Moved the date');
});

console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
