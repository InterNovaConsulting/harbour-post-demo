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

  var STATUSES = ['New', 'In review', 'Changes requested', 'Accepted', 'Declined', 'Withdrawn'];
  var ISSUE_STATES = ['Planned', 'Open', 'Waiting for approval', 'Approved', 'Published'];

  // Sharpness is the variance of a Laplacian on a grey image at most 512 px wide.
  var STRICTNESS = { relaxed: 25, normal: 60, strict: 120 };

  var FIX_MAX = 140;
  var CHECK_OF = { heic: 'File type', type: 'File type', unreadable: 'Photo size', big: 'Photo size', small: 'Photo size', blur: 'Sharpness', caption: 'Caption and photo credit', credit: 'Caption and photo credit', people: 'People and consent', names: 'People and consent' };
  function fixFor(settings, check, def) {
    var m = settings && settings.fixMsgs, v = m && m[check] ? String(m[check]).replace(/\s+/g, ' ').trim() : '';
    if (!v) return def;
    v = v.replace(/^fix:\s*/i, ''); return v.charAt(0).toUpperCase() + v.slice(1);
  }
  var DEFAULT_SETTINGS = {
    submissionsOpen: true,
    minWidth: 800,
    minHeight: 600,
    strictness: 'normal',
    maxPhotos: 6,
    maxFileMB: 10,
    minStoryWords: 40,
    maxStoryWords: 600,
    maxTitleChars: 80,
    allowWords: ''
  };

  function mergeSettings(s) {
    var out = {}, k;
    for (k in DEFAULT_SETTINGS) out[k] = DEFAULT_SETTINGS[k];
    if (s) for (k in s) if (s[k] !== undefined && s[k] !== null && s[k] !== '') out[k] = s[k];
    out.minWidth = Number(out.minWidth); out.minHeight = Number(out.minHeight);
    out.maxPhotos = Number(out.maxPhotos); out.maxFileMB = Number(out.maxFileMB);
    if (typeof out.fixMsgs === 'string') { try { out.fixMsgs = JSON.parse(out.fixMsgs); } catch (e) { out.fixMsgs = {}; } }
    if (!out.fixMsgs || typeof out.fixMsgs !== 'object') out.fixMsgs = {};
    out.minStoryWords = Number(out.minStoryWords); out.maxStoryWords = Number(out.maxStoryWords);
    if (!STRICTNESS.hasOwnProperty(out.strictness)) out.strictness = 'normal';
    if (typeof out.submissionsOpen === 'string') out.submissionsOpen = out.submissionsOpen.toLowerCase() === 'true' || out.submissionsOpen.toLowerCase() === 'yes' || out.submissionsOpen.toLowerCase() === 'on';
    return out;
  }

  var TITLE_MAX = 80;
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
        message: 'HEIC photos are not supported.',
        fix: 'Save the photo as JPEG or PNG, then add it again. On an iPhone, go to Settings, Camera, Formats, Most Compatible.' };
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
        message: 'The file "' + name + '" is not a JPEG or PNG photo.',
        fix: 'Choose a JPEG or PNG photo instead of "' + name + '", or save it as a JPEG first.' };
    }
    var okMime = m === 'image/jpeg' || m === 'image/png';
    var okExt = ['jpg', 'jpeg', 'png'].indexOf(ext) >= 0;
    if (okMime || (!m && okExt)) return { ok: true, code: 'ok', type: (m === 'image/png' || ext === 'png') ? 'png' : 'jpeg' };
    return { ok: false, code: 'type',
      message: 'The file "' + name + '" is not a JPEG or PNG photo.',
      fix: 'Choose a JPEG (.jpg) or PNG (.png) photo instead of "' + name + '".' };
  }

  function checkSize(w, h, settings) {
    var s = mergeSettings(settings);
    if (!(w > 0) || !(h > 0)) return { ok: false, code: 'unreadable', message: 'The photo size cannot be read.', fix: 'Choose a different version, saved as JPEG or PNG.' };
    if (w < s.minWidth || h < s.minHeight) {
      return { ok: false, code: 'small',
        message: 'This photo is too small to print. Choose a larger one.',
        fix: 'Choose a larger photo. This one is ' + w + ' × ' + h + ' and needs at least ' + s.minWidth + ' × ' + s.minHeight + '.' };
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
      if (p.people !== 'agreed') return;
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
    if (!v) return { ok: false, message: 'Enter your email address.', fix: 'Enter your email address.' };
    if (!/^[^\s@]+@[^\s@]+\.[^\s@.]{2,}$/.test(v) || /\.\./.test(v)) {
      return { ok: false, message: 'This email address does not look right.', fix: 'Enter a valid email address.' };
    }
    return { ok: true };
  }

  /* ---------- photo and form checks ---------- */
  // photo: { name, type, size, width, height, sharpness, caption, people ('none' or 'agreed'), names, typeError }
  function checkPhoto(photo, settings) {
    var s = mergeSettings(settings), issues = [], label = photo.name || 'photo';
    function add(code, severity, message, fix) { issues.push({ code: code, severity: severity, message: message, fix: CHECK_OF[code] ? fixFor(s, CHECK_OF[code], fix) : fix }); }
    var t = photo.typeCheck || checkFileType(photo.name, photo.mime);
    if (!t.ok) { add(t.code, 'error', t.message, t.fix); return issues; }
    if (photo.size && photo.size > s.maxFileMB * 1048576) {
      add('big', 'error', 'This file is bigger than ' + s.maxFileMB + ' MB.', 'Choose a version of the photo smaller than ' + s.maxFileMB + ' MB, or save it at a lower quality.');
    }
    var sz = checkSize(photo.width, photo.height, s);
    if (!sz.ok) add(sz.code, 'error', sz.message, sz.fix);
    else if (typeof photo.sharpness === 'number' && isBlurry(photo.sharpness, s)) {
      add('blur', 'error', 'This photo is too blurry to print. Choose a sharper one.', 'Choose a sharper version of the photo, because this one is too blurry to print.');
    }
    if (!clean(photo.caption)) add('caption', 'error', 'This photo has no caption.', 'Add a caption.');
    if (!clean(photo.credit)) add('credit', 'error', 'This photo has no photo credit.', 'Add a photo credit.');
    // Who is in the photo is a required answer. Saying "everyone agreed" is the consent. Nothing is stored without it.
    if (photo.people !== 'none' && photo.people !== 'agreed') add('people', 'error', 'This photo does not say who is in it.', 'Select who is in the photo.');
    else if (photo.people === 'agreed' && !hasPeople(photo.names)) add('names', 'error', 'No names for the people in this photo.', 'Enter the names of the people in the photo.');
    return issues;
  }

  function checkForm(form, settings) {
    var s = mergeSettings(settings), errors = [], flags = [];
    function err(field, message, fix, extra, chk) { var e = { field: field, message: message, fix: chk ? fixFor(s, chk, fix) : fix }; if (extra) for (var k in extra) e[k] = extra[k]; errors.push(e); }
    if (!s.submissionsOpen) err('form', 'New articles are paused.', 'Submissions reopen with the next newsletter.');
    if (!clean(form.name)) err('name', 'Your name is missing.', 'Enter your name.', null, 'Required fields');
    var em = checkEmail(form.email);
    if (!em.ok) err('email', em.message, em.fix, null, 'Required fields');
    if (!clean(form.title)) err('title', 'The article title is missing.', 'Enter a title for the article.', null, 'Required fields');
    else if (clean(form.title).length > TITLE_MAX) err('title', 'The title is too long.', 'Shorten the title to ' + TITLE_MAX + ' characters or fewer (it has ' + clean(form.title).length + ').');
    var words = countWords(form.story);
    if (!words) err('story', 'The article is empty.', 'Write or paste the article, at least ' + s.minStoryWords + ' words.', null, 'Required fields');
    else if (words < s.minStoryWords) err('story', 'The article is only ' + words + ' words. We need at least ' + s.minStoryWords + '.', 'Add at least ' + s.minStoryWords + ' words to the article (you have ' + words + ').', { words: words }, 'Article length');
    else if (words > s.maxStoryWords) err('story', 'The article is ' + words + ' words. The limit is ' + s.maxStoryWords + '.', 'Shorten the article to ' + s.maxStoryWords + ' words or fewer (you have ' + words + ').', { words: words }, 'Article length');
    var photos = form.photos || [];
    if (photos.length > s.maxPhotos) err('photos', 'There are ' + photos.length + ' photos. The most we can take is ' + s.maxPhotos + '.', 'Remove ' + (photos.length - s.maxPhotos) + (photos.length - s.maxPhotos === 1 ? ' photo' : ' photos') + '. The most we can take is ' + s.maxPhotos + '.');
    var photoIssues = photos.map(function (p, i) {
      var iss = checkPhoto(p, s);
      iss.forEach(function (x) {
        if (x.severity === 'error') err('photo-' + i, 'Photo ' + (i + 1) + ': ' + x.message, 'Photo ' + (i + 1) + ': ' + x.fix.charAt(0).toLowerCase() + x.fix.slice(1), { code: x.code, photo: i });
        if (x.severity === 'flag') flags.push('Photo ' + (i + 1) + ': soft look confirmed by contributor');
      });
      return iss;
    });
    if (nameReviewList(photos).length && !form.namesReread) {
      err('reread', 'You have not re-read the names yet.', 'Tick \u201CI have checked the spelling of these names\u201D.', null, 'Names re-read');
    }
    return { errors: errors, flags: flags, photoIssues: photoIssues, canSubmit: errors.length === 0 };
  }

  // Flags the team sees on a stored submission.
  function photoFlags(photo, settings) {
    var out = [];
    checkPhoto(photo, settings).forEach(function (i) {
      if (i.code === 'blur') out.push('Soft');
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
  // Why two stories look alike, in plain words.
  function repeatWhy(sub, o) {
    var sameEmail = clean(o.email).toLowerCase() === clean(sub.email).toLowerCase() && clean(sub.email) !== '';
    var simTitle = similarity(sub.title, o.title), simStory = similarity(String(sub.story || '').slice(0, 300), String(o.story || '').slice(0, 300));
    if (simTitle >= 0.6) return 'The titles are almost the same.';
    if (sameEmail && simTitle >= 0.34) return 'It is from the same contributor and the titles are alike.';
    if (simStory >= 0.7) return 'The opening text is almost the same.';
    return 'The wording is alike.';
  }

  /* ---------- writing checks (title, length, names) ---------- */
  // Returns a problem object when the title or story text breaks the rules, otherwise null.
  function textProblem(title, story, settings) {
    var s = mergeSettings(settings), t = clean(title), w = countWords(story);
    if (!t) return { ok: false, field: 'title', message: 'The title is missing.', fix: 'Enter a title for the article.' };
    if (t.length > TITLE_MAX) return { ok: false, field: 'title', message: 'The title is too long.', fix: 'Shorten the title to ' + TITLE_MAX + ' characters or fewer.' };
    if (!w) return { ok: false, field: 'story', message: 'The article is empty.', fix: 'Write or paste the article.' };
    if (w < s.minStoryWords) return { ok: false, field: 'story', message: 'The article is only ' + w + ' words. We need at least ' + s.minStoryWords + '.', fix: 'Add at least ' + s.minStoryWords + ' words to the article (you have ' + w + ').' };
    if (w > s.maxStoryWords) return { ok: false, field: 'story', message: 'The article is ' + w + ' words. The limit is ' + s.maxStoryWords + '.', fix: 'Shorten the article to ' + s.maxStoryWords + ' words or fewer (you have ' + w + ').' };
    return null;
  }
  // A gentle hint (never an error) when the title shouts.
  function titleHint(title) {
    var t = clean(title), letters = t.replace(/[^A-Za-z]/g, '');
    if ((letters.length >= 6 && /\s/.test(t) && letters === letters.toUpperCase()) || /!!/.test(t)) return 'Try normal capitals and one "!" at most. It reads better in the newsletter.';
    return '';
  }
  function editDistance(a, b) {
    var m = a.length, n = b.length, d = [], i, j;
    for (i = 0; i <= m; i++) { d[i] = [i]; }
    for (j = 1; j <= n; j++) d[0][j] = j;
    for (i = 1; i <= m; i++) for (j = 1; j <= n; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return d[m][n];
  }

  /* ---------- capitalisation and punctuation hints (never block sending) ---------- */
  var ABBR = ['mr', 'mrs', 'ms', 'dr', 'st', 'prof', 'mt', 'no', 'vs', 'etc', 'jr', 'sr', 'rev', 'fr', 'capt', 'col', 'gen', 'sgt', 'cllr', 'hon', 'approx', 'dept', 'est', 'fig', 'inc', 'ltd', 'co'];
  var KNOWN_CAPS = 'RNLI NHS UK USA BBC ITV PTA AGM GP MP DIY PE VAT CCTV RSPCA NSPCC OAP ID EU TV DJ PC PCSO OK AM PM CEO FAQ PDF WI RAF DVLA SATS PTFA';
  var ALWAYS_CAPITAL = 'monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december christmas easter mr mrs ms dr st mt';
  function allowSet(settings) {
    var o = {}; (KNOWN_CAPS + ' ' + String((settings && settings.allowWords) || '').replace(/,/g, ' ')).split(/\s+/).forEach(function (w) { if (w) o[w.toUpperCase()] = 1; });
    return o;
  }
  function isUrlToken(tok) { return /@|^(https?:|www\.)|\.(com|co|uk|org|net|gov|ac|info|io|scot|wales|edu|eu|js|html?|pdf|jpe?g|png|docx?|txt|csv|xlsx?)(\b|\/)/i.test(tok); }
  function tokenAt(t, i) { var a = i, b = i; while (a > 0 && !/\s/.test(t.charAt(a - 1))) a--; while (b < t.length && !/\s/.test(t.charAt(b))) b++; return t.slice(a, b); }
  // Where each sentence starts. Full stops in abbreviations (Mr., e.g., a.m., J.), decimals and ellipses do not end a sentence.
  function sentenceStarts(t) {
    var starts = [], m = /\S/.exec(t); if (!m) return starts;
    starts.push({ pos: m.index, dialogue: false });
    var re = /([.!?]+)(["'”’)\]]*)(\s+)(?=\S)/g, x;
    while ((x = re.exec(t))) {
      var marks = x[1];
      if (/^\.{2,}$/.test(marks)) continue;
      if (marks === '.') {
        var wm = /([A-Za-z.]+)$/.exec(t.slice(0, x.index)), w = wm ? wm[1] : '';
        if (w.indexOf('.') >= 0 || ABBR.indexOf(w.toLowerCase()) >= 0 || /^[A-Za-z]$/.test(w)) continue;
      }
      starts.push({ pos: re.lastIndex, dialogue: !!x[2] && marks.charAt(marks.length - 1) !== '.' });
    }
    return starts;
  }
  function sentenceNo(starts, p) { var n = 0; for (var i = 0; i < starts.length; i++) if (starts[i].pos <= p) n = i + 1; return Math.max(n, 1); }
  var MARK_NAME = { ',': 'a comma', '.': 'a full stop', '!': 'an exclamation mark', '?': 'a question mark', ':': 'a colon', ';': 'a semicolon' };

  // Every capitalisation and punctuation finding in the story text. Findings with fix:true are mechanical.
  function scanStyle(text, settings) {
    var t = String(text == null ? '' : text), out = [], starts = sentenceStarts(t), allow = allowSet(settings), m, re, i;
    function add(code, index, len, extra) { var f = { code: code, index: index, len: len, sentence: sentenceNo(starts, index), fix: false }; for (var k in extra) f[k] = extra[k]; out.push(f); }
    // capitals: sentence starts
    starts.forEach(function (st) {
      if (/[a-z]/.test(t.charAt(st.pos)) && !st.dialogue) add('lowerStart', st.pos, 1, { shown: t.slice(st.pos).split(/\s+/)[0] });
    });
    // lone small i
    re = /(?<![\w.'’\-\/@(])i(?:(?=['’](?:m|ll|ve|d)\b)|(?![\w'’.\-@\/)])|(?=\.(?!\w)))/g;
    while ((m = re.exec(t))) {
      var ctx = t.slice(Math.max(0, m.index - 12), m.index + 14).split(/\s+/), mid = t.slice(0, m.index).split(/\s+/).length - 1;
      var before = (t.slice(0, m.index).match(/(\S+)\s*$/) || [, ''])[1], after = (t.slice(m.index + 1).match(/^\s*(\S+)/) || [, ''])[1];
      add('loneI', m.index, 1, { fix: true, to: 'I', shown: (before ? before + ' ' : '') + 'i' + (after ? ' ' + after : '') });
    }
    // shouting
    var words = [], wre = /(?<![A-Za-z0-9'’\-])[A-Z]{2,}(?![A-Za-z0-9'’\-])/g;
    while ((m = wre.exec(t))) words.push({ w: m[0], index: m.index, ok: !!allow[m[0]] });
    for (i = 0; i < words.length; i++) {
      var run = [words[i]];
      while (i + 1 < words.length && /^ $/.test(t.slice(words[i].index + words[i].w.length, words[i + 1].index))) { run.push(words[++i]); }
      if (run.length >= 2 && !run.every(function (x) { return x.ok; })) add('shout', run[0].index, run[run.length - 1].index + run[run.length - 1].w.length - run[0].index, { shown: run.map(function (x) { return x.w; }).join(' ') });
      else if (run.length === 1 && !run[0].ok && run[0].w.length > 5) add('shout', run[0].index, run[0].w.length, { shown: run[0].w });
    }
    // no space after . , ? !
    re = /([,.?!])(?=[A-Za-z])/g;
    while ((m = re.exec(t))) {
      var tok = tokenAt(t, m.index), mk = m[1];
      if (isUrlToken(tok)) continue;
      if (mk === '.') { if (t.charAt(m.index - 1) === '.') continue; var pw = (/([A-Za-z]+)$/.exec(t.slice(0, m.index)) || [, ''])[1]; if (pw.length === 1 && !/[A-Za-z]/.test(t.charAt(m.index - 2) || ' ')) continue; }
      add('noafter', m.index + 1, 0, { fix: true, mark: mk, shown: tok });
    }
    // space before , . ! ? : ;
    re = /(?<=\S)([ \t]+)([,.!?:;])(?!\))/g;
    while ((m = re.exec(t))) {
      if (m[2] === '.' && t.substr(m.index + m[1].length, 3) === '...') continue;
      add('spbefore', m.index, m[1].length, { fix: true, mark: m[2], shown: ((t.slice(0, m.index).match(/(\S+)$/) || [, ''])[1] + ' ' + m[2]).trim() });
    }
    // double spaces
    re = /(?<=\S) {2,}(?=\S)/g;
    while ((m = re.exec(t))) {
      if (out.some(function (f) { return f.code === 'spbefore' && f.index === m.index; })) continue;
      add('dspace', m.index, m[0].length, { fix: true, shown: (t.slice(0, m.index).match(/(\S+)$/) || [, ''])[1] });
    }
    // doubled punctuation
    re = /!{2,}|\?{2,}|\.{4,}/g;
    while ((m = re.exec(t))) add('dpunct', m.index, m[0].length, { fix: true, mark: m[0].charAt(0), to: m[0].charAt(0) === '.' ? '...' : m[0].charAt(0), shown: (t.slice(Math.max(0, m.index - 8), m.index).match(/(\S*)$/) || [, ''])[1] + m[0] });
    // a word twice in a row
    re = /\b([A-Za-z][A-Za-z']*)(\s+)\1\b(?![A-Za-z'])/gi;
    while ((m = re.exec(t))) {
      if (/^(had|that)$/i.test(m[1])) continue;
      add('repeat', m.index + m[1].length, m[0].length - m[1].length, { fix: true, shown: m[1] + ' ' + m[1] });
    }
    // the end
    var tr = t.replace(/\s+$/, '');
    if (tr && !/[.!?]["'”’)\]]*$/.test(tr)) add('noend', tr.length, 0, { shown: '' });
    out.sort(function (a, b) { return a.index - b.index; });
    return out;
  }
  function hintText(f) {
    var w = 'Sentence ' + f.sentence;
    switch (f.code) {
      case 'lowerStart': return w + ' starts with a small letter: ‘' + f.shown + '’';
      case 'loneI': return w + ' has a lone small ‘i’: ‘' + f.shown + '’';
      case 'shout': return w + ' has ' + (f.shown.indexOf(' ') > 0 ? 'words' : 'a word') + ' in capitals: ‘' + f.shown + '’';
      case 'noafter': return w + ' has no space after ' + MARK_NAME[f.mark] + ': ‘' + f.shown + '’';
      case 'spbefore': return w + ' has a space before ' + MARK_NAME[f.mark] + ': ‘' + f.shown + '’';
      case 'dspace': return w + ' has a double space after ‘' + f.shown + '’';
      case 'dpunct': return w + (f.mark === '.' ? ' has more than three dots' : ' has ‘' + f.mark + f.mark + '’ where one is enough') + ': ‘' + f.shown + '’';
      case 'repeat': return w + ' repeats a word: ‘' + f.shown + '’';
      case 'noend': return 'The article does not end with a full stop, question mark or exclamation mark.';
    }
    return '';
  }
  // What the page shows under the story text: at most 5 hints, then "and N more". The last-line hint only shows once the story is long enough.
  function styleReport(text, settings) {
    var s = mergeSettings(settings), all = scanStyle(text, s).filter(function (f) { return f.code !== 'noend' || countWords(text) >= s.minStoryWords; });
    var shown = all.slice(0, 5).map(hintText);
    return { hints: shown, more: Math.max(0, all.length - 5), total: all.length, fixable: all.filter(function (f) { return f.fix; }).length };
  }
  function plural(n, one, many) { return n + ' ' + (n === 1 ? one : many); }
  // Corrects only the mechanical findings: spacing, doubled punctuation, a lone i, a repeated word. Never touches other capitals.
  function autoFix(text, settings) {
    var t = String(text == null ? '' : text), counts = {}, order = [], pass, n = 0;
    function label(f) {
      switch (f.code) {
        case 'dspace': return ['1dspace', 0];
        case 'spbefore': return ['2sp' + f.mark, 0];
        case 'noafter': return ['3na' + f.mark, 0];
        case 'dpunct': return ['4dp' + f.mark, 0];
        case 'loneI': return ['5i', 0];
        default: return ['6rep', 0];
      }
    }
    for (pass = 0; pass < 4; pass++) {
      var fs = scanStyle(t, settings).filter(function (f) { return f.fix; }), used = [], applied = [];
      fs.forEach(function (f) {
        var a = f.index, b = f.index + f.len;
        if (used.some(function (u) { return a < u[1] && b > u[0] || (f.len === 0 && a >= u[0] && a <= u[1]); })) return;
        used.push([a, b]); applied.push(f);
      });
      if (!applied.length) break;
      applied.sort(function (a, b) { return b.index - a.index; }).forEach(function (f) {
        var rep = f.code === 'dspace' ? ' ' : f.code === 'noafter' ? ' ' : f.code === 'loneI' ? 'I' : f.code === 'dpunct' ? f.to : '';
        t = t.slice(0, f.index) + rep + t.slice(f.index + f.len); n++;
        var k = label(f)[0]; if (!counts[k]) { counts[k] = 0; order.push(k); } counts[k]++;
      });
    }
    order.sort();
    var parts = order.map(function (k) {
      var c = counts[k], mk = k.slice(3 - (k.charAt(1) === 'p' && k.charAt(0) === '2' ? 0 : 0));
      if (k === '1dspace') return plural(c, 'double space', 'double spaces');
      if (k.indexOf('2sp') === 0) return plural(c, 'space', 'spaces') + ' before ' + MARK_NAME[k.slice(3)];
      if (k.indexOf('3na') === 0) return plural(c, 'missing space', 'missing spaces') + ' after ' + MARK_NAME[k.slice(3)];
      if (k.indexOf('4dp') === 0) return k.slice(3) === '.' ? plural(c, 'run of extra dots', 'runs of extra dots') : plural(c, 'doubled ‘' + k.slice(3) + '’', 'doubled ‘' + k.slice(3) + '’');
      if (k === '5i') return c + ' ‘i’';
      return plural(c, 'repeated word', 'repeated words');
    });
    return { text: t, count: n, message: n ? 'Fixed ' + plural(n, 'thing', 'things') + ': ' + parts.join(', ') : 'Nothing to fix here. The other hints need your decision.' };
  }
  // Title house style: sentence case. Words capitalised in the middle of a sentence in the story, acronyms and the allow list stay as they are.
  function titleStyleHint(title, story, settings) {
    var t = clean(title), allow = allowSet(settings);
    if (!t || t === t.toUpperCase()) return '';
    var st = String(story || ''), starts = sentenceStarts(st).map(function (x) { return x.pos; }), proper = {}, m, re = /[A-Z][a-z']*/g;
    ALWAYS_CAPITAL.split(' ').forEach(function (w) { proper[w] = 1; });
    while ((m = re.exec(st))) if (starts.indexOf(m.index) < 0 && !(m.index > 0 && /[.!?]/.test(st.charAt(m.index - 2)) && /\s/.test(st.charAt(m.index - 1)))) proper[m[0].toLowerCase().replace(/['’]s$/, '')] = 1;
    // 1. The first letter. A title that starts with a small letter needs a capital, nothing else.
    var firstLetter = t.match(/[A-Za-z]/);
    if (firstLetter && firstLetter[0] === firstLetter[0].toLowerCase()) {
      var up = t.replace(/[A-Za-z]/, function (c) { return c.toUpperCase(); });
      return up === t ? '' : 'Start the title with a capital: \u2018' + up + '\u2019.';
    }
    // 2. Title Case. Only when most of the words after the first are capitalised.
    var SMALL = ' a an the at in on of to for and or but with by from is are as ', toks = t.split(' '), bad = [], capN = 0, wordN = 0;
    var fixed = toks.map(function (w, i) {
      var core = w.replace(/^[^A-Za-z]+|[^A-Za-z']+$/g, '');
      if (!core || i === 0 || SMALL.indexOf(' ' + core.toLowerCase() + ' ') >= 0) return w;
      wordN++;
      if (!/^[A-Z][a-z']*$/.test(core) || core === 'I') return w;
      capN++;
      if (core.length < 2 || allow[core.toUpperCase()] || proper[core.toLowerCase().replace(/['\u2019]s$/, '')]) return w;
      bad.push(core); return w.replace(core, core.toLowerCase());
    });
    if (bad.length < 3 || capN * 2 <= wordN) return '';
    var result = fixed.join(' ');
    if (result === t) return '';
    var shown = bad.slice(0, 3).map(function (x) { return '\u2018' + x + '\u2019'; });
    var names = bad.length > 3 ? shown.join(', ') : shown.length > 1 ? shown.slice(0, -1).join(', ') + ' and ' + shown[shown.length - 1] : shown[0];
    return 'The title is not in sentence case: ' + names + (bad.length > 3 ? ' and ' + (bad.length - 3) + ' more' : '') + (bad.length === 1 ? ' starts' : ' start') + ' with a capital. Try \u2018' + result + '\u2019.';
  }
  // Names in a caption that look like a different spelling of a name in the story, for example Hamish and Hamesh.
  function nameMismatches(caption, story) {
    var cw = (String(caption || '').match(/[A-Z][a-z]{3,}/g) || []), sw = (String(story || '').match(/[A-Z][a-z]{3,}/g) || []);
    var lowerStory = String(story || '').toLowerCase(), out = [], seen = {};
    cw.forEach(function (c) {
      if (seen[c]) return; seen[c] = 1;
      if (new RegExp('\\b' + c.toLowerCase() + '\\b').test(lowerStory)) return;
      for (var i = 0; i < sw.length; i++) {
        var w = sw[i], a = c.toLowerCase(), b = w.toLowerCase();
        if (a === b || a.charAt(0) !== b.charAt(0) || Math.abs(a.length - b.length) > 1) continue;
        if (a.indexOf(b) === 0 || b.indexOf(a) === 0) continue;       // plural or ending change, not a name slip
        if (editDistance(a, b) === 1) { out.push({ caption: c, story: w }); return; }
      }
    });
    return out;
  }
  function nameHintText(m) { return "Check the spelling: '" + m.story + "' in the article, '" + m.caption + "' here."; }

  // Word by word difference. Returns [{t:'same'|'del'|'add', w:'word'}].
  function diffWords(a, b) {
    var x = clean(a) ? clean(a).split(' ') : [], y = clean(b) ? clean(b).split(' ') : [], n = x.length, m = y.length, i, j, L = [];
    for (i = 0; i <= n; i++) { L[i] = []; for (j = 0; j <= m; j++) L[i][j] = 0; }
    for (i = n - 1; i >= 0; i--) for (j = m - 1; j >= 0; j--) L[i][j] = x[i] === y[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
    var out = []; i = 0; j = 0;
    while (i < n && j < m) {
      if (x[i] === y[j]) { out.push({ t: 'same', w: x[i] }); i++; j++; }
      else if (L[i + 1][j] >= L[i][j + 1]) { out.push({ t: 'del', w: x[i++] }); }
      else { out.push({ t: 'add', w: y[j++] }); }
    }
    while (i < n) out.push({ t: 'del', w: x[i++] });
    while (j < m) out.push({ t: 'add', w: y[j++] });
    return out;
  }

  /* ---------- copy editing ---------- */
  // Why an editor cannot edit this story right now, or '' when editing is allowed.
  function editLock(sub, issue) {
    if (sub.status === 'Declined' || sub.status === 'Withdrawn') return 'This article is ' + sub.status.toLowerCase() + ', so it cannot be edited: reopen it first.';
    if (sub.status === 'Accepted' && issue && !issueEditable(issue) && !heldByEditor(sub)) return 'Locked: waiting for approval. Use Withdraw from approval to edit.';
    return '';
  }
  // Only an editor edits, only before the newsletter goes to the client. The writer’s original is kept the first time.
  function editStory(sub, issue, edits, role, who, whenIso, whenText, settings) {
    if (!hasRole(role, 'Editor')) return { ok: false, message: 'Only editors can edit an article.', fix: 'Only editors can edit an article: ask an editor.' };
    var lock = editLock(sub, issue); if (lock) return { ok: false, message: lock, fix: '' };
    var t = clean(edits && edits.title), st = String((edits && edits.story) || '').replace(/[ \t]+$/gm, '').trim();
    var bad = textProblem(t, st, settings); if (bad) return bad;
    var titleChanged = t !== sub.title, textChanged = clean(st) !== clean(sub.story);
    if (!titleChanged && !textChanged) return { ok: false, message: 'Nothing has changed yet.', fix: 'Change the title or the text before you save.' };
    if (!sub.original) sub.original = { title: sub.title, story: sub.story };
    sub.title = t; sub.story = st; sub.editedBy = clean(who); sub.editedOn = whenIso;
    var what = titleChanged && textChanged ? 'title and article text' : titleChanged ? 'title' : 'article text';
    logIt(sub, who, whenIso, '', '', 'Edited the ' + what + ' (contributor’s original kept)');
    return { ok: true, message: 'Saved: ' + what + ' edited by ' + clean(who) + ', ' + (whenText || '') };
  }
  // The editor says two stories are not repeats. Both stop showing the flag. A note is optional.
  function markNotRepeat(sub, other, note, who, whenIso) {
    if (!other) return { ok: false, message: 'There is no other article to compare.', fix: '' };
    var n = clean(note); if (n.length > 300) return { ok: false, message: 'The note is too long.', fix: 'The note is too long: keep it under 300 characters.' };
    sub.notRepeat = (sub.notRepeat || []).concat([other.ref]); other.notRepeat = (other.notRepeat || []).concat([sub.ref]);
    logIt(sub, who, whenIso, '', '', 'Marked as not a repeat of \u201C' + other.title + '\u201D' + (n ? ': ' + n : ''));
    logIt(other, who, whenIso, '', '', 'Marked as not a repeat of \u201C' + sub.title + '\u201D' + (n ? ': ' + n : ''));
    return { ok: true };
  }
  // Returns refs of earlier submissions that look like the same story.
  function findRepeats(sub, others) {
    var hits = [];
    (others || []).forEach(function (o) {
      if (o.ref === sub.ref) return;
      // A story that is declined or withdrawn is no longer a repeat of anything. An editor can also say "not a repeat".
      if (o.status === 'Declined' || o.status === 'Withdrawn') return;
      if ((sub.notRepeat || []).indexOf(o.ref) >= 0 || (o.notRepeat || []).indexOf(sub.ref) >= 0) return;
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
      if (f.status && f.status !== 'all' && effStatus(s) !== f.status) return false;
      if (f.repeatOnly && !(s.repeats && s.repeats.length)) return false;
      if (f.flaggedOnly && !(s.flags && s.flags.length)) return false;
      if (q && (s.title + ' ' + s.name + ' ' + s.ref).toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
  }

  // Client team only ever gets Accepted stories of one issue, in print order, and no email or internal notes.
  function clientView(subs, issueId, categories) {
    return orderStories(subs, issueId, categories).map(function (s) {
      return { ref: s.ref, title: s.title, name: s.name, story: s.story, category: s.category || '', pages: estimatePages(s), edited: !!s.original, editedOn: s.editedOn || '',
        clientAnswer: s.clientAnswer || null, sentBack: s.sentBack || null,
        photos: (s.photos || []).map(function (p) { return { caption: p.caption, names: p.names, credit: p.credit, thumb: p.thumb }; }) };
    });
  }

  /* ---------- client approval ---------- */
  // Only the client team answers. Admin and Editor-in-chief can preview the client view but not answer.
  function canAnswerClient(role) { return hasRole(role, 'Approver'); }
  var CLIENT_ANSWERS = { approved: 'Approved', change: 'Changes requested' };
  // answer: 'approved' or 'change'. A change needs a comment. Only accepted stories can be answered.
  function setClientAnswer(sub, answer, comment, who, whenIso) {
    if (!CLIENT_ANSWERS[answer]) return { ok: false, message: 'Unknown answer.', fix: 'Choose Approve or Request changes.' };
    if (sub.status !== 'Accepted') return { ok: false, message: 'Only accepted articles can be answered.', fix: 'The article must be accepted before it can be answered.' };
    if (!clean(who)) return { ok: false, message: 'Say who is answering.', fix: 'Sign in to answer.' };
    var c = clean(comment);
    if (answer === 'change' && !c) return { ok: false, message: 'Enter the changes needed.', fix: 'Enter the changes needed.' };
    if (c.length > 500) return { ok: false, message: 'The note is too long.', fix: 'The note is too long: keep it under 500 characters.' };
    sub.clientAnswer = { answer: answer, comment: answer === 'change' ? c : '', when: whenIso, who: clean(who) }; sub.recheck = false; sub.sentBack = null;
    var note = answer === 'approved' ? 'Approver approved' : 'Approver asked for a change: ' + c;
    sub.log = (sub.log || []).concat([{ when: whenIso, who: clean(who), note: note }]);
    return { ok: true };
  }
  function clearClientAnswer(sub, who, whenIso) {
    if (!sub.clientAnswer) return { ok: false, message: 'There is no answer to change.', fix: '' };
    sub.clientAnswer = null;
    sub.log = (sub.log || []).concat([{ when: whenIso, who: clean(who), note: 'Approver answer withdrawn' }]);
    return { ok: true };
  }
  // Progress over the accepted stories of one issue (or all if no issue is given).
  function clientProgress(subs, issueId) {
    var sel = subs.filter(function (s) { return s.status === 'Accepted' && (!issueId || s.issueId === issueId); });
    var a = sel.filter(function (s) { return s.clientAnswer && s.clientAnswer.answer === 'approved'; }).length;
    var c = sel.filter(function (s) { return s.clientAnswer && s.clientAnswer.answer === 'change'; }).length;
    var total = sel.length;
    return { total: total, approved: a, change: c, waiting: total - a - c, allApproved: total > 0 && a === total };
  }

  /* ---------- roles and access ---------- */
  var ROLES = ['Contributor', 'Editor', 'Approver', 'Admin'];
  // A person can hold several roles. They are stored as one text, "Admin, Editor", and their access is the combined access of all of them.
  function rolesOf(role) { return Array.isArray(role) ? role.slice() : String(role || '').split(',').map(function (r) { return clean(r); }).filter(Boolean); }
  function joinRoles(list) { return ROLES.filter(function (r) { return list.indexOf(r) >= 0; }).join(', '); }
  // One label for a set of roles, in process order: "Editor", "Editor and Admin", "Editor, Approver and Admin".
  function roleLabel(role) { var l = ROLES.filter(function (r) { return rolesOf(role).indexOf(r) >= 0; }); return l.length < 2 ? (l[0] || '') : l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1]; }
  var ROLE_DOES = { 'Editor': 'Decides on articles and plans each newsletter.', 'Approver': 'Approves each newsletter before it goes out.', 'Admin': 'Sets up newsletters, checks and users.',
    'Editor and Approver': 'Plans and approves each newsletter.', 'Editor and Admin': 'Sets up the system and plans each newsletter.', 'Approver and Admin': 'Sets up the system and approves each newsletter.',
    'Editor, Approver and Admin': 'Sets up the system, plans and approves each newsletter.', 'Contributor': 'Sends articles and follows them.' };
  function roleDoes(role) { return ROLE_DOES[roleLabel(role)] || ''; }
  function hasRole(role, r) { return rolesOf(role).indexOf(r) >= 0; }
  // Each section belongs to the roles listed. The Send a story page is open to people who are not signed in (they count as Contributor).
  var VIEW_ACCESS = {
    form: ['Contributor'],
    mine: ['Contributor'],
    writer: ROLES.slice(),
    team: ['Editor'],
    client: ['Approver'],
    reports: ['Editor'],
    newsletters: ['Editor'],
    admin: ['Admin'],
    users: ['Admin']
  };
  function canAccess(role, view) { var a = VIEW_ACCESS[view]; return !!a && rolesOf(role).some(function (r) { return a.indexOf(r) >= 0; }); }
  // Editors decide statuses. Nobody else changes a status.
  function canChangeStatus(role, to) {
    if (STATUSES.indexOf(to) < 0) return false;
    return hasRole(role, 'Editor');
  }
  // The table shown on the Maintain users page.
  var ROLE_TABLE = [
    { role: 'Contributor', signIn: 'Own account', sees: 'Send an article, and My articles', does: 'Sends articles and follows them.' },
    { role: 'Editor', signIn: 'Google sign-in', sees: 'Articles (Inbox, Declined), Newsletters, Reports', does: 'Decides on articles and plans each newsletter.' },
    { role: 'Approver', signIn: 'Google sign-in', sees: 'For approval', does: 'Approves each newsletter before it goes out.' },
    { role: 'Admin', signIn: 'Google sign-in', sees: 'Admin (Maintain newsletters, Maintain categories, Maintain checks, Maintain users)', does: 'Sets up newsletters, checks and users.' }
  ];

  /* ---------- users and access ---------- */
  var USER_STATUSES = ['Active', 'Invited', 'Removed'];
  function findUser(users, email) {
    var e = clean(email).toLowerCase();
    for (var i = 0; i < (users || []).length; i++) if (clean(users[i].email).toLowerCase() === e) return users[i];
    return null;
  }
  // The role a signed-in email may act as. Removed or unknown emails get nothing.
  function roleOf(users, email) {
    var u = findUser(users, email);
    return u && u.status !== 'Removed' ? (joinRoles(rolesOf(u.role)) || u.role) : null;
  }
  function countRole(users, role) { return (users || []).filter(function (u) { return hasRole(u.role, role) && u.status !== 'Removed'; }).length; }
  // The last Admin and the last Client team user cannot lose that role.
  // Every staff role must stay with at least one person who can sign in (Active or Invited), so no editing locks the work out.
  var GUARDED = ['Editor', 'Approver', 'Admin'];
  function lastOfRole(users, u, newRoles) {
    var keep = rolesOf(newRoles);
    for (var k = 0; k < GUARDED.length; k++) {
      var r = GUARDED[k];
      if (hasRole(u.role, r) && keep.indexOf(r) < 0 && countRole(users, r) <= 1) {
        return { ok: false, message: 'There must be at least one ' + r + '.', fix: 'Make someone else ' + (r === 'Editor' ? 'an Editor' : r === 'Approver' ? 'an Approver' : 'an Admin') + ' first.', role: r };
      }
    }
    return null;
  }
  function activeAdmins(users) { return countRole(users, 'Admin'); }
  function inviteUser(users, u, nowIso) {
    var errs = validateMember({ name: u.name, email: u.email, role: u.role }, users);
    if (rolesOf(u.role).indexOf('Contributor') >= 0) errs.push({ field: 'role', message: 'Contributors do not sign in.', fix: 'Contributors do not sign in. Choose Editor, Approver or Admin.' });
    if (errs.length) return { ok: false, errors: errs };
    var rec = { name: clean(u.name), email: clean(u.email), role: joinRoles(rolesOf(u.role)), status: 'Invited', lastActive: '' };
    users.push(rec);
    return { ok: true, user: rec };
  }
  // roles is one role or a list. A person can hold several. Contributors do not sign in.
  function changeRole(users, email, roles, actorEmail) {
    var u = findUser(users, email), list = rolesOf(roles);
    if (!u || u.status === 'Removed') return { ok: false, message: 'No such user.', fix: '' };
    if (!list.length) return { ok: false, message: 'Pick at least one role.', fix: 'Select at least one role.' };
    if (list.some(function (r) { return ROLES.indexOf(r) < 0 || r === 'Contributor'; })) return { ok: false, message: 'Pick a role.', fix: 'Choose Editor, Approver or Admin.' };
    if (clean(actorEmail).toLowerCase() === clean(email).toLowerCase()) return { ok: false, message: 'You cannot change your own role.', fix: 'Ask another admin to change your role.' };
    var last = lastOfRole(users, u, list); if (last) return last;
    u.role = joinRoles(list); return { ok: true };
  }
  // Edit name, email and roles together. Your own row can change name and email, not roles.
  function updateUser(users, email, ch, actorEmail) {
    var u = findUser(users, email);
    if (!u) return { ok: false, errors: [{ field: 'name', message: 'No such user.', fix: 'No such user.' }] };
    var self = clean(actorEmail).toLowerCase() === clean(email).toLowerCase(), rl = self ? rolesOf(u.role) : rolesOf(ch.roles);
    var errs = validateMember({ name: ch.name, email: ch.email, role: rl }, users.filter(function (x) { return x !== u; }));
    if (!self && rl.indexOf('Contributor') >= 0) errs.push({ field: 'role', message: 'Contributors do not sign in.', fix: 'Choose Editor, Approver or Admin.' });
    if (errs.length) return { ok: false, errors: errs };
    if (!self && u.status !== 'Removed') { var last = lastOfRole(users, u, rl); if (last) return { ok: false, errors: [{ field: 'role', message: last.message, fix: last.fix }] }; }
    u.name = clean(ch.name); u.email = clean(ch.email); if (!self) u.role = joinRoles(rl);
    return { ok: true };
  }
  function restoreUser(users, email) {
    var u = findUser(users, email); if (!u || u.status !== 'Removed') return { ok: false, message: 'No such user.', fix: '' };
    u.status = u.prevStatus || 'Active'; delete u.prevStatus; return { ok: true };
  }
  function removeUser(users, email, actorEmail) {
    var u = findUser(users, email);
    if (!u || u.status === 'Removed') return { ok: false, message: 'No such user.', fix: '' };
    if (clean(actorEmail).toLowerCase() === clean(email).toLowerCase()) return { ok: false, message: 'You cannot remove yourself.', fix: 'Ask another admin to remove you.' };
    var last = lastOfRole(users, u, []); if (last) return last;
    u.prevStatus = u.status; u.status = 'Removed'; return { ok: true };
  }
  // Signing in: only Active or Invited users. An invited user becomes Active.
  function signIn(users, email, nowIso) {
    var u = findUser(users, email);
    if (!u) return { ok: false, message: 'This email address has no access.', fix: 'This email address has no access. Ask an admin for an invitation.' };
    if (u.status === 'Removed') return { ok: false, message: 'This account has been removed.', fix: 'This account was removed. Ask an admin.' };
    u.status = 'Active'; u.lastActive = nowIso;
    return { ok: true, user: u };
  }

  /* ---------- issue planning ---------- */
  var WORDS_PER_PAGE = 250, PHOTO_PAGES = 0.25;
  function quarterUp(x) { return Math.max(0.25, Math.ceil(x * 4 - 1e-9) / 4); }
  // Planned space in pages: the editor's own figure if set, otherwise an estimate from words and photos.
  function estimatePages(sub) {
    if (typeof sub.pages === 'number' && sub.pages > 0) return sub.pages;
    return quarterUp(countWords(sub.story) / WORDS_PER_PAGE + (sub.photos || []).length * PHOTO_PAGES);
  }
  function inIssue(subs, issueId) { return subs.filter(function (s) { return s.issueId === issueId && s.status === 'Accepted'; }); }
  function statusCounts(subs) {
    var c = {}; STATUSES.forEach(function (x) { c[x] = 0; });
    subs.forEach(function (s) { if (c.hasOwnProperty(s.status)) c[s.status]++; });
    return c;
  }
  function sumPages(list) { return list.reduce(function (a, s) { return a + estimatePages(s); }, 0); }
  // Stories in the inbox: not in any issue yet.
  // An accepted article the approver asked to change waits with the editor, who decides what happens next.
  function heldByEditor(s) { return !!s && s.status === 'Accepted' && !!s.clientAnswer && s.clientAnswer.answer === 'change'; }
  function effStatus(s) { return heldByEditor(s) ? 'Approver changes' : (s.status === 'Accepted' && s.recheck && !s.clientAnswer) ? 'Approver to check' : s.status; }
  function inbox(subs) { return subs.filter(function (s) { return s.status === 'New' || s.status === 'In review' || s.status === 'Changes requested' || heldByEditor(s); }); }
  // The editor has copy-edited the article; it goes back to the approver as waiting.
  function sendBackToApprover(sub, who, whenIso, note) {
    if (!heldByEditor(sub)) return { ok: false, message: 'This article is not waiting on changes.', fix: 'This article is not waiting on changes from the approver.' };
    var edited = !!sub.editedOn && String(sub.editedOn).slice(0, 10) >= String(sub.clientAnswer.when).slice(0, 10), n = clean(note);
    if (!edited && !n) return { ok: false, message: 'Make a change or enter what you changed.', fix: 'Make a change or enter what you changed.' };
    sub.clientAnswer = null; sub.recheck = true; sub.sentBack = { note: n, who: clean(who), when: whenIso, edited: edited };
    sub.log = (sub.log || []).concat([{ when: whenIso, who: clean(who), note: 'Sent back to the approver after the requested change' + (n ? ': ' + n : '') }]);
    return { ok: true };
  }
  function issueSummary(issue, subs) {
    var accepted = inIssue(subs, issue.id);
    var undecided = subs.filter(function (s) { return s.status === 'New' || s.status === 'In review' || s.status === 'Changes requested'; });
    var planned = sumPages(accepted), maybe = sumPages(undecided);
    return { planned: planned, maybe: maybe, needed: issue.pages, gap: Math.max(0, issue.pages - planned), over: Math.max(0, planned - issue.pages),
      acceptedCount: accepted.length, undecidedCount: undecided.length, counts: statusCounts(subs) };
  }
  function daysBetween(fromIso, toIso) { return Math.round((Date.parse(toIso.slice(0, 10)) - Date.parse(fromIso.slice(0, 10))) / 86400000); }
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function dayMonth(iso) { return Number(iso.slice(8, 10)) + ' ' + MONTHS[Number(iso.slice(5, 7)) - 1]; }
  // Pages are shown with no trailing zeros (6, 4.5, 1.25), with "page" for exactly one and "pages" otherwise.
  function fmtPages(x) { return String(Math.round(x * 100) / 100); }
  function pagesText(x) { return fmtPages(x) + (Math.round(x * 100) === 100 ? ' page' : ' pages'); }
  function daysWord(d) { return d < 0 ? 'passed' : d === 0 ? 'today' : d === 1 ? '1 day' : d + ' days'; }
  // One line for the top of the Issues tab.
  function issueLine(issue, subs, todayIso) {
    var sm = issueSummary(issue, subs), d = daysBetween(todayIso, issue.deadline);
    return sm.acceptedCount + ' ' + (sm.acceptedCount === 1 ? 'article' : 'articles') + ' accepted, ' + fmtPages(sm.planned) + ' of ' + fmtPages(issue.pages) + ' pages, deadline ' + dayMonth(issue.deadline) + ' ' + issue.deadline.slice(0, 4) + ' (' + daysWord(d) + ')';
  }
  function issueHeadline(issue, subs, todayIso) { return (issue.label || issue.short || issue.name) + ': ' + issueLine(issue, subs, todayIso); }
  // One place that counts the Inbox. Every tab, list and report takes its numbers from here.
  function inboxCounts(subs) {
    var n = { 'New': 0, 'In review': 0, 'Changes requested': 0, 'Approver changes': 0 };
    inbox(subs).forEach(function (s) { n[effStatus(s)]++; });
    return { total: n['New'] + n['In review'] + n['Changes requested'] + n['Approver changes'], approverChanges: n['Approver changes'], newCount: n['New'], inReview: n['In review'], changes: n['Changes requested'], waiting: n['New'] + n['In review'],
      declined: subs.filter(function (s) { return s.status === 'Declined'; }).length };
  }
  var CHECK_DAYS = 14;
  var RISK_RULE = 'On track: every page is filled, or more than 14 days are left. Check: some pages are still to fill with 14 days or fewer left, or the accepted articles are over the space. Action needed: fewer than 2 days are left, or the deadline has passed, and pages are still to fill.';
  // One plain sentence about the deadline. level is On track, Check or At risk.
  function deadlineRisk(issue, subs, todayIso) {
    var sm = issueSummary(issue, subs), days = daysBetween(todayIso, issue.deadline), level = 'On track', why;
    var one = Math.abs(sm.gap - 1) < 1e-9, empty = pagesText(sm.gap);
    if (sm.gap > 0 && days < 2) {
      level = 'At risk';
      why = empty + ' to fill and ' + (days < 0 ? 'the deadline has passed.' : days === 0 ? 'the deadline is today.' : 'only 1 day left.');
    } else if (sm.gap > 0 && days > CHECK_DAYS) {
      why = empty + ' to fill, ' + days + ' days left.';
    } else if (sm.gap > 0) {
      level = 'Check'; why = empty + ' to fill, ' + days + ' days left.';
    } else if (sm.over > 0) {
      level = 'Check'; why = 'Accepted articles are ' + pagesText(sm.over) + ' over the space.';
    } else why = 'On track: all ' + fmtPages(sm.needed) + ' pages filled.';
    var same = Math.abs(sm.maybe - sm.gap) < 1e-9;
    var wn = sm.undecidedCount + ' waiting ' + (sm.undecidedCount === 1 ? 'article' : 'articles') + ' would use ' + pagesText(sm.maybe);
    var sum = same ? wn + ', exactly the pages to fill.' : sm.maybe > sm.gap ? wn + ', ' + fmtPages(sm.maybe - sm.gap) + ' more than the pages to fill.'
      : wn + ', ' + fmtPages(sm.gap - sm.maybe) + ' fewer than the ' + fmtPages(sm.gap) + ' to fill.';
    return { level: level, why: why, sum: sum, daysLeft: days, summary: sm, shortfall: Math.max(0, sm.gap - sm.maybe), surplus: Math.max(0, sm.maybe - sm.gap) };
  }
  function contributorActivity(subs) {
    var m = {};
    subs.forEach(function (s) {
      var k = clean(s.email).toLowerCase() || clean(s.name).toLowerCase();
      var r = m[k] || (m[k] = { name: s.name, email: s.email, submissions: 0, accepted: 0, declined: 0, latest: '' });
      r.submissions++; if (s.status === 'Accepted') r.accepted++; if (s.status === 'Declined') r.declined++;
      if (s.submitted > r.latest) r.latest = s.submitted;
    });
    return Object.keys(m).map(function (k) { return m[k]; }).sort(function (a, b) { return b.accepted - a.accepted || b.submissions - a.submissions || (a.name < b.name ? -1 : 1); });
  }

  /* ---------- story life cycle ---------- */
  // New -> In review -> Accepted (in an issue) | Changes requested (back to New when the writer resends) | Declined.
  function logIt(sub, who, whenIso, from, to, note) {
    sub.log = (sub.log || []).concat([{ when: whenIso, who: clean(who), from: from, to: to, note: note }]);
  }
  function issueEditable(issue) { return !!issue && (issue.state === 'Planned' || issue.state === 'Open'); }
  function decidable(sub) { return sub.status === 'New' || sub.status === 'In review'; }
  // Opening a story marks it as in review by that person. Nobody has to click to say so.
  function openForReview(sub, who, whenIso) {
    if (!decidable(sub)) return { ok: false, message: 'This article is already decided.', fix: 'Use Move to another newsletter to change it.' };
    var name = clean(who), prev = sub.status === 'In review' && sub.reviewer ? sub.reviewer.name : '';
    if (prev === name) return { ok: true, changed: false };
    logIt(sub, who, whenIso, sub.status, 'In review', prev ? 'Review taken over from ' + prev : 'Review started');
    sub.status = 'In review'; sub.reviewer = { name: name, when: whenIso }; return { ok: true, changed: true };
  }
  function nextOrder(subs, issueId) { return inIssue(subs, issueId).reduce(function (m, s) { return Math.max(m, s.order || 0); }, 0) + 1; }
  function acceptStory(sub, issue, subs, who, whenIso, opts) {
    if (!decidable(sub)) return { ok: false, message: 'This article is already decided.', fix: 'Use Move to another newsletter to change it.' };
    if (!issue) return { ok: false, message: 'Select a newsletter.', fix: 'Select a newsletter.' };
    if (!issueEditable(issue)) return { ok: false, message: issue.name + ' is locked.', fix: 'That newsletter is locked: choose one that is still open.' };
    // Every problem is reported at once, in field order (Category, then Pages planned).
    var cat0 = opts && opts.category !== undefined ? opts.category : sub.category, errs = [];
    if (!clean(cat0 || '')) errs.push({ message: 'Select a category.', fix: 'Select a category.', field: 'category' });
    var pg = opts && opts.pages !== undefined && String(opts.pages).trim() !== '' ? Math.round(Number(opts.pages) * 4) / 4 : null;
    if (opts && opts.pages !== undefined && String(opts.pages).trim() === '') errs.push({ message: 'Enter the pages planned.', fix: 'Enter the pages planned.', field: 'pages' });
    else if (pg !== null && !(pg >= 0.25 && pg <= 20)) errs.push({ message: 'Enter pages from 0.25 to 20, such as 1.5.', fix: 'Enter pages from 0.25 to 20, such as 1.5.', field: 'pages' });
    if (errs.length) return { ok: false, message: errs[0].message, fix: errs[0].fix, field: errs[0].field, errors: errs };
    if (opts && opts.category !== undefined && opts.category !== sub.category) { logIt(sub, who, whenIso, '', '', 'Category set to ' + (opts.category || 'none')); sub.category = opts.category; }
    if (pg !== null && pg !== estimatePages(sub)) { logIt(sub, who, whenIso, '', '', 'Planned space set to ' + pagesText(pg)); sub.pages = pg; }
    var from = sub.status;
    sub.order = nextOrder(subs, issue.id); sub.issueId = issue.id; sub.status = 'Accepted'; sub.clientAnswer = null;
    logIt(sub, who, whenIso, from, 'Accepted', 'Accepted for ' + issue.name); return { ok: true };
  }
  function askChanges(sub, note, who, whenIso) {
    var n = clean(note);
    if (!decidable(sub)) return { ok: false, message: 'This article is already decided.', fix: 'Use Move to another newsletter to change it.' };
    if (!n) return { ok: false, message: 'Enter the changes needed.', fix: 'Enter the changes needed.' };
    if (n.length > 500) return { ok: false, message: 'The note is too long.', fix: 'The note is too long: keep it under 500 characters.' };
    var from = sub.status; sub.status = 'Changes requested'; sub.writerNote = n;
    logIt(sub, who, whenIso, from, 'Changes requested', 'Asked the contributor for changes: ' + n); return { ok: true };
  }
  function declineStory(sub, reason, who, whenIso) {
    var n = clean(reason);
    if (!decidable(sub)) return { ok: false, message: 'This article is already decided.', fix: 'Use Move to another newsletter to change it.' };
    if (!n) return { ok: false, message: 'Enter a reason.', fix: 'Enter a reason for the contributor.' };
    if (n.length > 500) return { ok: false, message: 'The reason is too long.', fix: 'The reason is too long: keep it under 500 characters.' };
    var from = sub.status; sub.status = 'Declined'; sub.declineReason = n; sub.issueId = null;
    logIt(sub, who, whenIso, from, 'Declined', 'Declined: ' + n); return { ok: true };
  }
  // The contributor sends a new version through the private link. The story goes back to the inbox as New.
  function resendStory(sub, edits, whenIso) {
    if (sub.status !== 'Changes requested' && sub.status !== 'Withdrawn') return { ok: false, message: 'There is nothing to resend.', fix: '' };
    var from = sub.status;
    var t = clean(edits && edits.title), st = String((edits && edits.story) || '').trim();
    if (!t) return { ok: false, field: 'title', message: 'The title is missing.', fix: 'Enter a title for the article.' };
    var lenErr = textProblem(t, st, edits && edits.settings); if (lenErr) return lenErr;
    var wn = clean(edits && edits.note);
    if (from === 'Changes requested' && t === sub.title && st === String(sub.story || '').trim() && !wn) return { ok: false, message: 'Make a change or enter what you changed.', fix: 'Make a change or enter what you changed.', field: 'note' };
    sub.title = t; sub.story = st; sub.status = 'New'; sub.writerNote = ''; sub.reviewer = null; sub.submitted = whenIso; sub.contribNote = wn;
    logIt(sub, sub.name, whenIso, from, 'New', (from === 'Withdrawn' ? 'Sent again by the contributor' : 'Contributor sent a new version') + (wn ? ': ' + wn : '')); return { ok: true };
  }
  // An editor reopens a declined story. It goes back to the Inbox as New.
  function reopenStory(sub, who, whenIso) {
    if (sub.status !== 'Declined') return { ok: false, message: 'Only a declined article can be reopened.', fix: '' };
    sub.status = 'New'; sub.declineReason = ''; sub.reviewer = null;
    logIt(sub, who, whenIso, 'Declined', 'New', 'Reopened by the editor. It is back in the Inbox'); return { ok: true };
  }
  // The writer sends a withdrawn article again. It goes back to the Inbox as New.
  function sendAgain(sub, who, whenIso) {
    if (sub.status !== 'Withdrawn') return { ok: false, message: 'Only a withdrawn article can be sent again.', fix: '' };
    sub.status = 'New'; sub.reviewer = null; sub.writerNote = ''; sub.submitted = whenIso;
    logIt(sub, who, whenIso, 'Withdrawn', 'New', 'Sent again by the contributor'); return { ok: true };
  }
  // The writer can take a story back until it is accepted.
  function canWithdraw(sub) { return sub.status === 'New' || sub.status === 'In review' || sub.status === 'Changes requested'; }
  function withdrawStory(sub, who, whenIso) {
    if (!canWithdraw(sub)) return { ok: false, message: sub.status === 'Accepted' ? 'This article is already accepted.' : 'This article cannot be withdrawn.', fix: sub.status === 'Accepted' ? 'Ask the editor to take it out of the newsletter.' : '' };
    var from = sub.status; sub.status = 'Withdrawn'; sub.reviewer = null; sub.writerNote = '';
    logIt(sub, who, whenIso, from, 'Withdrawn', 'Withdrawn by the contributor'); return { ok: true };
  }
  // An accepted story that is not right for its issue (for example the client asked for a change). mode is 'inbox' or 'changes'. A reason is needed.
  function pullFromIssue(sub, issue, mode, reason, who, whenIso) {
    var n = clean(reason);
    if (sub.status !== 'Accepted') return { ok: false, message: 'Only an accepted article can be taken out of a newsletter.', fix: '' };
    if (!issueEditable(issue) && !heldByEditor(sub)) return { ok: false, message: (issue ? issue.name : 'This newsletter') + ' is locked.', fix: 'This newsletter is locked while it waits for approval: take it back from the approver first.' };
    if (!n) return { ok: false, message: 'Enter a reason.', fix: 'Enter a reason.' };
    if (n.length > 500) return { ok: false, message: 'The note is too long.', fix: 'The note is too long: keep it under 500 characters.' };
    if (mode !== 'inbox' && mode !== 'changes') return { ok: false, message: 'Unknown choice.', fix: '' };
    sub.issueId = null; sub.order = null; sub.clientAnswer = null;
    if (mode === 'changes') { sub.status = 'Changes requested'; sub.writerNote = n; logIt(sub, who, whenIso, 'Accepted', 'Changes requested', 'Taken out of ' + issue.name + ' and the contributor asked for changes: ' + n); }
    else { sub.status = 'New'; logIt(sub, who, whenIso, 'Accepted', 'New', 'Taken out of ' + issue.name + ' and sent back to the Inbox: ' + n); }
    return { ok: true };
  }
  // What the writer sees: plain words, and whether the story is still in progress or finished.
  function writerStatus(sub, issues) {
    var i = (issues || []).filter(function (x) { return x.id === sub.issueId; })[0];
    switch (sub.status) {
      case 'New': return { label: 'Received', group: 'progress', note: '' };
      case 'In review': return { label: 'In review', group: 'progress', note: '' };
      case 'Changes requested': return { label: 'Changes requested', group: 'progress', note: '' };
      case 'Accepted':
        if (i && i.state === 'Published') return { label: 'Published', group: 'finished', note: '' };
        return { label: 'Accepted', group: 'progress', note: '' };
      case 'Declined': return { label: 'Declined', group: 'finished', note: '' };
      case 'Withdrawn': return { label: 'Withdrawn', group: 'finished', note: '' };
    }
    return { label: sub.status, group: 'progress', note: '' };
  }
  function storiesOf(subs, email) { var e = clean(email).toLowerCase(); return subs.filter(function (s) { return clean(s.email).toLowerCase() === e; }).sort(function (a, b) { return a.submitted < b.submitted ? 1 : a.submitted > b.submitted ? -1 : 0; }); }
  function moveStory(sub, toIssue, fromIssue, subs, who, whenIso) {
    if (sub.status !== 'Accepted') return { ok: false, message: 'Only accepted articles can be moved.', fix: '' };
    if (!toIssue || toIssue.id === sub.issueId) return { ok: false, message: 'Select a different newsletter.', fix: 'Select a different newsletter.' };
    if (!issueEditable(fromIssue)) return { ok: false, message: (fromIssue ? fromIssue.name : 'This newsletter') + ' is locked.', fix: 'The newsletter this article is in is locked: ask the approver to change their answer first.' };
    if (!issueEditable(toIssue)) return { ok: false, message: toIssue.name + ' is locked.', fix: 'That newsletter is locked: choose one that is still open.' };
    sub.order = nextOrder(subs, toIssue.id); sub.issueId = toIssue.id; sub.clientAnswer = null;
    logIt(sub, who, whenIso, 'Accepted', 'Accepted', 'Moved from ' + fromIssue.name + ' to ' + toIssue.name); return { ok: true };
  }
  // The label in a status pill: plain words plus the issue.
  function statusLabel(sub, issues) {
    if (heldByEditor(sub)) return 'Approver changes';
    if (effStatus(sub) === 'Approver to check') return 'Approver to check';
    if (sub.status === 'In review') return 'In review';
    if (sub.status !== 'Accepted') return sub.status;
    var i = (issues || []).filter(function (x) { return x.id === sub.issueId; })[0];
    if (i && i.state === 'Published') return 'Published';
    return 'Accepted';
  }
  // Longer form for sentences (not pills): names the newsletter.
  function statusLabelFull(sub, issues) {
    if (sub.status !== 'Accepted') return sub.status;
    var i = (issues || []).filter(function (x) { return x.id === sub.issueId; })[0];
    if (i && i.state === 'Published') return 'published in ' + (i.short || i.name);
    return 'accepted for ' + (i ? (i.short || i.name) : 'no newsletter');
  }

  /* ---------- issue board and approval ---------- */
  function orderStories(subs, issueId, categories) {
    var cats = categories || [];
    function ci(s) { var k = cats.indexOf(s.category); return k < 0 ? 999 : k; }
    return inIssue(subs, issueId).slice().sort(function (a, b) { return ci(a) - ci(b) || (a.order || 0) - (b.order || 0) || (a.ref < b.ref ? -1 : 1); });
  }
  // dir is -1 (up) or 1 (down). Stories only move within their own section.
  function moveInOrder(subs, issueId, categories, ref, dir) {
    var list = orderStories(subs, issueId, categories), i = -1;
    list.forEach(function (s, k) { if (s.ref === ref) i = k; });
    if (i < 0) return { ok: false };
    var j = i + dir;
    if (j < 0 || j >= list.length || (list[j].category || '') !== (list[i].category || '')) return { ok: false };
    var t = list[i]; list[i] = list[j]; list[j] = t;
    list.forEach(function (s, k) { s.order = k + 1; });
    return { ok: true };
  }
  function ordinal(n) { var t = n % 100, o = n % 10; return n + (t >= 11 && t <= 13 ? 'th' : o === 1 ? 'st' : o === 2 ? 'nd' : o === 3 ? 'rd' : 'th'); }
  // Put one story at a place in an issue: a section and a 0-based index among that section's stories.
  // Used by drag and drop, the grip menu and the arrow keys. The story may change section.
  function placeStory(subs, issueId, categories, ref, toCategory, toIndex, who, whenIso) {
    var list = orderStories(subs, issueId, categories), s = null;
    list.forEach(function (x) { if (x.ref === ref) s = x; });
    if (!s) return { ok: false, message: 'That article is not in this newsletter.', fix: '' };
    var cat = toCategory || '', before = (s.category || ''), oldIndex = list.filter(function (x) { return (x.category || '') === before; }).indexOf(s);
    var rest = list.filter(function (x) { return x !== s; });
    var peers = rest.filter(function (x) { return (x.category || '') === cat; });
    var idx = Math.max(0, Math.min(toIndex, peers.length)), at;
    if (!peers.length) at = rest.length; else if (idx < peers.length) at = rest.indexOf(peers[idx]); else at = rest.indexOf(peers[peers.length - 1]) + 1;
    s.category = cat;
    rest.splice(at, 0, s);
    rest.forEach(function (x, k) { x.order = k + 1; });
    var changedSection = before !== cat;
    if (changedSection) s.log = (s.log || []).concat([{ when: whenIso, who: clean(who), note: 'Category set to ' + (cat || 'none') }]);
    return { ok: true, changed: changedSection || oldIndex !== idx, changedSection: changedSection, position: idx + 1, total: peers.length + 1, category: cat };
  }
  // The only thing that can stop an issue going to the client is a story with no section. Photo checks happen when the story is sent in.
  function issueBlockers(issue, subs) {
    var out = [];
    inIssue(subs, issue.id).forEach(function (s) { if (!s.category) out.push({ ref: s.ref, title: s.title, reason: 'No category chosen' }); });
    return out;
  }
  function sendIssueForApproval(issue, subs, who, whenIso) {
    if (!issueEditable(issue)) return { ok: false, message: 'This newsletter has already been sent.', fix: '' };
    if (!inIssue(subs, issue.id).length) return { ok: false, message: 'There are no accepted articles in this newsletter.', fix: 'Accept at least one article from the Inbox first.' };
    var bl = issueBlockers(issue, subs);
    if (bl.length) return { ok: false, message: 'Not everything is settled yet.', fix: 'Resolve each item below, then send again.', blockers: bl };
    issue.state = 'Waiting for approval'; issue.sentOn = whenIso.slice(0, 10); issue.issueAnswer = null; issue.takenBack = null;
    // Approved answers stay when a newsletter is sent again. Only an article the editor sent back keeps its Waiting state.
    return { ok: true };
  }
    function approvalCheck(issue, subs) {
    var p = clientProgress(subs, issue.id), r = [];
    if (p.change) r.push(p.change + (p.change === 1 ? ' article with approver changes' : ' articles with approver changes'));
    if (p.waiting) r.push(p.waiting + (p.waiting === 1 ? ' article still needs' : ' articles still need') + ' your answer');
    return { ok: p.total > 0 && !r.length, reason: r.join(', ') };
  }
  function answerIssue(issue, answer, comment, who, whenIso, subs) {
    if (issue.state !== 'Waiting for approval') return { ok: false, message: 'This newsletter is not waiting for approval.', fix: '' };
    if (answer === 'approved') { var ac = approvalCheck(issue, subs || []); if (!ac.ok) return { ok: false, message: 'The newsletter cannot be approved yet.', fix: 'Answer every article with Approve before approving the newsletter (' + (ac.reason || 'there are no articles') + ').' }; }
    var c = clean(comment);
    if (answer !== 'approved' && answer !== 'change') return { ok: false, message: 'Unknown answer.', fix: 'Choose Approve newsletter or Request changes.' };
    if (answer === 'change' && !c) return { ok: false, message: 'Enter the changes needed.', fix: 'Enter the changes needed.' };
    if (c.length > 500) return { ok: false, message: 'The note is too long.', fix: 'The note is too long: keep it under 500 characters.' };
    issue.issueAnswer = { answer: answer, comment: answer === 'change' ? c : '', when: whenIso, who: clean(who) };
    issue.state = answer === 'approved' ? 'Approved' : 'Open'; issue.takenBack = null;
    return { ok: true };
  }
  // The editor takes an issue back from the client. A reason is needed. It is logged with who and when.
  function takeBackFromClient(issue, reason, who, whenIso) {
    if (issue.state !== 'Waiting for approval') return { ok: false, message: 'This newsletter is not waiting for approval.', fix: '' };
    var r = clean(reason);
    if (!r) return { ok: false, message: 'Enter a reason.', fix: 'Enter a reason.' };
    if (r.length > 300) return { ok: false, message: 'The reason is too long.', fix: 'The reason is too long: keep it under 300 characters.' };
    issue.state = 'Open'; issue.sentOn = null; issue.issueAnswer = null;
    issue.takenBack = { who: clean(who), when: whenIso, reason: r };
    issue.log = (issue.log || []).concat([{ when: whenIso, who: clean(who), note: 'Withdrawn from approval: ' + r }]);
    return { ok: true };
  }
  function publishIssue(issue, whenIso) {
    if (!validIsoDate(String(whenIso).slice(0, 10))) return { ok: false, message: 'The publish date is not a valid date.', fix: 'Enter the publish date, like 2 Jan 2027.' };
    if (issue.state !== 'Approved') return { ok: false, message: 'Only an approved newsletter can be published.', fix: 'Only an approved newsletter can be published: wait for the approver to approve it.' };
    issue.state = 'Published'; issue.publishedOn = whenIso.slice(0, 10); return { ok: true };
  }
  // When an issue goes out, the next planned issue starts taking stories by itself. Nobody has to click for it.
  function openNextIssue(issues) {
    var n = (issues || []).filter(function (i) { return i.state === 'Planned'; }).sort(function (a, b) { return a.deadline < b.deadline ? -1 : 1; })[0];
    if (n && !(issues || []).some(function (i) { return i.state === 'Open'; })) { n.state = 'Open'; return n; }
    return null;
  }
  // Pill words for an issue.
  // Stage shown on the issue card. An open issue with stories and nothing left to settle is Ready to send.
  function issueStage(issue, subs) {
    // Ready to send only when every page is filled and nothing is flagged.
    if (issue.state === 'Open' && inIssue(subs || [], issue.id).length && !issueBlockers(issue, subs || []).length && (function (q) { return q.gap === 0 && q.over === 0; })(issueSummary(issue, subs || []))) return 'Ready to send';
    return issueStateLabel(issue);
  }
  function issueStateLabel(issue) {
    return { Planned: 'Planned', Open: 'Open', 'Waiting for approval': 'Waiting for approval', Approved: 'Approved', Published: 'Published' }[issue.state] || issue.state;
  }

  /* ---------- admin validation ---------- */
  function validIsoDate(d) { return /^\d{4}-\d{2}-\d{2}$/.test(d || '') && !isNaN(Date.parse(d)) && new Date(d + 'T00:00:00Z').toISOString().slice(0, 10) === d; }
  function validateIssue(i, existing, todayIso) {
    var errs = [];
    if (!clean(i.name)) errs.push({ field: 'name', message: 'The newsletter needs a name.', fix: 'Enter a newsletter name.' });
    else if ((existing || []).some(function (x) { var k = function (v) { return clean(v).toLowerCase().replace(/ (issue|newsletter)$/, ''); }; return k(x.name) === k(i.name); })) errs.push({ field: 'name', message: 'There is already a newsletter with this name.', fix: 'Enter a newsletter name that is not already used.' });
    if (!validIsoDate(i.deadline)) errs.push({ field: 'deadline', message: 'The deadline is not a valid date.', fix: 'Enter the articles by date, like 18 Dec 2026.' });
    else if (i.deadline < todayIso) errs.push({ field: 'deadline', message: 'The deadline is in the past.', fix: 'Enter an articles by date that is today or later.' });
    if (!validIsoDate(i.approvalDue)) errs.push({ field: 'approvalDue', message: 'The approve by date is not a valid date.', fix: 'Enter the approve by date, like 22 Dec 2026.' });
    else if (validIsoDate(i.deadline) && i.approvalDue < i.deadline) errs.push({ field: 'approvalDue', message: 'The approve by date is before the articles by date.', fix: 'Enter an approve by date on or after the articles by date.' });
    if (!validIsoDate(i.publishDate)) errs.push({ field: 'publishDate', message: 'The publish date is not a valid date.', fix: 'Enter the publish date, like 2 Jan 2027.' });
    else if (validIsoDate(i.approvalDue) && i.publishDate < i.approvalDue) errs.push({ field: 'publishDate', message: 'The publish date is before the approve by date.', fix: 'Enter a publish date on or after the approve by date.' });
    var p = Number(i.pages);
    if (!(p >= 1 && p <= 100) || Math.floor(p) !== p) errs.push({ field: 'pages', message: 'The page count is not a whole number from 1 to 100.', fix: 'Enter the pages as a whole number from 1 to 100.' });
    return errs;
  }
  // Admin edits an issue that is still Planned or Open. Past dates are allowed only if they did not change.
  function updateIssue(issue, ch, existing, todayIso) {
    if (!issueEditable(issue)) return { ok: false, errors: [{ field: 'state', message: issue.name + ' is locked.', fix: 'This newsletter is locked: only Planned and Open newsletters can be changed.' }] };
    var next = { name: ch.name === undefined ? issue.name : clean(ch.name), deadline: ch.deadline, approvalDue: ch.approvalDue, publishDate: ch.publishDate, pages: ch.pages };
    var errs = validateIssue(next, (existing || []).filter(function (x) { return x.id !== issue.id; }), todayIso);
    errs = errs.filter(function (e) { return !(e.field === 'deadline' && next.deadline === issue.deadline && /past/.test(e.message)); });
    if (errs.length) return { ok: false, errors: errs };
    issue.name = next.name; issue.deadline = next.deadline; issue.approvalDue = next.approvalDue; issue.publishDate = next.publishDate; issue.pages = Number(next.pages);
    return { ok: true };
  }
  function validateCategory(name, list) {
    var n = clean(name);
    if (!n) return { ok: false, message: 'The category needs a name.', fix: 'Enter a category name.' };
    if (n.length > 40) return { ok: false, message: 'The name is too long.', fix: 'The name must be under 40 characters.' };
    if ((list || []).some(function (x) { return x.toLowerCase() === n.toLowerCase(); })) return { ok: false, message: 'This category already exists.', fix: 'Enter a category name that is not already used.' };
    return { ok: true, name: n };
  }
  function validateMember(m, list) {
    var errs = [];
    if (!clean(m.name)) errs.push({ field: 'name', message: 'The name is missing.', fix: 'Enter a name.' });
    var e = checkEmail(m.email);
    if (!clean(m.email)) errs.push({ field: 'email', message: 'Enter an email address.', fix: 'Enter an email address.' });
    else if (!e.ok) errs.push({ field: 'email', message: e.message, fix: e.fix });
    else if ((list || []).some(function (x) { return x.email.toLowerCase() === clean(m.email).toLowerCase(); })) errs.push({ field: 'email', message: 'This email address is already a user.', fix: 'Enter an email address that is not already used.' });
    var rl = rolesOf(m.role);
    if (!rl.length) errs.push({ field: 'role', message: 'Pick at least one role.', fix: 'Select at least one role.' });
    else if (rl.some(function (r) { return ROLES.indexOf(r) < 0; })) errs.push({ field: 'role', message: 'Pick a role.', fix: 'Choose Editor, Approver or Admin.' });
    return errs;
  }
  // The list shown on the Admin page under Data checks.
  var CHECKS = [
    { name: 'Required fields', looksFor: 'Name, email, title and article text are filled in.', runs: 'While typing', fix: 'Fill in each field that is marked as missing.' },
    { name: 'Article length', looksFor: 'The article is between the minimum and maximum word counts.', runs: 'While typing', fix: 'Keep the article between the shortest and longest word counts.' },
    { name: 'File type', looksFor: 'JPEG or PNG only. HEIC gets its own message.', runs: 'When a photo is added', fix: 'Send the photo as a JPEG or PNG.' },
    { name: 'Photo size', looksFor: 'Width and height meet the minimum, and the file is not too big.', runs: 'When a photo is added', fix: 'Choose a larger photo. It needs at least 800 × 600.' },
    { name: 'Sharpness', looksFor: 'A blur score against the strictness setting.', runs: 'When a photo is added', fix: 'Choose a sharper photo. This one is too blurry to print.' },
    { name: 'Caption and photo credit', looksFor: 'Each photo has a caption and a photo credit.', runs: 'While typing', fix: 'Fill in the missing caption or photo credit.' },
    { name: 'People and consent', looksFor: 'Each photo says \u201CNo people\u201D or that everyone in it has agreed to be in the newsletter, and names them.', runs: 'While typing, and again on the server', fix: 'Select who is in the photo.' },
    { name: 'Names re-read', looksFor: 'The sender has read the typed names again.', runs: 'Before sending', fix: 'Read the names again, then tick the box.' },
    { name: 'Possible repeat', looksFor: 'A similar title, or the same sender with a similar article.', runs: 'After sending', fix: 'The editor decides.' }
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
    STATUSES: STATUSES, fmtPages: fmtPages, pagesText: pagesText, issueLine: issueLine, inboxCounts: inboxCounts, RISK_RULE: RISK_RULE, issueBlockers: issueBlockers, approvalCheck: approvalCheck, updateIssue: updateIssue, countRole: countRole, ISSUE_STATES: ISSUE_STATES, inbox: inbox, issueHeadline: issueHeadline, dayMonth: dayMonth, openForReview: openForReview, acceptStory: acceptStory, askChanges: askChanges, declineStory: declineStory, resendStory: resendStory, moveStory: moveStory, reopenStory: reopenStory, withdrawStory: withdrawStory, sendAgain: sendAgain, lastOfRole: lastOfRole, canWithdraw: canWithdraw, pullFromIssue: pullFromIssue, writerStatus: writerStatus, storiesOf: storiesOf, openNextIssue: openNextIssue, statusLabel: statusLabel, statusLabelFull: statusLabelFull, issueEditable: issueEditable, orderStories: orderStories, moveInOrder: moveInOrder, placeStory: placeStory, ordinal: ordinal, sendIssueForApproval: sendIssueForApproval, takeBackFromClient: takeBackFromClient, answerIssue: answerIssue, publishIssue: publishIssue, issueStateLabel: issueStateLabel, issueStage: issueStage, inIssue: inIssue, STRICTNESS: STRICTNESS, DEFAULT_SETTINGS: DEFAULT_SETTINGS,
    mergeSettings: mergeSettings, fixFor: fixFor, FIX_MAX: FIX_MAX, scanStyle: scanStyle, styleReport: styleReport, autoFix: autoFix, titleStyleHint: titleStyleHint, textProblem: textProblem, titleHint: titleHint, nameMismatches: nameMismatches, nameHintText: nameHintText, diffWords: diffWords, editLock: editLock, editStory: editStory, TITLE_MAX: TITLE_MAX, clean: clean, countWords: countWords,
    toGrey: toGrey, laplacianVariance: laplacianVariance, sharpnessScore: sharpnessScore,
    blurThreshold: blurThreshold, isBlurry: isBlurry, sharpnessWord: sharpnessWord, analysisSize: analysisSize,
    checkFileType: checkFileType, checkSize: checkSize, parseNames: parseNames, nameReviewList: nameReviewList,
    checkEmail: checkEmail, checkPhoto: checkPhoto, checkForm: checkForm, photoFlags: photoFlags,
    similarity: similarity, repeatWhy: repeatWhy, markNotRepeat: markNotRepeat, findRepeats: findRepeats, changeStatus: changeStatus, filterSubs: filterSubs,
    hasPeople: hasPeople, ROLES: ROLES, roleLabel: roleLabel, roleDoes: roleDoes, GUARDED: GUARDED, VIEW_ACCESS: VIEW_ACCESS, canAccess: canAccess, hasRole: hasRole, rolesOf: rolesOf, joinRoles: joinRoles, canChangeStatus: canChangeStatus, ROLE_TABLE: ROLE_TABLE, USER_STATUSES: USER_STATUSES, findUser: findUser, roleOf: roleOf, inviteUser: inviteUser, changeRole: changeRole, removeUser: removeUser, updateUser: updateUser, restoreUser: restoreUser, signIn: signIn,
    WORDS_PER_PAGE: WORDS_PER_PAGE, quarterUp: quarterUp, estimatePages: estimatePages, statusCounts: statusCounts, issueSummary: issueSummary,
    daysBetween: daysBetween, deadlineRisk: deadlineRisk, contributorActivity: contributorActivity,
    validIsoDate: validIsoDate, validateIssue: validateIssue, validateCategory: validateCategory, validateMember: validateMember, CHECKS: CHECKS,
    clientView: clientView, canAnswerClient: canAnswerClient, CLIENT_ANSWERS: CLIENT_ANSWERS, setClientAnswer: setClientAnswer, clearClientAnswer: clearClientAnswer, heldByEditor: heldByEditor, effStatus: effStatus, sendBackToApprover: sendBackToApprover, clientProgress: clientProgress, makeReference: makeReference, safeCell: safeCell, safeFolderName: safeFolderName
  };
});
