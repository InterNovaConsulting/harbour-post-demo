/**
 * The Harbour Post story portal: Apps Script version (demo build, made-up data).
 * Runs in the client's own Google account. Needs Checks.gs (shared check logic).
 *
 * One-off set-up: run setup() once from the editor. It makes the tracker Sheet and
 * the Drive folder, and remembers their ids.
 *
 * Two deployments of this one project (both run as the owner, so only the owner's Sheet and Drive are touched):
 *  1. "Form": access Anyone. Contributors need no login.
 *  2. "Team and client": access anyone with a Google account. The team and client pages only open for
 *     emails listed in the Settings tab, and refuse when the email is blank.
 *  Google says the signed-in email can be blank in some cases (see docs/FACTS.md). Test this with the
 *  real team accounts at hand-over. If an email shows blank, the page stays closed (it fails safe).
 */

var TABS = {
  subs: 'Submissions', log: 'Log', settings: 'Settings', users: 'Users', issues: 'Issues'
};
var SUB_HEADERS = ['Ref', 'Token', 'Submitted', 'Name', 'Email', 'Title', 'Story', 'Status', 'Photos', 'PhotoFlags', 'PossibleRepeatOf', 'FolderUrl', 'PhotosJson', 'ClientAnswer', 'ClientComment', 'ClientAnswerWhen', 'ClientAnswerBy', 'IssueId', 'Section', 'Pages', 'StoryOrder', 'DecisionNote', 'FlagsChecked', 'OriginalTitle', 'OriginalStory', 'EditedBy', 'EditedOn'];
var ISSUE_HEADERS = ['Id', 'Name', 'Label', 'Short', 'StoryDeadline', 'ClientApprovalDue', 'PublishDate', 'Pages', 'State', 'PublishedOn', 'SentOn', 'IssueAnswer', 'IssueComment', 'IssueAnswerWhen', 'IssueAnswerBy'];
var FIRST_ISSUES = [
  ['dec-2026', 'December 2026 newsletter', 'December 2026', 'Dec 2026', '2026-11-20', '2026-11-24', '2026-12-02', 6, 'Published', '2026-12-02', '', 'approved', '', '2026-11-24T10:00:00Z', 'Jonas Pike'],
  ['jan-2027', 'January 2027 newsletter', 'January 2027', 'Jan 2027', '2026-12-18', '2026-12-22', '2027-01-02', 6, 'Open', '', '', '', '', '', ''],
  ['feb-2027', 'February 2027 newsletter', 'February 2027', 'Feb 2027', '2027-01-15', '2027-01-19', '2027-02-01', 6, 'Planned', '', '', '', '', '', '']
];
var USER_HEADERS = ['Name', 'Email', 'Role', 'Status', 'LastActive'];
var LOG_HEADERS = ['When', 'Ref', 'Who', 'From', 'To', 'Note'];
var SETTING_ROWS = [
  ['submissionsOpen', 'TRUE', 'Off switch. FALSE closes the form.'],
  ['minWidth', 800, 'Smallest photo width in pixels'],
  ['minHeight', 600, 'Smallest photo height in pixels'],
  ['strictness', 'normal', 'Blur check: relaxed, normal or strict'],
  ['maxPhotos', 6, 'Most photos per article'],
  ['maxFileMB', 10, 'Biggest photo in MB'],
  ['minStoryWords', 40, 'Fewest words in an article'],
  ['maxStoryWords', 600, 'Most words in an article'],
  ['allowWords', '', 'Extra words that may be in capitals, comma separated'],
  ['sections', 'Community news, Events, Clubs and groups, Notices', 'Article categories, in print order']
];
// First users. The people who run setup() become the first Admin by editing this row, then use Users and access.
var FIRST_USERS = [['Ilse Verhoeven', 'ilse.verhoeven@example.com', 'Admin', 'Active', '']];

