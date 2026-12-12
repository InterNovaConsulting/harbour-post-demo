# The Harbour Post: story submission portal with live checks

**Demo build with made-up data.** The Harbour Post is an invented monthly community newsletter. Every name, story and email here is invented (emails use example.com). Nothing is sent or saved by the demo page.

<table><tr><td bgcolor="#111D36"><img src="assets/internova-logo.png" alt="InterNova" height="56"></td></tr></table>

*Connecting what is. Creating what's next.* Built by InterNova. (The InterNova logo is one file, `assets/internova-logo.png`. It is made for dark navy backgrounds only, so it always sits on navy.)

## Process map (one page)

On a real job this map is agreed with the client in writing before anything is built. Here it is for The Harbour Post.

**WHO**

| Role | What they do |
|---|---|
| Contributor (sender) | Sends a story and photos. No login. |
| Editorial team | Reads submissions, fixes problems, sets New or In review, files stories under a section and planned space. |
| Editor-in-chief (decision maker) | Signs off. Only this role, and Admin, can set Selected or Not this issue. |
| Client team | Reads the Client view: Selected stories only, no contact details. Approves each story, or asks for a change with a short note. Only this role can answer. |
| Admin (back office) | Sets up issues (deadline, page count), categories, team members and roles, and the data checks. |

**DATA IN**

- Stories and photos arrive through the Send a story form. Nothing is sent until every check passes.
- Checks that run: required fields, story length, file type and size, blur, caption, photo credit, names, photo consent, names re-read. Possible repeats are found after sending.
- The sender fixes problems on the form, each with a plain "Fix:" line. The editorial team handles repeats and flags. The editor-in-chief signs off.

**WORK (one issue cycle)**

1. Admin sets up the issue: name, deadline, pages.
2. Call for stories. Contributors send in.
3. Checks run on each submission. It arrives as New.
4. Editorial team reviews (In review), files under a section, sets planned space, resolves repeats and consent gaps.
5. Editor-in-chief selects stories until the pages are filled. The rest are Not this issue.
6. Client team reads the Selected stories and approves each one, or asks for a change with a note. They can change their answer.
7. Editorial team sees the client's answer in the story row and detail. Changes are made and the story is answered again.
8. When every story is approved, copy goes to layout. The issue is published.

**INFORMATION OUT**

| Report | Who uses it | Decision it supports |
|---|---|---|
| Free space (selected stories against pages) | Editor-in-chief | Which stories to choose next, and whether to ask for more |
| Story progress (with client answers) | Editorial team | Where to spend review time, and which stories wait for the client |
| Deadline risk: Will we meet the deadline? (At risk, Watch, On track) | Editor-in-chief, Admin | Whether to chase contributors or move the deadline |
| Missing consent | Editorial team | Which photos must not be printed yet |
| Top writers | Editor-in-chief | Who to thank, and who to invite again |

**CONTROL**

- Roles decide which pages each person sees and which statuses they can set.
- Audit trail: every status, issue, section, space and client answer change is logged with who and when.
- Backups: in the Google version, the tracker Sheet keeps version history and the photo folder sits in Drive. The demo itself keeps nothing.

## What it does

Pages follow the roles in the map. Top navigation shows only what the signed-in role may open.

1. **Send a story** (contributor). Name, email, title, story and photos. Each photo needs a caption, a photo credit, the names of the people in it, and consent when people are shown.
2. **Editorial team.** Opens with a "What needs you" box. Status tabs, one quiet line per story with one flag (Consent, Photo or Repeat). Open a story to read it, set issue, section and planned space, and change status (Editorial team can set New or In review only).
3. **Client view.** Selected stories only, with byline, photo credit and no contact details. Each story has Approve and Ask for a change (a note is required). An answer shows as Approved or Change asked with the date, and can be changed. The top box shows progress, such as "1 of 2 stories approved. 1 waiting." Admin and Editor-in-chief see a preview with the buttons off. Open `docs/index.html#client` to start signed in as the client, Jonas Pike.
4. **Reports.** Free space, Story progress, Deadline risk, Missing consent, Top writers. Each opens with a plain-words box and the decision it supports.
5. **Admin.** Issues and deadlines, Story sections, People and access, and Photo and story checks (the checks list with the settings (off switch, blur strictness, smallest photo size)). Each form says what to fix.

Eight made-up stories, plus anything you send in the demo.

## Screenshots (in `screenshots/`)

