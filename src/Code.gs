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
  subs: 'Submissions', log: 'Log', settings: 'Settings'
};
var SUB_HEADERS = ['Ref', 'Token', 'Submitted', 'Name', 'Email', 'Title', 'Story', 'Status', 'Photos', 'PhotoFlags', 'PossibleRepeatOf', 'FolderUrl', 'PhotosJson', 'ClientAnswer', 'ClientComment', 'ClientAnswerWhen', 'ClientAnswerBy'];
var LOG_HEADERS = ['When', 'Ref', 'Who', 'From', 'To', 'Note'];
var SETTING_ROWS = [
  ['submissionsOpen', 'TRUE', 'Off switch. FALSE closes the form.'],
  ['minWidth', 800, 'Smallest photo width in pixels'],
  ['minHeight', 600, 'Smallest photo height in pixels'],
  ['strictness', 'normal', 'Blur check: relaxed, normal or strict'],
  ['maxPhotos', 6, 'Most photos per story'],
  ['maxFileMB', 10, 'Biggest photo in MB'],
  ['minStoryWords', 40, 'Fewest words in a story'],
  ['maxStoryWords', 800, 'Most words in a story'],
  ['teamEmails', 'sam.calder@example.com, rhea.lindqvist@example.com', 'Who can open the team page (comma separated)'],
  ['clientEmails', 'editor@client.example.com', 'Who can open the client page (comma separated)']
];

function setup() {
  var ss = SpreadsheetApp.create('Harbour Post tracker');
  var s1 = ss.getActiveSheet(); s1.setName(TABS.subs); s1.appendRow(SUB_HEADERS); s1.setFrozenRows(1);
  var s2 = ss.insertSheet(TABS.log); s2.appendRow(LOG_HEADERS); s2.setFrozenRows(1);
  var s3 = ss.insertSheet(TABS.settings); s3.appendRow(['Setting', 'Value', 'What it does']);
  SETTING_ROWS.forEach(function (r) { s3.appendRow(r); });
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
  s.teamEmails = list_(o.teamEmails); s.clientEmails = list_(o.clientEmails);
  return s;
}
function list_(v) { return String(v || '').split(/[,;\s]+/).map(function (x) { return x.toLowerCase(); }).filter(Boolean); }

function who_() { return String(Session.getActiveUser().getEmail() || '').toLowerCase(); }
// Fails closed: a blank email (not signed in) never matches.
function isTeam_() { var w = who_(); return !!w && getSettings_().teamEmails.indexOf(w) >= 0; }
function isClient_() { var w = who_(); return !!w && (getSettings_().clientEmails.indexOf(w) >= 0 || isTeam_()); }

function doGet(e) {
  var page = (e && e.parameter && e.parameter.page) || 'form';
  var file = { form: 'Form', team: 'Team', client: 'Client' }[page] || 'Form';
  if (page === 'team' && !isTeam_()) return deny_();
  if (page === 'client' && !isClient_()) return deny_();
  var t = HtmlService.createTemplateFromFile(file);
  t.settings = page === 'form' ? publicSettings_() : {};
  return t.evaluate().setTitle('The Harbour Post').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}
function deny_() {
  return HtmlService.createHtmlOutput('<p style="font-family:sans-serif">This page is for the Harbour Post team. Please sign in with the Google account the team shared it with.</p>');
}
function include(name) { return HtmlService.createHtmlOutputFromFile(name).getContent(); }
function publicSettings_() {
  var s = getSettings_(); delete s.teamEmails; delete s.clientEmails; return s;
}