function setup() {
  var ss = SpreadsheetApp.create('Harbour Post tracker');
  var s1 = ss.getActiveSheet(); s1.setName(TABS.subs); s1.appendRow(SUB_HEADERS); s1.setFrozenRows(1);
  var s2 = ss.insertSheet(TABS.log); s2.appendRow(LOG_HEADERS); s2.setFrozenRows(1);
  var s3 = ss.insertSheet(TABS.settings); s3.appendRow(['Setting', 'Value', 'What it does']);
  SETTING_ROWS.forEach(function (r) { s3.appendRow(r); });
  var s4 = ss.insertSheet(TABS.users); s4.appendRow(USER_HEADERS); s4.setFrozenRows(1);
  FIRST_USERS.forEach(function (r) { s4.appendRow(r); });
  var s5 = ss.insertSheet(TABS.issues); s5.appendRow(ISSUE_HEADERS); s5.setFrozenRows(1);
  FIRST_ISSUES.forEach(function (r) { s5.appendRow(r); });
  var folder = DriveApp.createFolder('Harbour Post submissions');
  var props = PropertiesService.getScriptProperties();
  props.setProperty('SHEET_ID', ss.getId());
  props.setProperty('ROOT_FOLDER_ID', folder.getId());
  return { sheet: ss.getUrl(), folder: folder.getUrl() };
}

function sheet_(name) {
  var id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  if (!id) throw new Error('Not set up yet. Run setup() once.');
  return SpreadsheetApp.openById(id).getSheetByName(name);
}

function getSettings_() {
  var rows = sheet_(TABS.settings).getDataRange().getValues(), o = {};
  rows.slice(1).forEach(function (r) { if (r[0]) o[r[0]] = r[1]; });
  var s = HP.mergeSettings(o);
  return s;
}
function who_() { return String(Session.getActiveUser().getEmail() || '').toLowerCase(); }

/** The signed-in person's role, read from the Users tab on EVERY call. The page is never trusted.
 *  A blank email, an unknown email or a removed user gets null (fails closed). Contributors have no sign-in. */
function users_() {
  return sheet_(TABS.users).getDataRange().getValues().slice(1).map(function (r) { return { name: r[0], email: r[1], role: r[2], status: r[3], lastActive: r[4] }; });
}
function role_() { var w = who_(); return w ? HP.roleOf(users_(), w) : null; }
function require_(view) { if (!HP.canAccess(role_() || 'Contributor', view)) throw new Error('Not allowed.'); }
function isTeam_() { return HP.canAccess(role_() || 'Contributor', 'team'); }
function isClient_() { return HP.canAccess(role_() || 'Contributor', 'client'); }

function doGet(e) {
  var page = (e && e.parameter && e.parameter.page) || 'form';
  var file = { form: 'Form', team: 'Team', client: 'Client' }[page] || 'Form';
  if (page === 'team' && !isTeam_()) return deny_();
  if (page === 'client' && !isClient_()) return deny_();
  if (page !== 'form') touch_();
  var t = HtmlService.createTemplateFromFile(file);
  t.settings = page === 'form' ? publicSettings_() : {};
  return t.evaluate().setTitle('The Harbour Post').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}
function deny_() {
  return HtmlService.createHtmlOutput('<p style="font-family:sans-serif">You don\'t have access to this. Ask your admin.</p>');
}
function include(name) { return HtmlService.createHtmlOutputFromFile(name).getContent(); }
function publicSettings_() {
  return getSettings_();
}