Desktop and phone versions of each: `form-empty`, `form-errors`, `form-ready`, `thanks`, `team`, `client`, `reports-planning` (Free space), `client-approved` (after answers), `team-detail-*` (one per flag), `reports-deadline`, `reports-consent`, `admin-issues`, `admin-checks`.

## Photo files expected

Story photos are file slots in `assets/photos/` (the build copies `assets/` to `docs/assets/` so the page works on its own, for example on GitHub Pages), shown 6px rounded with object-fit cover. If a file is missing, a neutral Stardust block with a teal image icon shows instead. Add real photos with these exact names:

- `lifeboat-open-day-1.jpg` (crew with children at the lifeboat station)
- `lifeboat-open-day-2.jpg` (the cake stall)
- `lifeboat-open-day-raffle-1.jpg` (raffle draw)
- `mill-lane-crossing-1.jpg` (pupil switching on the crossing lights)
- `allotment-tea-1.jpg` (the long tea table)
- `allotment-tea-2.jpg` (the bean quiz)
- `boxing-day-dip-1.jpg` (swimmers on the beach)
- `harbour-wall-1.jpg` (fenced section near the fish stalls)
- `harbour-wall-update-1.jpg` (workers lifting the first stone)

## Try it

Open `docs/index.html` in any modern browser. No build step, no server. The small "Demo tools" link at the bottom right of the footer holds the three sample photos (sharp, blurred, tiny), "Sign in as" (switch role to see each role's pages), "Pretend today is" (moves the deadline maths) and "Reset data". You can also choose your own photo: it stays in your browser and is never uploaded. This is an InterNova demo build with invented data and no real client.

## The live checks

| Check | What the contributor sees |
|---|---|
| Photo size | Too small? "Fix: send the original photo... at least 800 by 600 pixels." |
| Blur | People see only "Sharp enough" or "Too blurry, please choose a clearer photo", never a number. Behind that, a sharpness score on a canvas (variance of a Laplacian, on a copy at most 512 pixels wide). Soft photos are blocked, unless the contributor ticks "This is meant to look this way". Then the team gets a flag. Strictness is Relaxed, Normal or Strict. |
| Missing caption, names, details | Each has its own message and a Fix line. On the form, each photo folds to one line ("OK" or "N things to fix"). The list of things to fix shows the first 3, with "Show all N". Story length is checked too. |
| File type | JPEG or PNG only. HEIC gets a clear message with the iPhone setting to change. The first bytes of the file are read too, so a renamed file is caught. |
| Names to re-read | Every typed name is listed. One-word names, odd capitals and numbers get a note. A tick box ("I have checked the spelling") is needed. |
| Double click | The button switches off at the first click, and each form carries a one-time token, so a second send is ignored. |
| Thank-you screen | Shows a reference number such as HP-202612-0009. |

The blur check is a good guide, not a judge. Fog, night shots and plain walls can look "soft" to it. That is why the contributor can confirm, and why the team gets a flag.

## How the client would use it (the Apps Script version in `src/`)

It runs in the client's own Google account. No new software and no new monthly cost: Apps Script, Drive and Sheets are already part of a Google account. Google's own usage limits apply (not checked here, see `docs/FACTS.md`).

- `Code.gs`: the web app (form page, team page, client page), saving each submission to its own Drive folder and one row in the tracker Sheet, status changes with a log, and the Settings tab reader.
- `Checks.gs` and `Checks.html`: the same check logic as the demo page (copied from `build/core.js`).
- `Form.html`, `Team.html`, `Client.html`: simple pages. The demo page is the polished design reference.
- `appsscript.json`: settings file.
- `sheet-*.csv`: the layout of the tracker Sheet with the made-up data: Submissions, Log and Settings tabs.

The demo has no Google sign-in; the "Act as team member" switch in Demo tools stands in for it. In the real build the team page opens only for emails on the Settings tab, and the client page shows only Selected stories.

## Hand-over guide

1. Make a new Apps Script project in the client's Google account. Add the `.gs` and `.html` files from `src/`, and the settings from `appsscript.json`.
2. Run `setup()` once. It makes the "Harbour Post tracker" Sheet and a "Harbour Post submissions" Drive folder.
3. Open the Settings tab. Put in the team and client email addresses. Change sizes and strictness if wanted.
4. Deploy twice as a web app: a form link (anyone can open) and a team and client link (Google account needed). Give the form link to contributors.
5. **Test the sign-in check with the real team accounts.** Google says the signed-in email can come back blank in some cases. If so, the page stays closed. It never opens by mistake. Fix by checking account and deployment settings.
6. Day to day: open the team link, read stories, change status. Each change is logged with the person's email. To pause submissions, set `submissionsOpen` to FALSE.
7. Each story has a folder in Drive with its photos, and a row in the Sheet with a link to it.

## What it costs

Nothing new if all stays in Google. The demo page has no running costs. It loads two fonts from Google Fonts, and falls back to system fonts without them.

## How it was tested

- `node tests/core.test.js`: 53 checks of the shared logic. Sizes, blur scores on generated pixel arrays (sharp, flat, smooth, blurred), required fields, file types (including HEIC hidden behind a .jpg name), repeat detection, status changes, filters, client view, reference numbers.
- `node tests/appsscript.mock.test.js`: 17 checks of `Code.gs` against mock Sheets, Drive, Lock and Session. It covers saving, the double send, refusing bad input, closed form, formula text being made safe, and team and client access.
- `python3 tests/browser_check.py`: clicks through the demo page in Chromium: every check, blur confirm, double click, thank-you, dashboard, filters, change log, client view, off switch, phone width, and a console error check.
- `npm test` runs the two Node tests. No packages are needed.
- The Apps Script files were tested with mocks only, never in a real Google account.

## What could go wrong and how it is handled

- **A contributor uses an iPhone HEIC photo.** Clear message and the setting to change.
- **A file is renamed to .jpg.** The first bytes are read, so it is caught.
- **Soft photo that is meant to be soft.** The contributor confirms it, and the team sees a flag.
- **Typos in names.** The re-read list and tick box.
- **Double click or a slow connection.** One-time token, so no double entries.
- **Someone types a spreadsheet formula into a field.** A leading `=`, `+`, `-` or `@` is made safe before it reaches the Sheet.
- **Two people submit at once.** A script lock makes them wait their turn.
- **The same story sent twice.** The "possible repeat" marker. The team decides.
- **A stranger opens the team link.** Refused, also when the email is blank.
- **Photos too big to send.** The real form sends a copy no wider than 2400 pixels. Upload size limits were not verified: test with large photos at hand-over.
- **Blur is checked in the browser, so a skilled person could skip it.** The server re-checks sizes, text and file details, but cannot re-judge sharpness. The team still sees every photo.
- **Settings tab typos.** Bad values fall back to safe defaults.

## Terms used

I checked every label for invented wording. Nothing was renamed. This is the plain editorial usage the page relies on:

| Word on screen | Meaning | Source |
|---|---|---|
| Story, contributor, submission | A piece sent in by a reader or member | Everyday newsroom and newsletter usage. Not checked against a published list. |
| Caption | Short text describing a photo | Standard publishing term |
| Names of the people in the photo | Who is pictured | Plain description of a caption's identification line |
| Byline | The name shown as the author | Standard publishing term |
| Photo credit | Who took the photo | Standard publishing term |
| Consent | The people shown agree to publication | Standard term. What the law needs varies by country, so the client checks it. |
| Deadline | The date an issue closes for stories | Standard publishing term |
| Copy | The text of a story | Standard publishing term |
| Editor-in-chief | The person who signs off | Standard newsroom role |
| Issue | One edition of the newsletter | Standard publishing term |
| Reference number | Number quoted when writing to the team | Plain term |
| Status: New, In review, Selected, Not this issue | The four stages the client's team asked for | The client's own workflow words, not an official list. Journals use Received, Under review, Accepted and Declined. If the client prefers those, change the `STATUSES` list in `build/core.js` and rebuild. |
| Possible repeat, Photo flag | Warnings for the team | Plain English, not an industry term |

I could not find an official standard list for newsletter submission statuses, so the status words stay as the client's own and are marked as such here.

## Not done or not verified

- The Apps Script version covers submitting, checks, status changes, the client approval step and access by email (the Settings tab lists who counts as the client). Issue setup, categories, member management and the Reports pages are shown in the demo page only and are not yet in `src/`.
- The standard terms above come from everyday publishing usage. I did not find one official published list to cite.
- Not tested in a live Google account.
- Browser blur scoring uses the real photo, but thresholds (25, 60, 120) were set on the test photos only. Try some real photos and adjust.
- Demo data resets when the page is reloaded.