/** Called from the form. payload = { token, name, email, title, story, namesReread, photos:[{name,mime,size,width,height,sharpness,caption,credit,names,consent,blurConfirmed,data(base64)}] } */
function submitStory(payload) {
  var settings = getSettings_();
  var form = {
    name: payload.name, email: payload.email, title: payload.title, story: payload.story, namesReread: !!payload.namesReread,
    photos: (payload.photos || []).map(function (p) {
      return { name: p.name, mime: p.mime, size: p.size, width: p.width, height: p.height, sharpness: p.sharpness, caption: p.caption, names: p.names, credit: p.credit, consent: !!p.consent, blurConfirmed: !!p.blurConfirmed };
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
      meta.push({ name: p.name, width: p.width, height: p.height, sharpness: p.sharpness, caption: p.caption, names: HP.parseNames(p.names).join(', '), credit: HP.clean(p.credit), consent: !!p.consent, blurConfirmed: !!p.blurConfirmed });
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
  return { ref: r[0], submitted: r[2], name: r[3], email: r[4], title: r[5], story: r[6], status: r[7], photoCount: r[8], flags: r[9] ? String(r[9]).split('; ') : [], repeats: r[10] ? String(r[10]).split(', ') : [], folderUrl: r[11], photos: meta,
    clientAnswer: r[13] ? { answer: r[13], comment: r[14] || '', when: r[15], who: r[16] } : null };
}

function listForTeam() {
  if (!isTeam_()) throw new Error('Not allowed.');
  var logs = sheet_(TABS.log).getDataRange().getValues().slice(1);
  return sheet_(TABS.subs).getDataRange().getValues().slice(1).map(function (r) {
    var s = rowToSub_(r);
    s.log = logs.filter(function (l) { return l[1] === s.ref; }).map(function (l) { return { when: l[0], who: l[2], from: l[3], to: l[4], note: l[5] || '' }; });
    return s;
  });
}

function listForClient() {
  if (!isClient_()) throw new Error('Not allowed.');
  var all = sheet_(TABS.subs).getDataRange().getValues().slice(1).map(rowToSub_);
  return HP.clientView(all); // Selected only, no email
}

// Only people on the clientEmails list can answer. Team emails can look but not answer (fails closed on a blank email).
function isClientOnly_() { var w = who_(); return !!w && getSettings_().clientEmails.indexOf(w) >= 0; }

/** answer: 'approved' or 'change'. A change needs a comment. Stored on the story row and written to the Log tab. */
function setClientAnswer(ref, answer, comment) {
  if (!isClientOnly_()) throw new Error('Only the client team can answer.');
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) {
      if (rows[i][0] === ref) {
        var sub = { status: rows[i][7], log: [] }, now = new Date().toISOString();
        var res = HP.setClientAnswer(sub, answer, comment, who_(), now);
        if (!res.ok) return res;
        sh.getRange(i + 1, 14, 1, 4).setValues([[answer, HP.safeCell(sub.clientAnswer.comment), now, who_()]]);
        sheet_(TABS.log).appendRow([now, ref, who_(), '', '', HP.safeCell(sub.log[0].note)]);
        return { ok: true };
      }
    }
    return { ok: false, message: 'No story with that reference.' };
  } finally { lock.releaseLock(); }
}

/** Lets the client change their mind. Clears the answer and logs it. */
function clearClientAnswer(ref) {
  if (!isClientOnly_()) throw new Error('Only the client team can answer.');
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) {
      if (rows[i][0] === ref) {
        if (!rows[i][13]) return { ok: false, message: 'There is no answer to change.' };
        var now = new Date().toISOString();
        sh.getRange(i + 1, 14, 1, 4).setValues([['', '', '', '']]);
        sheet_(TABS.log).appendRow([now, ref, who_(), '', '', 'Client answer withdrawn']);
        return { ok: true };
      }
    }
    return { ok: false, message: 'No story with that reference.' };
  } finally { lock.releaseLock(); }
}

function setStatus(ref, newStatus) {
  if (!isTeam_()) throw new Error('Not allowed.');
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    var sh = sheet_(TABS.subs), rows = sh.getDataRange().getValues(), i;
    for (i = 1; i < rows.length; i++) {
      if (rows[i][0] === ref) {
        var sub = { status: rows[i][7], log: [] };
        var res = HP.changeStatus(sub, newStatus, who_(), new Date().toISOString());
        if (!res.ok) return res;
        sh.getRange(i + 1, 8).setValue(newStatus);
        sheet_(TABS.log).appendRow([res.entry.when, ref, res.entry.who, res.entry.from, res.entry.to]);
        return { ok: true };
      }
    }
    return { ok: false, message: 'No story with that reference.' };
  } finally { lock.releaseLock(); }
}