/** Called from the form. payload = { token, name, email, title, story, namesReread, photos:[{name,mime,size,width,height,sharpness,caption,credit,people,names,data(base64)}]; people is 'none' or 'agreed' and is required for every photo } */
function submitStory(payload) {
  var settings = getSettings_();
  var form = {
    name: payload.name, email: payload.email, title: payload.title, story: payload.story, namesReread: !!payload.namesReread,
    photos: (payload.photos || []).map(function (p) {
      return { name: p.name, mime: p.mime, size: p.size, width: p.width, height: p.height, sharpness: p.sharpness, caption: p.caption, names: p.names, credit: p.credit, people: p.people };
    })
  };
  var check = HP.checkForm(form, settings);
  if (!check.canSubmit) return { ok: false, errors: check.errors };
  if (!payload.token || String(payload.token).length < 8) return { ok: false, errors: [{ message: 'Something went wrong with the form.', fix: 'Fix: reload the page and try again.' }] };

  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) {
      if (rows[i][1] === payload.token) return { ok: true, ref: rows[i][0], duplicate: true }; // double click or retry
    }
    var now = new Date().toISOString();
    var ref = HP.makeReference(now, rows.length); // header row counts as 1, so first story is 0001
    var existing = rows.slice(1).map(function (r) { return { ref: r[0], email: r[4], title: r[5], story: r[6] }; });
    var repeats = HP.findRepeats({ ref: ref, email: form.email, title: form.title, story: form.story }, existing);

    var root = DriveApp.getFolderById(PropertiesService.getScriptProperties().getProperty('ROOT_FOLDER_ID'));
    var folder = root.createFolder(ref + ' ' + HP.safeFolderName(form.title));
    var meta = [];
    (payload.photos || []).forEach(function (p, n) {
      var blob = Utilities.newBlob(Utilities.base64Decode(p.data), p.mime, (n + 1) + '-' + HP.safeFolderName(p.name));
      folder.createFile(blob);
      meta.push({ name: p.name, width: p.width, height: p.height, sharpness: p.sharpness, caption: p.caption, people: p.people, names: p.people === 'none' ? 'No people' : HP.parseNames(p.names).join(', '), credit: HP.clean(p.credit), consent: p.people === 'agreed' });
    });
    var flags = check.flags.join('; ');
    sh.appendRow([ref, payload.token, now, HP.safeCell(HP.clean(form.name)), HP.safeCell(HP.clean(form.email)), HP.safeCell(HP.clean(form.title)), HP.safeCell(form.story),
      'New', meta.length, flags, repeats.join(', '), folder.getUrl(), JSON.stringify(meta)]);
    sheet_(TABS.log).appendRow([now, ref, 'System', '', 'New']);
    return { ok: true, ref: ref, repeats: repeats };
  } finally { lock.releaseLock(); }
}

