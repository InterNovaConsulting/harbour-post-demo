// Copied from build/core.js by build/build.js. Do not edit here.
/* The Harbour Post: shared check logic.
   Runs in the browser demo, in the Apps Script version, and in the Node tests.
   Demo build with made-up data. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) { module.exports = api; }
  else { root.HP = api; }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var STATUSES = ['New', 'In review', 'Selected', 'Not this issue'];

  // Sharpness is the variance of a Laplacian on a grey image at most 512 px wide.
  var STRICTNESS = { relaxed: 25, normal: 60, strict: 120 };

  var DEFAULT_SETTINGS = {
    submissionsOpen: true,
    minWidth: 800,
    minHeight: 600,
    strictness: 'normal',
    maxPhotos: 6,
    maxFileMB: 10,
    minStoryWords: 40,
    maxStoryWords: 800
  };

  function mergeSettings(s) {
    var out = {}, k;
    for (k in DEFAULT_SETTINGS) out[k] = DEFAULT_SETTINGS[k];
    if (s) for (k in s) if (s[k] !== undefined && s[k] !== null && s[k] !== '') out[k] = s[k];
    out.minWidth = Number(out.minWidth); out.minHeight = Number(out.minHeight);
    out.maxPhotos = Number(out.maxPhotos); out.maxFileMB = Number(out.maxFileMB);
    out.minStoryWords = Number(out.minStoryWords); out.maxStoryWords = Number(out.maxStoryWords);
    if (!STRICTNESS.hasOwnProperty(out.strictness)) out.strictness = 'normal';
    if (typeof out.submissionsOpen === 'string') out.submissionsOpen = out.submissionsOpen.toLowerCase() === 'true' || out.submissionsOpen.toLowerCase() === 'yes' || out.submissionsOpen.toLowerCase() === 'on';
    return out;
  }

  function clean(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function countWords(s) { var t = clean(s); return t ? t.split(' ').length : 0; }

  /* ---------- pixels and blur ---------- */
  function toGrey(rgba, w, h) {
    var g = new Float64Array(w * h), i, p;
    for (i = 0, p = 0; i < w * h; i++, p += 4) {
      g[i] = 0.299 * rgba[p] + 0.587 * rgba[p + 1] + 0.114 * rgba[p + 2];
    }
    return g;
  }
  // Variance of the 4-neighbour Laplacian over the inside of the image.
  function laplacianVariance(grey, w, h) {
    if (w < 3 || h < 3) return 0;
    var sum = 0, sumSq = 0, n = 0, x, y, v;
    for (y = 1; y < h - 1; y++) {
      for (x = 1; x < w - 1; x++) {
        var i = y * w + x;
        v = grey[i - 1] + grey[i + 1] + grey[i - w] + grey[i + w] - 4 * grey[i];
        sum += v; sumSq += v * v; n++;
      }
    }
    var mean = sum / n;
    return sumSq / n - mean * mean;
  }
  function sharpnessScore(rgba, w, h) {
    if (!rgba || w < 3 || h < 3 || rgba.length < w * h * 4) return 0;
    return Math.round(laplacianVariance(toGrey(rgba, w, h), w, h) * 10) / 10;
  }
  function blurThreshold(settings) { return STRICTNESS[mergeSettings(settings).strictness]; }
  function isBlurry(score, settings) { return Number(score) < blurThreshold(settings); }
  function sharpnessWord(score, settings) {
    var t = blurThreshold(settings);
    if (score < t * 0.5) return 'very soft';
    if (score < t) return 'a little soft';
    return 'sharp enough';
  }
  // Size to analyse at: never upscale, never wider than 512.
  function analysisSize(w, h) {
    var s = Math.min(1, 512 / Math.max(1, w));
    return { w: Math.max(1, Math.round(w * s)), h: Math.max(1, Math.round(h * s)) };
  }

  /* ---------- file type ---------- */
  function checkFileType(name, mime, firstBytes) {
    var n = String(name || '').toLowerCase();
    var m = String(mime || '').toLowerCase();
    var ext = (n.match(/\.([a-z0-9]+)$/) || [])[1] || '';
    if (/heic|heif/.test(m) || ext === 'heic' || ext === 'heif' || ext === 'hif') {
      return { ok: false, code: 'heic',
        message: 'This is a HEIC photo (the default on many iPhones). We cannot read it here.',
        fix: 'Fix: send it as JPEG. On an iPhone, open Settings, Camera, Formats, then choose "Most Compatible". Or share the photo from Photos and pick "Automatic" or "Most Compatible". Then add it again.' };
    }
    if (firstBytes && firstBytes.length >= 12) {
      var brand = String.fromCharCode(firstBytes[4], firstBytes[5], firstBytes[6], firstBytes[7], firstBytes[8], firstBytes[9], firstBytes[10], firstBytes[11]);
      if (/^ftyp(heic|heix|hevc|mif1|msf1)/.test(brand)) return checkFileType('photo.heic', '');
    }
    if (firstBytes && firstBytes.length >= 4) {
      var b = firstBytes;
      var jpg = b[0] === 0xFF && b[1] === 0xD8 && b[2] === 0xFF;
      var png = b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4E && b[3] === 0x47;
      if (jpg || png) return { ok: true, code: 'ok', type: jpg ? 'jpeg' : 'png' };
      return { ok: false, code: 'type',
        message: 'The file "' + name + '" does not look like a JPEG or PNG photo, whatever its name says.',
        fix: 'Fix: choose a JPEG or PNG photo. If it came from a phone or a messaging app, save it as a JPEG first.' };
    }
    var okMime = m === 'image/jpeg' || m === 'image/png';
    var okExt = ['jpg', 'jpeg', 'png'].indexOf(ext) >= 0;
    if (okMime || (!m && okExt)) return { ok: true, code: 'ok', type: (m === 'image/png' || ext === 'png') ? 'png' : 'jpeg' };
    return { ok: false, code: 'type',
      message: 'The file "' + name + '" is not a JPEG or PNG photo.',
      fix: 'Fix: choose a JPEG (.jpg) or PNG (.png) photo.' };
  }

  function checkSize(w, h, settings) {
    var s = mergeSettings(settings);
    if (!(w > 0) || !(h > 0)) return { ok: false, code: 'unreadable', message: 'We could not read the size of this photo.', fix: 'Fix: try a different copy of the photo, saved as JPEG or PNG.' };
    if (w < s.minWidth || h < s.minHeight) {
      return { ok: false, code: 'small',
        message: 'This photo is ' + w + ' by ' + h + ' pixels. It is too small to print well.',
        fix: 'Fix: send the original photo from your camera or phone. It needs to be at least ' + s.minWidth + ' by ' + s.minHeight + ' pixels.' };
    }
    return { ok: true, code: 'ok' };
  }

  /* ---------- names ---------- */
  function parseNames(text) {
    var parts = String(text || '').split(/[,;\n]|\band\b|&/i), seen = {}, out = [];
    parts.forEach(function (p) {
      var n = clean(p).replace(/^[\-•*]+\s*/, '');
      if (!n) return;
      var key = n.toLowerCase();
      if (seen[key]) return;
      seen[key] = true;
      out.push(n);
    });
    return out;
  }
  function hasPeople(names) {
    var l = parseNames(names);
    return l.length > 0 && !(l.length === 1 && /^(no people|no one|nobody|none)$/i.test(l[0]));
  }
  // Names to re-read: every name, with a note when something looks off.
  function nameReviewList(photos) {
    var list = [];
    (photos || []).forEach(function (p, i) {
      parseNames(p.names).forEach(function (n) {
        var notes = [];
        if (n.split(' ').length < 2) notes.push('Only one word. Add a surname if you know it.');
        if (n === n.toLowerCase() || n === n.toUpperCase()) notes.push('Check the capital letters.');
        if (/\d/.test(n)) notes.push('Contains a number.');
        list.push({ photo: i + 1, name: n, notes: notes });
      });
    });
    return list;
  }

  /* ---------- email ---------- */
  function checkEmail(e) {
    var v = clean(e);
    if (!v) return { ok: false, message: 'Please add your email address.', fix: 'Fix: type it like this: name@example.com' };
    if (!/^[^\s@]+@[^\s@]+\.[^\s@.]{2,}$/.test(v) || /\.\./.test(v)) {
      return { ok: false, message: 'This email address does not look right.', fix: 'Fix: check for a missing @ or a missing ending. It should look like name@example.com' };
    }
    return { ok: true };
  }

  /* ---------- photo and form checks ---------- */
  // photo: { name, type, size, width, height, sharpness, caption, names, blurConfirmed, typeError }
  function checkPhoto(photo, settings) {
    var s = mergeSettings(settings), issues = [], label = photo.name || 'photo';
    function add(code, severity, message, fix) { issues.push({ code: code, severity: severity, message: message, fix: fix }); }
    var t = photo.typeCheck || checkFileType(photo.name, photo.mime);
    if (!t.ok) { add(t.code, 'error', t.message, t.fix); return issues; }
    if (photo.size && photo.size > s.maxFileMB * 1048576) {
      add('big', 'error', 'This file is bigger than ' + s.maxFileMB + ' MB.', 'Fix: choose a smaller copy of the photo, or save it at a lower quality.');
    }
    var sz = checkSize(photo.width, photo.height, s);
    if (!sz.ok) add(sz.code, 'error', sz.message, sz.fix);
    else if (typeof photo.sharpness === 'number' && isBlurry(photo.sharpness, s)) {
      if (photo.blurConfirmed) add('blur-confirmed', 'flag', 'You said the soft look is on purpose. We will flag it for the team.', '');
      else add('blur', 'error', 'Too blurry, please choose a clearer photo.',
        'Fix: choose a sharper photo. Or, if the soft look is meant, tick "This is meant to look this way" and the team will take a look.');
    }
    if (!clean(photo.caption)) add('caption', 'error', 'This photo has no caption.', 'Fix: write a short caption, for example "Volunteers painting the pier railings, May".');
    if (!parseNames(photo.names).length) add('names', 'error', 'No names for the people in this photo.', 'Fix: type the names of everyone you can see. If nobody is in the photo, type "No people".');
    if (!clean(photo.credit)) add('credit', 'error', 'This photo has no photo credit.', 'Fix: type the name of the person who took it.');
    if (hasPeople(photo.names) && !photo.consent) add('consent', 'error', 'Consent for the people shown is not confirmed.', 'Fix: tick the box to confirm the people shown agree to the photo being published. If they do not, remove the photo.');
    return issues;
  }

  function checkForm(form, settings) {
    var s = mergeSettings(settings), errors = [], flags = [];
    function err(field, message, fix) { errors.push({ field: field, message: message, fix: fix }); }
    if (!s.submissionsOpen) err('form', 'The Harbour Post is not taking stories right now.', 'Fix: please come back when the next issue opens.');
    if (!clean(form.name)) err('name', 'Your name is missing.', 'Fix: type your full name.');
    var em = checkEmail(form.email);
    if (!em.ok) err('email', em.message, em.fix);
    if (!clean(form.title)) err('title', 'The story title is missing.', 'Fix: give your story a short title.');
    else if (clean(form.title).length > 100) err('title', 'The title is too long.', 'Fix: keep the title under 100 characters.');
    var words = countWords(form.story);
    if (!words) err('story', 'The story is empty.', 'Fix: write or paste your story.');
    else if (words < s.minStoryWords) err('story', 'The story is only ' + words + ' words. We need at least ' + s.minStoryWords + '.', 'Fix: add a few more details. Who, what, where and when help most.');
    else if (words > s.maxStoryWords) err('story', 'The story is ' + words + ' words. The limit is ' + s.maxStoryWords + '.', 'Fix: shorten it, or send the extra as a second story.');
    var photos = form.photos || [];
    if (photos.length > s.maxPhotos) err('photos', 'There are ' + photos.length + ' photos. The most we can take is ' + s.maxPhotos + '.', 'Fix: remove ' + (photos.length - s.maxPhotos) + ' photo(s).');
    var photoIssues = photos.map(function (p, i) {
      var iss = checkPhoto(p, s);
      iss.forEach(function (x) {
        if (x.severity === 'error') err('photo-' + i, 'Photo ' + (i + 1) + ': ' + x.message, x.fix);
        if (x.severity === 'flag') flags.push('Photo ' + (i + 1) + ': soft look confirmed by contributor');
      });
      return iss;
    });
    if (nameReviewList(photos).length && !form.namesReread) {
      err('reread', 'You have not re-read the names yet.', 'Fix: read the list of names again, then tick "I have checked the spelling".');
    }
    return { errors: errors, flags: flags, photoIssues: photoIssues, canSubmit: errors.length === 0 };
  }

  // Flags the team sees on a stored submission.
  function photoFlags(photo, settings) {
    var out = [];
    checkPhoto(photo, settings).forEach(function (i) {
      if (i.code === 'consent') out.push('Consent');
      else if (i.code === 'blur-confirmed') out.push('Soft on purpose');
      else if (i.code === 'blur') out.push('Soft');
      else if (i.code === 'small') out.push('Small');
      else if (i.severity === 'error') out.push('Check');
    });
    return out;
  }

  /* ---------- repeat detection ---------- */
  var STOP = 'the a an of and to in on at for with our we is was are by from this that it its as'.split(' ');
  function titleWords(t) {
    return clean(t).toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(' ').filter(function (w) { return w && STOP.indexOf(w) < 0; });
  }
  function similarity(a, b) {
    var A = titleWords(a), B = titleWords(b);
    if (!A.length || !B.length) return 0;
    var setB = {}, inter = 0, union = {};
    B.forEach(function (w) { setB[w] = 1; union[w] = 1; });
    A.forEach(function (w) { if (setB[w]) inter++; union[w] = 1; });
    return inter / Object.keys(union).length;
  }
  // Returns refs of earlier submissions that look like the same story.
  function findRepeats(sub, others) {
    var hits = [];
    (others || []).forEach(function (o) {
      if (o.ref === sub.ref) return;
      var sameEmail = clean(o.email).toLowerCase() === clean(sub.email).toLowerCase() && clean(sub.email) !== '';
      var simTitle = similarity(sub.title, o.title);
      var simStory = similarity(String(sub.story || '').slice(0, 300), String(o.story || '').slice(0, 300));
      if (simTitle >= 0.6 || (sameEmail && simTitle >= 0.34) || simStory >= 0.7) hits.push(o.ref);
    });
    return hits;
  }

  /* ---------- status changes ---------- */
  function changeStatus(sub, newStatus, who, nowIso) {
    if (STATUSES.indexOf(newStatus) < 0) return { ok: false, message: 'Unknown status: ' + newStatus };
    if (!clean(who)) return { ok: false, message: 'Say who is making the change.' };
    if (sub.status === newStatus) return { ok: false, message: 'It is already "' + newStatus + '".' };
    var entry = { when: nowIso, who: clean(who), from: sub.status, to: newStatus };
    sub.log = (sub.log || []).concat([entry]);
    sub.status = newStatus;
    return { ok: true, entry: entry };
  }

  function filterSubs(subs, f) {
    f = f || {};
    var q = clean(f.text).toLowerCase();
    return subs.filter(function (s) {
      if (f.status && f.status !== 'all' && s.status !== f.status) return false;
      if (f.repeatOnly && !(s.repeats && s.repeats.length)) return false;
      if (f.flaggedOnly && !(s.flags && s.flags.length)) return false;
      if (q && (s.title + ' ' + s.name + ' ' + s.ref).toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
  }

  // Client team only ever gets Selected stories, and no email or internal notes.
  function clientView(subs) {
    return subs.filter(function (s) { return s.status === 'Selected'; }).map(function (s) {
      return { ref: s.ref, title: s.title, name: s.name, story: s.story,
        clientAnswer: s.clientAnswer || null,
        photos: (s.photos || []).map(function (p) { return { caption: p.caption, names: p.names, credit: p.credit, thumb: p.thumb }; }) };
    });
  }

  /* ---------- client approval ---------- */
  // Only the client team answers. Admin and Editor-in-chief can preview the client view but not answer.
  function canAnswerClient(role) { return role === 'Client team'; }
  var CLIENT_ANSWERS = { approved: 'Approved', change: 'Change asked' };
  // answer: 'approved' or 'change'. A change needs a comment. Only Selected stories can be answered.
  function setClientAnswer(sub, answer, comment, who, whenIso) {
    if (!CLIENT_ANSWERS[answer]) return { ok: false, message: 'Unknown answer.', fix: 'Fix: choose Approve or Ask for a change.' };
    if (sub.status !== 'Selected') return { ok: false, message: 'Only selected stories can be answered.', fix: 'Fix: wait until the editorial team selects the story.' };
    if (!clean(who)) return { ok: false, message: 'Say who is answering.', fix: 'Fix: sign in first.' };
    var c = clean(comment);
    if (answer === 'change' && !c) return { ok: false, message: 'Please say what should change.', fix: 'Fix: type a short note, for example "Please shorten the second paragraph".' };
    if (c.length > 500) return { ok: false, message: 'The note is too long.', fix: 'Fix: keep it under 500 characters.' };
    sub.clientAnswer = { answer: answer, comment: answer === 'change' ? c : '', when: whenIso, who: clean(who) };
    var note = answer === 'approved' ? 'Client approved' : 'Client asked for a change: ' + c;
    sub.log = (sub.log || []).concat([{ when: whenIso, who: clean(who), note: note }]);
    return { ok: true };
  }
  function clearClientAnswer(sub, who, whenIso) {
    if (!sub.clientAnswer) return { ok: false, message: 'There is no answer to change.', fix: '' };
    sub.clientAnswer = null;
    sub.log = (sub.log || []).concat([{ when: whenIso, who: clean(who), note: 'Client answer withdrawn' }]);
    return { ok: true };
  }
  // Progress over the Selected stories of one issue (or all if no issue is given).
  function clientProgress(subs, issueId) {
    var sel = subs.filter(function (s) { return s.status === 'Selected' && (!issueId || s.issueId === issueId); });
    var a = sel.filter(function (s) { return s.clientAnswer && s.clientAnswer.answer === 'approved'; }).length;
    var c = sel.filter(function (s) { return s.clientAnswer && s.clientAnswer.answer === 'change'; }).length;
    var total = sel.length;
    return { total: total, approved: a, change: c, waiting: total - a - c, allApproved: total > 0 && a === total };
  }

  /* ---------- roles and access ---------- */
  var ROLES = ['Contributor', 'Editorial team', 'Editor-in-chief', 'Client team', 'Admin'];
  var VIEW_ACCESS = {
    form: ROLES.slice(),
    team: ['Editorial team', 'Editor-in-chief', 'Admin'],
    client: ['Client team', 'Editor-in-chief', 'Admin'],
    reports: ['Editorial team', 'Editor-in-chief', 'Admin'],
    admin: ['Admin']
  };
  function canAccess(role, view) { return !!VIEW_ACCESS[view] && VIEW_ACCESS[view].indexOf(role) >= 0; }
  // The decision (Selected, Not this issue) is signed off by the editor-in-chief. Admin can do everything.
  function canChangeStatus(role, to) {
    if (STATUSES.indexOf(to) < 0) return false;
    if (role === 'Admin' || role === 'Editor-in-chief') return true;
    if (role === 'Editorial team') return to === 'New' || to === 'In review';
    return false;
  }

  /* ---------- issue planning ---------- */
  var WORDS_PER_PAGE = 250, PHOTO_PAGES = 0.25;
  function quarterUp(x) { return Math.max(0.25, Math.ceil(x * 4 - 1e-9) / 4); }
  // Planned space in pages: the editor's own figure if set, otherwise an estimate from words and photos.
  function estimatePages(sub) {
    if (typeof sub.pages === 'number' && sub.pages > 0) return sub.pages;
    return quarterUp(countWords(sub.story) / WORDS_PER_PAGE + (sub.photos || []).length * PHOTO_PAGES);
  }
  function inIssue(subs, issueId) { return subs.filter(function (s) { return s.issueId === issueId; }); }
  function statusCounts(subs, issueId) {
    var c = {}; STATUSES.forEach(function (x) { c[x] = 0; });
    inIssue(subs, issueId).forEach(function (s) { if (c.hasOwnProperty(s.status)) c[s.status]++; });
    return c;
  }
  function sumPages(list) { return list.reduce(function (a, s) { return a + estimatePages(s); }, 0); }
  function issueSummary(issue, subs) {
    var mine = inIssue(subs, issue.id);
    var selected = mine.filter(function (s) { return s.status === 'Selected'; });
    var undecided = mine.filter(function (s) { return s.status === 'New' || s.status === 'In review'; });
    var planned = sumPages(selected), maybe = sumPages(undecided);
    return { planned: planned, maybe: maybe, needed: issue.pages, gap: Math.max(0, issue.pages - planned), over: Math.max(0, planned - issue.pages),
      selectedCount: selected.length, undecidedCount: undecided.length, counts: statusCounts(subs, issue.id) };
  }
  function daysBetween(fromIso, toIso) { return Math.round((Date.parse(toIso.slice(0, 10)) - Date.parse(fromIso.slice(0, 10))) / 86400000); }
  // Deadline status: At risk, Watch or On track.
  function deadlineRisk(issue, subs, todayIso) {
    var sm = issueSummary(issue, subs), days = daysBetween(todayIso, issue.deadline), level = 'On track', why = 'Enough stories are selected.';
    if (sm.gap > 0) {
      if (days < 0) { level = 'At risk'; why = 'The deadline has passed and ' + sm.gap + ' pages are still empty.'; }
      else if (days <= 7 && sm.maybe < sm.gap) { level = 'At risk'; why = 'The ' + sm.undecidedCount + ' waiting ' + (sm.undecidedCount === 1 ? 'story adds' : 'stories add') + ' up to ' + sm.maybe.toFixed(2) + ' pages. Even if all are chosen, ' + (sm.gap - sm.maybe).toFixed(2) + ' of the ' + sm.gap.toFixed(2) + ' empty pages stay empty.'; }
      else if (days <= 7) { level = 'Watch'; why = sm.gap + ' pages still need stories, and there are ' + days + ' days left.'; }
      else { why = sm.gap + ' pages still need stories, and there are ' + days + ' days left.'; }
    }
    if (sm.over > 0) { level = 'Watch'; why = 'Selected stories are ' + sm.over + ' pages over the space.'; }
    return { level: level, why: why, daysLeft: days, summary: sm, shortfall: Math.max(0, sm.gap - sm.maybe) };
  }
  // Photos that show people but have no consent ticked.
  function consentGaps(subs) {
    var out = [];
    subs.forEach(function (s) {
      var n = [];
      (s.photos || []).forEach(function (p, i) { if (hasPeople(p.names) && !p.consent) n.push(i + 1); });
      if (n.length) out.push({ ref: s.ref, title: s.title, name: s.name, status: s.status, photos: n });
    });
    return out;
  }
  function contributorActivity(subs) {
    var m = {};
    subs.forEach(function (s) {
      var k = clean(s.email).toLowerCase() || clean(s.name).toLowerCase();
      var r = m[k] || (m[k] = { name: s.name, email: s.email, submissions: 0, selected: 0, notThisIssue: 0, latest: '' });
      r.submissions++; if (s.status === 'Selected') r.selected++; if (s.status === 'Not this issue') r.notThisIssue++;
      if (s.submitted > r.latest) r.latest = s.submitted;
    });
    return Object.keys(m).map(function (k) { return m[k]; }).sort(function (a, b) { return b.submissions - a.submissions || (a.name < b.name ? -1 : 1); });
  }

  /* ---------- admin validation ---------- */
  function validIsoDate(d) { return /^\d{4}-\d{2}-\d{2}$/.test(d || '') && !isNaN(Date.parse(d)) && new Date(d + 'T00:00:00Z').toISOString().slice(0, 10) === d; }
  function validateIssue(i, existing, todayIso) {
    var errs = [];
    if (!clean(i.name)) errs.push({ field: 'name', message: 'The issue needs a name.', fix: 'Fix: type a name such as "March 2027 issue".' });
    else if ((existing || []).some(function (x) { return x.name.toLowerCase() === clean(i.name).toLowerCase(); })) errs.push({ field: 'name', message: 'There is already an issue with this name.', fix: 'Fix: use a different name.' });
    if (!validIsoDate(i.deadline)) errs.push({ field: 'deadline', message: 'The deadline is not a valid date.', fix: 'Fix: type the date as dd/mm/yyyy, for example 22/01/2027.' });
    else if (i.deadline < todayIso) errs.push({ field: 'deadline', message: 'The deadline is in the past.', fix: 'Fix: pick today or a later date.' });
    var p = Number(i.pages);
    if (!(p >= 1 && p <= 100) || Math.floor(p) !== p) errs.push({ field: 'pages', message: 'The page count is not a whole number from 1 to 100.', fix: 'Fix: type a whole number of pages, for example 8.' });
    return errs;
  }
  function validateCategory(name, list) {
    var n = clean(name);
    if (!n) return { ok: false, message: 'The category needs a name.', fix: 'Fix: type a name such as "Events".' };
    if (n.length > 40) return { ok: false, message: 'The name is too long.', fix: 'Fix: keep it under 40 characters.' };
    if ((list || []).some(function (x) { return x.toLowerCase() === n.toLowerCase(); })) return { ok: false, message: 'This category already exists.', fix: 'Fix: use a different name.' };
    return { ok: true, name: n };
  }
  function validateMember(m, list) {
    var errs = [];
    if (!clean(m.name)) errs.push({ field: 'name', message: 'The name is missing.', fix: 'Fix: type the full name.' });
    var e = checkEmail(m.email);
    if (!e.ok) errs.push({ field: 'email', message: e.message, fix: e.fix });
    else if ((list || []).some(function (x) { return x.email.toLowerCase() === clean(m.email).toLowerCase(); })) errs.push({ field: 'email', message: 'This email address is already a team member.', fix: 'Fix: use a different address, or change the existing member.' });
    if (ROLES.indexOf(m.role) < 0) errs.push({ field: 'role', message: 'Pick a role.', fix: 'Fix: choose one of the roles in the list.' });
    return errs;
  }
  // The list shown on the Admin page under Data checks.
  var CHECKS = [
    { name: 'Required fields', looksFor: 'Name, email, title and story text are filled in.', runs: 'While typing', fix: 'Fix: fill in the field named in the message.' },
    { name: 'Story length', looksFor: 'The copy is between the minimum and maximum word counts.', runs: 'While typing', fix: 'Fix: add detail, or shorten the story.' },
    { name: 'File type', looksFor: 'JPEG or PNG only. HEIC gets its own message.', runs: 'When a photo is added', fix: 'Fix: send the photo as JPEG.' },
    { name: 'Photo size', looksFor: 'Width and height meet the minimum, and the file is not too big.', runs: 'When a photo is added', fix: 'Fix: send the original photo from the camera.' },
    { name: 'Sharpness', looksFor: 'A blur score against the strictness setting. The sender can confirm a soft photo on purpose.', runs: 'When a photo is added', fix: 'Fix: choose a sharper photo, or confirm it is meant to look soft.' },
    { name: 'Caption, photo credit and names', looksFor: 'Each photo has a caption, a photo credit and the names of the people shown.', runs: 'While typing', fix: 'Fix: fill in the missing line.' },
    { name: 'Consent', looksFor: 'Photos showing people have their consent confirmed.', runs: 'While typing', fix: 'Fix: tick the consent box, or remove the photo.' },
    { name: 'Names re-read', looksFor: 'The sender has read the typed names again.', runs: 'Before sending', fix: 'Fix: read the names, then tick the box.' },
    { name: 'Possible repeat', looksFor: 'A similar title, or the same sender with a similar story.', runs: 'After sending', fix: 'The editorial team decides. Nothing for the sender to do.' }
  ];

  /* ---------- reference numbers and safe cells ---------- */
  function makeReference(date, seq) {
    var d = new Date(date), y = d.getUTCFullYear(), m = String(d.getUTCMonth() + 1).padStart(2, '0');
    return 'HP-' + y + m + '-' + String(seq).padStart(4, '0');
  }
  // Stops spreadsheet formulas typed into a form from running when the row is written.
  function safeCell(v) {
    var s = String(v == null ? '' : v);
    return /^[=+\-@\t\r]/.test(s) ? "'" + s : s;
  }
  function safeFolderName(s) { return clean(s).replace(/[\\\/:*?"<>|]/g, '-').slice(0, 80); }

  return {
    STATUSES: STATUSES, STRICTNESS: STRICTNESS, DEFAULT_SETTINGS: DEFAULT_SETTINGS,
    mergeSettings: mergeSettings, clean: clean, countWords: countWords,
    toGrey: toGrey, laplacianVariance: laplacianVariance, sharpnessScore: sharpnessScore,
    blurThreshold: blurThreshold, isBlurry: isBlurry, sharpnessWord: sharpnessWord, analysisSize: analysisSize,
    checkFileType: checkFileType, checkSize: checkSize, parseNames: parseNames, nameReviewList: nameReviewList,
    checkEmail: checkEmail, checkPhoto: checkPhoto, checkForm: checkForm, photoFlags: photoFlags,
    similarity: similarity, findRepeats: findRepeats, changeStatus: changeStatus, filterSubs: filterSubs,
    hasPeople: hasPeople, ROLES: ROLES, VIEW_ACCESS: VIEW_ACCESS, canAccess: canAccess, canChangeStatus: canChangeStatus,
    WORDS_PER_PAGE: WORDS_PER_PAGE, quarterUp: quarterUp, estimatePages: estimatePages, statusCounts: statusCounts, issueSummary: issueSummary,
    daysBetween: daysBetween, deadlineRisk: deadlineRisk, consentGaps: consentGaps, contributorActivity: contributorActivity,
    validIsoDate: validIsoDate, validateIssue: validateIssue, validateCategory: validateCategory, validateMember: validateMember, CHECKS: CHECKS,
    clientView: clientView, canAnswerClient: canAnswerClient, CLIENT_ANSWERS: CLIENT_ANSWERS, setClientAnswer: setClientAnswer, clearClientAnswer: clearClientAnswer, clientProgress: clientProgress, makeReference: makeReference, safeCell: safeCell, safeFolderName: safeFolderName
  };
});