function rowToSub_(r) {
  var meta = []; try { meta = JSON.parse(r[12] || '[]'); } catch (e) { meta = []; }
  return { ref: r[0], token: r[1], submitted: r[2], name: r[3], email: r[4], title: r[5], story: r[6], status: r[7], photoCount: r[8], flags: r[9] ? String(r[9]).split('; ') : [], repeats: r[10] ? String(r[10]).split(', ') : [], folderUrl: r[11], photos: meta,
    clientAnswer: r[13] ? { answer: r[13], comment: r[14] || '', when: r[15], who: r[16] } : null,
    issueId: r[17] || null, category: r[18] || '', pages: r[19] ? Number(r[19]) : undefined, order: r[20] ? Number(r[20]) : 0, decisionNote: r[21] || '', flagsChecked: r[22] === true || r[22] === 'TRUE',
    original: r[23] || r[24] ? { title: r[23] || '', story: r[24] || '' } : null, editedBy: r[25] || '', editedOn: r[26] || '' };
}
function sections_() { return String(getSettings_().sections || '').split(',').map(function (x) { return HP.clean(x); }).filter(Boolean); }
function issueFromRow_(r) {
  return { id: r[0], name: r[1], label: r[2], short: r[3], deadline: r[4], approvalDue: r[5], publishDate: r[6], pages: Number(r[7]), state: r[8], publishedOn: r[9] || '', sentOn: r[10] || '',
    issueAnswer: r[11] ? { answer: r[11], comment: r[12] || '', when: r[13], who: r[14] } : null };
}
function issues_() { return sheet_(TABS.issues).getDataRange().getValues().slice(1).map(issueFromRow_); }
function allSubs_() { return sheet_(TABS.subs).getDataRange().getValues().slice(1).map(rowToSub_); }
function writeIssue_(issue) {
  var sh = sheet_(TABS.issues), rows = sh.getDataRange().getValues(), i, a = issue.issueAnswer;
  for (i = 1; i < rows.length; i++) if (rows[i][0] === issue.id) {
    sh.getRange(i + 1, 9, 1, 7).setValues([[issue.state, issue.publishedOn || '', issue.sentOn || '', a ? a.answer : '', a ? HP.safeCell(a.comment) : '', a ? a.when : '', a ? a.who : '']]); return;
  }
}
/** Writes one story back, and any log lines the shared code added. */
function writeSub_(sub, logBefore) {
  var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i, a = sub.clientAnswer;
  for (i = 1; i < rows.length; i++) if (rows[i][0] === sub.ref) {
    sh.getRange(i + 1, 8).setValue(sub.status);
    sh.getRange(i + 1, 14, 1, 4).setValues([[a ? a.answer : '', a ? HP.safeCell(a.comment) : '', a ? a.when : '', a ? a.who : '']]);
    sh.getRange(i + 1, 18, 1, 6).setValues([[sub.issueId || '', sub.category || '', sub.pages || '', sub.order || '', HP.safeCell(sub.writerNote || sub.declineReason || ''), sub.flagsChecked ? 'TRUE' : '']]);
    sh.getRange(i + 1, 24, 1, 4).setValues([[sub.original ? HP.safeCell(sub.original.title) : '', sub.original ? HP.safeCell(sub.original.story) : '', HP.safeCell(sub.editedBy || ''), sub.editedOn || '']]);
    if (sub.photos) sh.getRange(i + 1, 13).setValue(JSON.stringify(sub.photos));
    break;
  }
  (sub.log || []).slice(logBefore || 0).forEach(function (l) { sheet_(TABS.log).appendRow([l.when, sub.ref, l.who, l.from || '', l.to || '', HP.safeCell(l.note || '')]); });
}
function findSub_(ref) {
  var all = allSubs_(), i; for (i = 0; i < all.length; i++) if (all[i].ref === ref) { all[i].log = []; all[i].writerNote = all[i].status === 'Changes requested' ? all[i].decisionNote : ''; return { sub: all[i], all: all }; }
  return null;
}
function locked_(fn) { var lock = LockService.getScriptLock(); lock.waitLock(30000); try { return fn(); } finally { lock.releaseLock(); } }
var NOT_FOUND_ = { ok: false, message: 'No article with that reference.' };

function listForTeam() {
  require_('team');
  var logs = sheet_(TABS.log).getDataRange().getValues().slice(1);
  return allSubs_().map(function (s) {
    s.log = logs.filter(function (l) { return l[1] === s.ref; }).map(function (l) { return { when: l[0], who: l[2], from: l[3], to: l[4], note: l[5] || '' }; });
    return s;
  });
}
function listIssues() { if (!isTeam_() && !isClient_()) throw new Error('Not allowed.'); return issues_(); }

/** The client team sees one issue at a time: the one sent for approval, else the approved one. Accepted stories only, in print order, no email. */
function listForClient(issueId) {
  if (!isClient_()) throw new Error('Not allowed.');
  var list = issues_(), is = list.filter(function (i) { return i.id === issueId; })[0] ||
    list.filter(function (i) { return i.state === 'Sent for approval'; })[0] || list.filter(function (i) { return i.state === 'Approved'; })[0] || list.filter(function (i) { return i.state === 'Open'; })[0];
  if (!is) return { issue: null, stories: [] };
  return { issue: is, stories: HP.clientView(allSubs_(), is.id, sections_()) };
}

// Only the Client team role can answer. Admin can preview the client view but not answer.
function isClientOnly_() { return HP.hasRole(role_(), 'Client team'); }

/** answer: 'approved' or 'change'. A change needs a comment. Stored on the story row and written to the Log tab. */
function setClientAnswer(ref, answer, comment) {
  if (!isClientOnly_()) throw new Error('Only the client team can answer.');
  return locked_(function () {
    var f = findSub_(ref); if (!f) return NOT_FOUND_;
    var is = issues_().filter(function (i) { return i.id === f.sub.issueId; })[0];
    if (!is || (is.state !== 'Open' && is.state !== 'Sent for approval')) return { ok: false, message: 'This newsletter is locked.', fix: '' };
    var res = HP.setClientAnswer(f.sub, answer, comment, who_(), new Date().toISOString());
    if (!res.ok) return res;
    writeSub_(f.sub, 0); return { ok: true };
  });
}

/** Lets the client change their mind about one story. Clears the answer and logs it. */
function clearClientAnswer(ref) {
  if (!isClientOnly_()) throw new Error('Only the client team can answer.');
  return locked_(function () {
    var f = findSub_(ref); if (!f) return NOT_FOUND_;
    var is = issues_().filter(function (i) { return i.id === f.sub.issueId; })[0];
    if (!is || (is.state !== 'Open' && is.state !== 'Sent for approval')) return { ok: false, message: 'This newsletter is locked.', fix: '' };
    var res = HP.clearClientAnswer(f.sub, who_(), new Date().toISOString());
    if (!res.ok) return res;
    writeSub_(f.sub, 0); return { ok: true };
  });
}

/** Editor decisions. action: 'review', 'accept' (arg = issue id), 'changes' (arg = note), 'decline' (arg = reason), 'move' (arg = issue id), 'reopen' (a declined story goes back to New), 'pull' (arg = reason, opts.mode = 'inbox' or 'changes': takes an accepted story out of an open issue). */
function decide(ref, action, arg, opts) {
  require_('team');
  return locked_(function () {
    var f = findSub_(ref); if (!f) return NOT_FOUND_;
    var sub = f.sub, now = new Date().toISOString(), list = issues_(), res;
    var pick = function (id) { return list.filter(function (i) { return i.id === id; })[0]; };
    if (action === 'review') res = HP.openForReview(sub, who_(), now);
    else if (action === 'accept') res = HP.acceptStory(sub, pick(arg), f.all, who_(), now, opts && { category: opts.category, pages: opts.pages });
    else if (action === 'changes') res = HP.askChanges(sub, arg, who_(), now);
    else if (action === 'decline') res = HP.declineStory(sub, arg, who_(), now);
    else if (action === 'move') res = HP.moveStory(sub, pick(arg), pick(sub.issueId), f.all, who_(), now);
    else if (action === 'reopen') res = HP.reopenStory(sub, who_(), now);
    else if (action === 'pull') res = HP.pullFromIssue(sub, pick(sub.issueId), opts && opts.mode, arg, who_(), now);
    else res = { ok: false, message: 'Unknown action.' };
    if (!res.ok) return res;
    writeSub_(sub, 0); return { ok: true };
  });
}
/** Section and planned pages for a story that is still in the Inbox or in an issue that is not locked. */
function setSectionAndPages(ref, category, pages) {
  require_('team');
  return locked_(function () {
    var f = findSub_(ref); if (!f) return NOT_FOUND_;
    var sub = f.sub, is = list_(sub.issueId);
    if (sub.status === 'Declined' || (sub.status === 'Accepted' && !HP.issueEditable(is))) return { ok: false, message: 'This article is locked.', fix: '' };
    if (category && sections_().indexOf(category) < 0) return { ok: false, message: 'Unknown category.', fix: 'Fix: choose a category from the list.' };
    var p = Math.round(Number(pages) * 4) / 4;
    if (pages !== '' && pages != null && !(p >= 0.25 && p <= 20)) return { ok: false, message: 'Pages must be from 0.25 to 20.', fix: 'Fix: type a number such as 1.5.' };
    sub.category = category || ''; if (pages !== '' && pages != null) sub.pages = p;
    writeSub_(sub, 0); return { ok: true };
  });
}
/** An editor copy-edits the title and text. The writer's original is kept. Refused for anyone but an editor, and once the newsletter is with the client. */
function editStory(ref, title, story) {
  require_('team');
  return locked_(function () {
    var f = findSub_(ref); if (!f) return NOT_FOUND_;
    var sub = f.sub, is = list_(sub.issueId), now = new Date().toISOString();
    var r = HP.editStory(sub, is, { title: title, story: story }, role_(), who_(), now, Utilities.formatDate(new Date(), 'UTC', 'd MMM yyyy'), getSettings_());
    if (!r.ok) return r;
    var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) if (rows[i][0] === ref) sh.getRange(i + 1, 6, 1, 2).setValues([[HP.safeCell(sub.title), HP.safeCell(sub.story)]]);
    writeSub_(sub, 0); return r;
  });
}
function list_(id) { return issues_().filter(function (i) { return i.id === id; })[0]; }
function moveInOrder(ref, dir) {
  require_('team');
  return locked_(function () {
    var f = findSub_(ref); if (!f) return NOT_FOUND_;
    if (!HP.issueEditable(list_(f.sub.issueId))) return { ok: false, message: 'This newsletter is locked.', fix: '' };
    var r = HP.moveInOrder(f.all, f.sub.issueId, sections_(), ref, dir < 0 ? -1 : 1); if (!r.ok) return r;
    f.all.forEach(function (s) { if (s.issueId === f.sub.issueId && s.status === 'Accepted') writeSub_(s, 0); });
    return { ok: true };
  });
}
/** Admin only: dates and pages of an issue that is still Planned or Open. */
function updateIssue(issueId, ch) {
  require_('admin');
  return locked_(function () {
    var is = list_(issueId); if (!is) return { ok: false, message: 'No such newsletter.' };
    var r = HP.updateIssue(is, ch, issues_(), new Date().toISOString().slice(0, 10)); if (!r.ok) return r;
    var sh = sheet_(TABS.issues), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) if (rows[i][0] === issueId) sh.getRange(i + 1, 5, 1, 4).setValues([[is.deadline, is.approvalDue, is.publishDate, is.pages]]);
    sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', is.name + ': dates or pages changed']); return { ok: true };
  });
}
function sendIssueForApproval(issueId) {
  require_('team');
  return locked_(function () {
    var is = list_(issueId); if (!is) return { ok: false, message: 'No such newsletter.' };
    var all = allSubs_(), r = HP.sendIssueForApproval(is, all, who_(), new Date().toISOString()); if (!r.ok) return r;
    writeIssue_(is); HP.inIssue(all, issueId).forEach(function (s) { writeSub_(s, 0); });
    sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', 'Sent ' + is.name + ' for approval']); return { ok: true };
  });
}
/** The editor takes an issue back from the client. A reason is needed. It is logged with who and when. */
function takeBackFromClient(issueId, reason) {
  require_('team');
  return locked_(function () {
    var is = list_(issueId); if (!is) return { ok: false, message: 'No such newsletter.' };
    var r = HP.takeBackFromClient(is, reason, who_(), new Date().toISOString()); if (!r.ok) return r;
    writeIssue_(is); sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', is.name + ': taken back from the client. ' + HP.safeCell(is.takenBack.reason)]); return { ok: true };
  });
}
/** Only the client team. answer: 'approved' locks the issue. 'change' needs a note and returns it to Open. */
function answerIssue(issueId, answer, comment) {
  if (!isClientOnly_()) throw new Error('Only the client team can answer.');
  return locked_(function () {
    var is = list_(issueId); if (!is) return { ok: false, message: 'No such newsletter.' };
    var r = HP.answerIssue(is, answer, comment, who_(), new Date().toISOString(), allSubs_()); if (!r.ok) return r;
    writeIssue_(is); sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', is.name + ': ' + (answer === 'approved' ? 'approved and locked' : 'client asked for a change: ' + HP.safeCell(HP.clean(comment)))]); return { ok: true };
  });
}
function publishIssue(issueId, publishDate) {
  require_('team');
  return locked_(function () {
    var is = list_(issueId); if (!is) return { ok: false, message: 'No such newsletter.' };
    var r = HP.publishIssue(is, (publishDate || new Date().toISOString().slice(0, 10)) + 'T12:00:00Z'); if (!r.ok) return r;
    writeIssue_(is); sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', is.name + ': published']); return { ok: true };
  });
}
/** The writer's private link carries the story token. No sign-in. Only works while the story is in "Changes requested". */
function resendStory(ref, token, title, story) {
  return locked_(function () {
    var f = findSub_(ref); if (!f || !token || f.sub.token !== token) return { ok: false, message: 'This link is not in use.', fix: '' };
    var sub = f.sub, r = HP.resendStory(sub, { title: title, story: story, settings: getSettings_() }, new Date().toISOString()); if (!r.ok) return r;
    var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) if (rows[i][0] === ref) sh.getRange(i + 1, 6, 1, 2).setValues([[HP.safeCell(sub.title), HP.safeCell(sub.story)]]);
    writeSub_(sub, 0); return { ok: true };
  });
}

/** The writer takes a story back before it is accepted. Same private link as resendStory. */
function withdrawStory(ref, token) {
  return locked_(function () {
    var f = findSub_(ref); if (!f || !token || f.sub.token !== token) return { ok: false, message: 'This link is not in use.', fix: '' };
    var r = HP.withdrawStory(f.sub, f.sub.name, new Date().toISOString()); if (!r.ok) return r;
    writeSub_(f.sub, 0); return { ok: true };
  });
}

/* ---------- Users and access (Admin only, checked on every call) ---------- */
function listUsers() { require_('users'); return users_(); }

function inviteUser(u) {
  require_('users');
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    var all = users_(), r = HP.inviteUser(all, u, new Date().toISOString());
    if (!r.ok) return r;
    sheet_(TABS.users).appendRow([HP.safeCell(r.user.name), HP.safeCell(r.user.email), r.user.role, r.user.status, '']);
    sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', 'Invited ' + HP.safeCell(r.user.email) + ' as ' + r.user.role]);
    return { ok: true };
  } finally { lock.releaseLock(); }
}
function setUserRole(email, role) { return changeUser_(email, function (all) { return HP.changeRole(all, email, role, who_()); }, 'Role set to ' + role); }
function removeUser(email) { return changeUser_(email, function (all) { return HP.removeUser(all, email, who_()); }, 'Removed'); }
function changeUser_(email, fn, note) {
  require_('users');
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    var all = users_(), r = fn(all);
    if (!r.ok) return r;
    var rows = sheet_(TABS.users).getDataRange().getValues(), i, u = HP.findUser(all, email);
    for (i = 1; i < rows.length; i++) {
      if (String(rows[i][1]).toLowerCase() === String(email).toLowerCase()) { sheet_(TABS.users).getRange(i + 1, 3, 1, 2).setValues([[u.role, u.status]]); break; }
    }
    sheet_(TABS.log).appendRow([new Date().toISOString(), '', who_(), '', '', HP.safeCell(email) + ': ' + note]);
    return { ok: true };
  } finally { lock.releaseLock(); }
}
/** Records the last time a signed-in user opened a page. */
function touch_() {
  var w = who_(); if (!w) return;
  var rows = sheet_(TABS.users).getDataRange().getValues(), i;
  for (i = 1; i < rows.length; i++) if (String(rows[i][1]).toLowerCase() === w && rows[i][3] !== 'Removed') { sheet_(TABS.users).getRange(i + 1, 4, 1, 2).setValues([['Active', new Date().toISOString()]]); return; }
}
