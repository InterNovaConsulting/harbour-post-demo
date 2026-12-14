# The Harbour Post: story submission portal with live checks

**Demo build with made-up data.** The Harbour Post is an invented monthly community newsletter. Every name, story and email here is invented (emails use example.com). Nothing is sent or saved by the demo page.

<table><tr><td bgcolor="#111D36"><img src="assets/internova-logo.png" alt="InterNova" height="56"></td></tr></table>

*Connecting what is. Creating what's next.* Built by InterNova. (The InterNova logo is one file, `assets/internova-logo.png`. It is made for dark navy backgrounds only, so it always sits on navy.)

## Process map (one page)

On a real job this map is agreed with the client in writing before anything is built. Here it is for The Harbour Post. Read it first. The screens follow it.

**WHO (roles, what each sees and does, how they sign in)**

**Each role opens only its own pages. A person can hold more than one role and then gets the combined access.** The sample person Noor Haddad is Admin plus Editor, so she sees Editorial team, Reports, Admin and Users and access. In Users and access each person's roles are checkboxes. The last Admin and the last Client team user cannot lose that role, and nobody can untick every role. The Send a story page stays open to people who are not signed in.

| Role | Sees | Does | Signs in |
|---|---|---|---|
| Contributor (sender) | Send a story. If signed in: My stories (their own stories only) | Sends a story and photos. Edits and resends a story the editor sent back. Withdraws a story before it is accepted. | Optional. Visitors send without signing in. Signing in (demo role Contributor, sample writer Aoife Bell) adds My stories. |
| Editor | Stories (Inbox and Declined), Newsletters (one entry per newsletter) and Reports. No Send a story tab: editors cannot submit stories. | Reads the Inbox. Accepts a story for an issue, asks the writer for changes, or declines. Sets the category, pages and order of each issue. Previews the newsletter, sends the issue for approval, marks it published. | Google sign-in |
| Client team | Newsletter to approve and Published | Approves each story, or asks for a change. Approves the whole issue, or asks for a change. Only this role can answer. | Google sign-in |
| Admin | Maintain users, and Admin (Maintain newsletters, Maintain categories, Maintain checks). Nothing else. | Sets up issues (story deadline, client approval date, publish date, pages), categories, the checks and users. | Google sign-in |

**THE ISSUE (one per month)**

Each issue has a story deadline, a client approval date, a publish date and a page budget. Seeded: December 2026 (published, in the archive), January 2027 (the current issue: deadline 18 Dec 2026, approval due 22 Dec, publish 2 Jan 2027, 6 pages) and February 2027 (next: deadline 15 Jan 2027).

| Issue state | What it means | Who acts next | Buttons | Where it goes |
|---|---|---|---|---|
| Planned | Set up, not collecting yet. Stories can already be accepted for it. | Editor | Accept for [issue] | Open |
| Taking stories (Ready to send once nothing is left to settle) | The current issue. Editors accept, order and plan stories. | Editor | Preview the newsletter, Send issue for approval | With the client |
| With the client | Sent for approval. Locked. | Client team | Approve issue (only once every story is approved), Ask for a change | Approved and locked, or back to Open with the client's note |
| Approved and locked | The client approved. Nothing can be added, moved or changed. | Editor | Mark as published | Published |
| Published | In the archive with its publish date. Locked. | Nobody | none | stays |

**THE STORY (life cycle)**

| Status | What it means | Who acts next | Buttons | Where it goes |
|---|---|---|---|---|
| New | Arrived through the form. In the Inbox, in no issue. | Editor | Open it (this marks it as being reviewed), Accept for [issue], Ask the writer for changes, Decline | Being reviewed, Accepted, Changes asked or Declined |
| Being reviewed (stored as In review) | An editor opened it. It shows their name and the time, and other editors see that. It stays so if they close it without deciding, until someone decides or another editor opens it and the name updates. Still in the Inbox. | Editor | Accept for [issue], Ask the writer for changes, Decline | Accepted, Changes asked or Declined |
| Changes asked | The editor asked for changes (a note is required), or took an accepted story out of its issue to ask for them. The writer edits and sends again, on the private link or from My stories. | Writer | Send my changes, Withdraw my story | Back to New in the Inbox, or Withdrawn |
| Accepted: January 2027 | In that issue. Shown with the issue name, never just "Accepted". | Editor, then client team | Move to another issue (Story details). Order: drag on the board. Client: Approve, Ask for a change | Stays in its issue. Moving it clears the client's answer on the story. |
| Declined | Not used. A reason is required and the writer is told. | Editor, if they change their mind | Reopen this story | Declined tab. Reopening puts it back in the Inbox as New. |
| Withdrawn | The writer took the story back before it was accepted. | Nobody | none | Shown to the editor under "Withdrawn by the writer" in the Declined tab. |

Decisions are made with named buttons. A note is required wherever someone else must act (Ask the writer for changes, Decline, the client's Ask for a change). There is no bare status dropdown.

**DATA IN**

- Stories and photos arrive through the Send a story form. Nothing is sent until every check passes.
- Checks that run: required fields, story length, file type and size, blur, caption, photo credit, who is in each photo (required: "No people in this photo" or "Everyone in it has agreed to be in the newsletter", with names when there are people), names re-read. Possible repeats are found after sending.
- The sender fixes problems on the form, each with a plain "Fix:" line. Photo problems are stopped here, so the Inbox shows no photo flags. The only flag the editor sees is Possible repeat.

**WORK (one issue cycle)**

1. Admin sets up the issue: story deadline, client approval date, publish date, pages.
2. Contributors send in. Each story arrives as New in the Inbox.
3. The editor reads it and decides: Accept for an issue (the picker shows that issue's deadline and free pages), Ask the writer for changes, or Decline.
4. The editor sets each accepted story's category, pages and order. Stories sit in category order on the Issues tab. "Preview the newsletter" shows the issue as readers will see it.
5. "Send issue for approval". It is blocked only while an accepted story has no category. The page lists each blocker with a link to the story. Once sent, the issue locks and the client sees the whole issue preview.
6. The client approves each story or asks for a change, then chooses Approve issue or Ask for a change (a note is required). Approve issue stays disabled, with the reason (for example "2 stories still need your answer"), until every story is approved and none has a change asked. A change returns the issue to Open with the note. An approval locks it.
7. The editor chooses "Mark as published". A confirm step shows the date, which starts as the demo's today and can be edited. A future date asks "This date is in the future. Publish anyway?" first. Once published, the issue offers "Download as PDF" (the browser's print of the preview) and "Copy as HTML for the email tool". It joins the archive. The client view moves on to the next issue and keeps a "Published issues" list, so January stays openable.

**INFORMATION OUT**

| Report | Who uses it | What it helps with |
|---|---|---|
| Free space (accepted stories against the issue's pages, per issue) | Editor | Which stories to accept next, and whether to ask for more |
| Story progress (with client answers) | Editor | Where to spend review time, and which stories wait for the client |
| Deadline risk (one plain sentence: On track, pages still need stories, or At risk, with the sum shown) | Editor | Whether to chase contributors or move the deadline |
| Top writers | Editor | Who to thank, and who to invite again |

The end product, the newsletter issue, lives inside the system: it has its own preview, a review and approval step by the client, a lock, and an archive.

**CONTROL**

- Roles decide which pages each person sees. Opening any other page by URL or hash shows "You don't have access to this. Ask your admin." with a link back.
- Audit trail: every decision, move, category, page, issue send, issue answer and publish is logged with who and when (the History log on each story, and the Log tab).
- Locks: a sent, approved or published issue cannot take a story in, give one up, or be re-ordered.
- Backups: in the Google version, the tracker Sheet keeps version history and the photo folder sits in Drive. The demo itself keeps nothing.

## What it does

Pages follow the roles in the map. Top navigation shows only what the signed-in role may open.

0. **How a story can leave or return.** An accepted story in an open issue has "Take it out of this issue" (Ask the writer for changes, or Send back to the Inbox, each with a required reason). A declined story has Reopen. The writer can withdraw until acceptance. When an issue is published, the next planned issue starts taking stories by itself, and a planned issue can also be sent, so nothing blocks closing an issue.
1. **Send a story** (everyone). Name, email, title, story and photos. Each photo needs a caption, a photo credit, the names of the people in it, and consent when people are shown. Live checks with plain Fix lines.
2. **Stories** (Editor). Two tabs: **Inbox (n)** (New and Being reviewed, plus stories waiting for the writer) and **Declined** (including withdrawn). "What needs you" lists only real actions, each linking to the right place, such as "1 new story to read" or "January 2027 newsletter: 1.5 pages still need stories". **Newsletters** is its own area with one entry per newsletter (Dec 2026, Jan 2027, Feb 2027): summary, stories, order and approval. The user-visible word is always "newsletter"; code names such as `issue` stay inside the files.
3. **Newsletter to approve** (Client team). The issue's state, the whole-issue preview, per-story Approve or Ask for a change, and Approve issue or Ask for a change for the issue as a whole.
4. **Reports** (Editor). Free space, Story progress, Deadline risk, Top writers, each for the chosen issue. Each opens with a plain-words box that states the facts.
5. **Admin.** Newsletters (with the add-an-issue form), Maintain categories, and Photo and story checks.
6. **Users and access** (Admin). Users with role, status and last active. Invite (checked), change role, remove (with a confirmation; removed users are blocked), and a table of what each role can see and do.
7. **The writer's private page** (opened from "Open the writer's page" on a Changes asked story in the demo). Shows the editor's note, lets the writer change the title and text, and sends the story back to the Inbox.

Fourteen made-up stories (including two in the published December issue), plus anything you send in the demo.

## Sign-in in a real build

- **Staff (Editor, Admin) and the client team:** Google sign-in. The web app runs as the owner and reads the signed-in email. The Users tab decides the role on every call. A blank, unknown or removed email gets nothing.
- **Contributors:** signing in is optional (it only adds My stories: In progress and Finished, newest first, one collapsed row each with title, date and one status pill). Visitors send without signing in. The form is open to anyone and protected by its checks (required fields, size, type, double-send token, server re-check).
- **A writer asked for changes:** a private link that carries the story's own token. It only works while the story is "Changes asked". It never shows anyone else's story.
- **In this demo:** a sign-in screen marked "Demo sign-in, no password" lets you pick a role (Admin, Editor, Client team, Admin + Editor). The sample person's name shows in the header after sign-in, for example "Signed in as Maren Holt, Editor". "Switch role" is in the header. Nothing is real.
- **Server side:** `Code.gs` checks the role on every call and never trusts the page. Staff calls (decide, set category and pages, order, send issue, publish, list) need Editor. Roles are stored as text such as "Admin, Editor" and the access is the combined access. Answering a story or the issue needs Client team only. User management needs Admin. The test file covers each of these.

## Screenshots (in `screenshots/`)

Desktop and phone versions of each. Every shot is taken from a fresh reset, with Demo tools closed and no focus or hover.

- Form: `form-empty`, `form-errors`, `form-ready`, `thanks`, `story-sent` (the "Story sent" confirmation with Send another story and View my stories side by side), and for a signed-in contributor `my-stories`, `my-stories-open`, `writer-edit`.
- Exits: `declined-reopen`, `issue-take-out`.
- Writing checks and copy edit: `form-writing-checks`, `form-style-hints-fixed`, `edit-text`, `edit-text-style-hints`, `edit-show-changes`, `edit-locked`.
- Stories: `stories-tiles-filters` (the What needs you tiles and the always-visible filter row), `stories-filter-active` (Clear shown), `open-story`, `client-tiles`.
- Process: `inbox`, `inbox-detail-repeat`, `repeat-detail`, `not-a-repeat`, `inbox-detail-review`, `story-decision`, `story-decision-error` (note required), `accept-for-issue` (issue picker with deadline and free pages), `changes-asked`, `declined`, `newsletter-board`, `newsletter-board-detail`, `newsletter-preview`, `issue-sent`, `issue-send-blocked`, `publish-confirm`, `issue-published`, `published-archive`, `issue-locked`, `writer-page`.
- Client: `client`, `client-issue-approval`, `client-issue-change-error`, `client-issue-approved`, `client-published-list`, `client-approved`, `client-ask`, `client-preview` (admin preview), `team-client-answer`.
- Reports and admin: `reports-planning`, `reports-deadline`, `admin-newsletters`, `admin-newsletters-edit`, `admin-newsletters-add`, `admin-categories`, `admin-categories-edit`, `admin-checks`.
- Ordering: `newsletter-board`, `newsletter-board-menu`, `newsletter-board-dragging`, `newsletter-board-moved`, `newsletter-board-locked`.
- Access: `signin`, `users`, `users-edit`, `users-invite-errors`, `users-invited-remove`, `no-access`, and `nav-contributor`, `nav-editor`, `nav-client`, `nav-admin`, `nav-admin-editor`, `no-access-admin-client`.

## Photo files expected

Story photos are file slots in `assets/photos/` (the build copies `assets/` to `docs/assets/` so the page works on its own, for example on GitHub Pages), shown 6px rounded with object-fit cover. If a file is missing, a neutral Stardust block with a teal image icon shows instead. Add real photos with these exact names:

- `lifeboat-open-day-1.jpg` (crew with children at the lifeboat station)
- `lifeboat-open-day-2.jpg` (the cake stall)
- `lifeboat-open-day-raffle-1.jpg` (raffle draw)
- `mill-lane-crossing-1.jpg` (pupil switching on the crossing lights)
- `allotment-tea-1.jpg` (the long tea table)
- `allotment-tea-2.jpg` (the bean quiz)
- `boxing-day-dip-1.jpg` (swimmers on the beach)
- `harbour-wall-1.jpg` (fenced stretch near the fish stalls)
- `harbour-wall-update-1.jpg` (workers lifting the first stone)

## Try it

Open `docs/index.html` in any modern browser. No build step, no server. The small "Demo tools" link at the bottom right of the footer holds the three sample photos (sharp, blurred, tiny), "Pretend today is" (moves the deadline maths) and "Reset data". To see each role, use "Staff sign in" in the header. You can also choose your own photo: it stays in your browser and is never uploaded. This is an InterNova demo build with invented data and no real client.

## The live checks

| Check | What the contributor sees |
|---|---|
| Photo size | Too small? "Fix: send the original photo... at least 800 by 600 pixels." |
| Blur | People see only "Sharp enough" or "Too blurry, please choose a clearer photo", never a number. Behind that, a sharpness score on a canvas (variance of a Laplacian, on a copy at most 512 pixels wide). Soft photos are blocked, unless the contributor ticks "This is meant to look this way". Then the team gets a flag. Strictness is Relaxed, Normal or Strict. |
| Missing caption, names, details | Each has its own message and a Fix line. On the form, each photo folds to one line ("OK" or "N things to fix"). The list of things to fix shows the first 3, with "Show all N". Story length is checked too. |
| File type | JPEG or PNG only. HEIC gets a clear message with the iPhone setting to change. The first bytes of the file are read too, so a renamed file is caught. |
| Names to re-read | Every typed name is listed. One-word names, odd capitals and numbers get a note. A tick box ("I have checked the spelling") is needed. |
| Double click | The button switches off at the first click, and each form carries a one-time token, so a second send is ignored. |
| Confirmation | Only "Story sent" shows, with the reference number and the next actions side by side: Send another story, and View my stories if signed in. The form stays hidden until they choose. |

A blurry photo is always refused at entry, with a message under the photo. Fog, night shots and plain walls can look soft to the check, so the contributor should choose another photo; there is no override.

## How the client would use it (the Apps Script version in `src/`)

It runs in the client's own Google account. No new software and no new monthly cost: Apps Script, Drive and Sheets are already part of a Google account. Google's own usage limits apply (not checked here, see `docs/FACTS.md`).

- `Code.gs`: the web app (form page, team page, client page), saving each submission to its own Drive folder and one row in the tracker Sheet, the decisions (review, accept for an issue, ask for changes, decline, move), category, pages and order, sending an issue for approval, the client's answers, publishing, the writer's private resend, Users and access, and every role check. The Log tab keeps the History log.
- `Checks.gs` and `Checks.html`: the same check logic as the demo page (copied from `build/core.js`).
- `Form.html`, `Team.html`, `Client.html`: simple pages. The demo page is the polished design reference.
- `appsscript.json`: settings file.
- `sheet-*.csv`: the layout of the tracker Sheet with the made-up data: Submissions (with IssueId, Category, Pages, StoryOrder, DecisionNote), Issues, Log and Settings tabs. The Users tab is made by `setup()`.

The demo has no Google sign-in; the demo sign-in screen stands in for it. In the real build the pages open only for emails on the Users tab with the right role, and the client page shows only the accepted stories of one issue, with no contact details.

## Hand-over guide

1. Make a new Apps Script project in the client's Google account. Add the `.gs` and `.html` files from `src/`, and the settings from `appsscript.json`.
2. Run `setup()` once. It makes the "Harbour Post tracker" Sheet and a "Harbour Post submissions" Drive folder.
3. Open the Users tab. Replace the first row with the admin's own name and Google email. Then sign in as the admin and use Users and access to invite the editors and the client team. Change sizes, strictness and the category list on the Settings tab if wanted.
4. Deploy twice as a web app: a form link (anyone can open) and a team and client link (Google account needed). Give the form link to contributors.
5. **Test the sign-in check with the real team accounts.** Google says the signed-in email can come back blank in some cases. If so, the page stays closed. It never opens by mistake. Fix by checking account and deployment settings.
6. Day to day: open the team link, read the Inbox and decide. Each decision is logged with the person's email. To pause submissions, set `submissionsOpen` to FALSE.
7. Each story has a folder in Drive with its photos, and a row in the Sheet with a link to it.

## What it costs

Nothing new if all stays in Google. The demo page has no running costs. It loads two fonts from Google Fonts, and falls back to system fonts without them.

## How it was tested

- `node tests/core.test.js`: 163 checks of the shared logic (now including exits, withdraw, reopen, My stories grouping, and a test that every weekday in the seed stories matches its date). Sizes, blur, required fields, file types, repeats, filters, roles by view, users (sign-in, invite, role change, remove, last admin), the story life cycle (review, accept, ask for changes, resend, decline, move between issues), issue ordering, issue send, approval and lock, publish, the issue summary line and the deadline maths. It also covers the people-in-photo rule, repeats clearing, and Not a repeat. It also covers the length limits, the title limit and hint, the name-spelling hint, word diffs and copy editing.
- `node tests/appsscript.mock.test.js`: 32 checks of `Code.gs` against mock Sheets, Drive, Lock and Session. Saving, the double send, refusing bad input, formula safety, every role on every call (editor, client team, admin, removed, unknown and blank emails), decisions and moves, the writer's private link, sending, approving, locking and publishing an issue, and role changes taking effect at once. It includes editStory: editors only, the original kept, every edit logged, locked once sent to the client.
- `python3 tests/browser_check.py`: clicks through the demo in Chromium at 1280 and 390: every form check, the Inbox decisions with required notes, the writer's resend, accept, move and order, the newsletter preview, sending an issue, the client's story and issue answers, the lock, publishing, the archive, sign-in and each role's navigation, blocked pages by URL, the spacing standard (32/24 between blocks, 12 under headings, 8 label to field, 16 field to field), same-size fields, KPI numbers (Open Sans 700, 32px, lining tabular, navy) and a scan that no figure on any screen is set in Cormorant.
- `python3 tests/fixes_check.py`: one Problem prefix on every error, the over-space save message, Take back from client (reason needed, logged with who and when, locks lifted), the published date label, the stage pill agreeing with the risk sentence, and inviting with several roles.
- `python3 tests/drag_check.py`: ordering on the issue board. Mouse drag within and across categories, the drop line, the saved message ("Moved 'Title' to 2nd in Events."), the grip menu (Move up, Move down, Move to category, only what applies), arrow keys, the locked state once the issue is with the client, and a finger drag at 390 wide using touch events.
- `python3 tests/qa_check.py`: a fresh form shows no hidden panel or empty error box, no heading mixes fonts, spacing measured with getBoundingClientRect (12px under headings, 24px card to card), emails never break, the Admin issue form and its Problem and Fix messages, the last Client team user cannot be removed or demoted, blocked send lists its stories, phone rows keep the title to two lines with the meta on its own line, and the odd last nav item spans both columns.
- `python3 tests/overflow_check.py`: opens every tab, every story detail (with the changes and decline forms open), every issue board and preview, and the client states at 1280, 1024 and 390, and fails if any text is wider than its box or sticks out of its card.
- `python3 tests/month_check.py`: the whole month as each role at 1280 with a mouse and at 390 with touch. Send, withdraw, edit and resend, accept, decline and reopen, take a story out of the issue, send to the client, client asks for a change, take back, resend, approve, publish, next issue opens, the writer sees Published. Also checks side-by-side next actions, Open Sans 700 on titles, UK dates and access by role. `--shots DIR` keeps screenshots.
- `python3 tests/repeat_check.py`: the repeat flag names the other story with its status and a link, clears on both when either is declined, and Not a repeat (with a note) clears both. No photo flags exist in the Inbox.
- `python3 tests/design_check.py`: at 1280 and 390 touch: the filter row (always visible, Clear only when active, stacks on a phone, Showing line kept), the four What needs you tiles (target view and filter, counts equal the list, gold border and warning icon, quiet zero tile, 2 by 2 on a phone, keyboard focus, client tiles), the open-story layout (one meta line, one pill, tools row with labels and 44px targets, Changes and Original toggles, the toast, History log collapsed), the Admin pattern (list first, add form closed, one row open at a time, locked rows, table headings, Maintain tab names equal the page heading), the capitalisation and punctuation hints and Fix these for me on the form and in Edit text, and a scan of every view for every role that fails if the old term for categories shows in visible text, a title, a label or a placeholder.
- `python3 tests/writing_check.py`: spell check attributes, the live word and title counts, the limits as an admin setting, the all-caps and "!!" hint, the caption name-spelling hint, and the editor copy edit (Edit text, Save changes confirmation, Changes, View the original, the writer and client seeing the edit, the lock with the client and the unlock after Take back from client). Run at 1280 and at 390 with touch.
- `python3 tests/screenshots.py` retakes every screenshot from a fresh reset.
- `npm test` runs the two Node tests. No packages are needed.
- The Apps Script files were tested with mocks only, never in a real Google account.

## Type, spacing and numbers

Pages are shown with no trailing zeros everywhere (6, 4.5, 1.25). Any heading that holds a figure is set in Open Sans 700, so a heading never mixes fonts. Story titles in every list and card are always Open Sans 700. Dates read "19 Dec 2026" and the demo's date box takes dd/mm/yyyy (the browser's own date picker cannot be made to start weeks on Monday, so it is not used). The sample seed dates match the weekdays written in the stories.

The page uses the shared type and spacing tokens from InterNova's standard exactly: 34px page title, 24px heading, 19px card title, 16px body and labels, 15px hints, nothing under 14px; spacing from the 4/8/12/16/24/32/48 scale, with gap on flex columns rather than stacked margins. Cormorant Garamond is only for words in headings. Every figure (KPI numbers, pages, days, dates, references, and numbers inside headings such as "January 2027") is Open Sans with lining tabular figures. KPI numbers are Open Sans 700 at 32px in navy.

## What could go wrong and how it is handled

- **A contributor uses an iPhone HEIC photo.** Clear message and the setting to change.
- **A file is renamed to .jpg.** The first bytes are read, so it is caught.
- **Soft or too-small photo.** It cannot be sent. The message under the photo says what is wrong and how to fix it. Nothing is left for the editor to check.
- **Typos in names.** The re-read list and tick box.
- **Double click or a slow connection.** One-time token, so no double entries.
- **Someone types a spreadsheet formula into a field.** A leading `=`, `+`, `-` or `@` is made safe before it reaches the Sheet.
- **Two people submit at once.** A script lock makes them wait their turn.
- **The same story sent twice.** The "possible repeat" marker. The team decides.
- **A stranger opens the team link.** Refused, also when the email is blank. A removed user is refused too.
- **Someone tries to change an issue after it has gone to the client.** It is locked. Accepting, moving, ordering and editing space are all refused until the client answers.
- **The client asks for a change to the whole issue.** It returns to Open with their note shown to the editor, who sends it again.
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
| Editor | The person who accepts or declines stories | Standard newsroom role |
| Issue | One edition of the newsletter | Standard publishing term |
| Inbox | Where new stories wait for a decision | Everyday word for a list of incoming items |
| Reference number | Number quoted when writing to the team | Plain term |
| Status: New, In review, Changes asked, Accepted, Declined | The five stages a story can have | Journals use Received, Under review, Revision requested, Accepted and Declined. These are the same steps in plainer words. Accepted always shows the issue ("Accepted: January 2027"). |
| Issue stages: Planned, Taking stories, Ready to send, With the client, Approved, Published | The stages of an issue | Plain words for draft, in production, proof sent, signed off and published. No official list was found. |
| Possible repeat | The only warning left for the team: it needs a person to compare two stories | Plain English, not an industry term |

I could not find an official standard list for newsletter submission statuses, so the status words stay as the client's own and are marked as such here.

## Not done or not verified

- In the Apps Script version the order is still set with Move up and Move down. Drag and drop and the Story details form are in the demo page only. The shared `placeStory` function is ready for a server call. The Apps Script version covers submitting, the checks, decisions, issues, order, approval, lock, publish, the writer's private link, access by role and Users and access. The Reports pages, the Admin screens for issues and categories, and the newsletter preview are in the demo page only. `Team.html` and `Client.html` in `src/` are plain working pages, not the polished design.
- The writer's private link is a demo screen here. In the real build it would be emailed to the writer. Sending email was not built.
- The standard terms above come from everyday publishing usage. I did not find one official published list to cite.
- Not tested in a live Google account.
- Browser blur scoring uses the real photo, but thresholds (25, 60, 120) were set on the test photos only. Try some real photos and adjust.
- Demo data resets when the page is reloaded.


## Flags: what is stopped at entry and what remains

A flag says what is wrong, and the open story shows the detail and the fix.

- Stopped at entry (the writer cannot send): no answer to who is in a photo, people with no names, a photo too small to print, a blurry photo, a missing caption or credit. The seed has consent recorded on every photo. The server (`core.js`, `Code.gs`) refuses the same things.
- Remains: **Possible repeat**, because only the editor can see another writer's story. It names the other story, gives its status and a link, and offers Decline as a repeat or Not a repeat (optional note). It clears on both stories when either is declined or withdrawn, or when marked Not a repeat.
- Not a flag: "No category chosen" blocks Send newsletter for approval and links to the story.


## Writing checks and copy editing

**On the Send a story form (free, in the browser):**
- Title, story text and captions use UK English spell check (`lang="en-GB"`, `spellcheck="true"`).
- A live word count sits under the story text, for example "126 words (40 to 600)". The limits are the admin settings "Shortest story" and "Longest story" (Admin, Checks), defaulting to 40 and 600. Outside them is an error on Send, in the browser and on the server.
- The title is limited to 80 characters, with a live count. An ALL CAPS title, or one with "!!" or more, gets a gentle hint, never an error.
- If a name in a caption is a close spelling of a name in the story, a hint under the caption says: Check the spelling: 'Hamesh' in the story, 'Hamish' here.

**Editors can copy-edit.** An open story in Stories or Newsletters has Edit text (editors only). It opens the title and text with the same spell check and counts, and one Save changes button that confirms, for example "Saved: story text edited by Maren Holt, 14 Dec 2026".
- The writer's original is always kept (the first original is never overwritten). The story shows "Edited by the editor", Changes (removed words struck through, added words highlighted) and View the original.
- The writer sees the edited version and Changes in My stories. The client sees and approves the edited version, marked "Edited by the editor".
- Editing is allowed until the newsletter goes to the client. After that it is locked, and the message points to Take back from client. A declined or withdrawn story cannot be edited.
- On the server, `editStory` in `Code.gs` refuses anyone who is not an editor and anything after the newsletter is sent, and logs each edit. The Submissions sheet has four new columns (OriginalTitle, OriginalStory, EditedBy, EditedOn).
- The Apps Script `Form.html` has the spell check attributes only. The live counts and hints are in the demo page.

## Capitalisation and punctuation hints

- Under the story text (and in Edit text) a hint box lists up to five things, then "and N more": a sentence starting with a small letter, a lone "i", a word in capitals, no space after a full stop, a space before a comma, double spaces, doubled punctuation, a repeated word, and a missing full stop at the end. Each hint quotes the words, for example "Sentence 3 starts with a small letter: 'the harbour...'". Hints never block Send and never change anything by themselves.
- "Fix these for me" fixes only the mechanical ones (spacing, doubled punctuation, a lone i, a repeated word) and says what it did, for example "Fixed 4 things: 2 double spaces, 1 space before a comma, 1 'i'". It never changes other capitals, so names and places are left alone.
- Decimals, times, web addresses, emails, acronyms, "Mr.", "e.g.", "St Ives", ellipses and dialogue are not flagged. The Admin setting "Words allowed in capitals" adds house words such as RNLI.
- The title is checked for sentence case ("The title is not in sentence case ... Try 'Boxing Day dip: Sign up now'"). Words capitalised in the middle of the story, acronyms, the allow list, months and days are kept.

## Admin, filters, tiles and the open story

- Admin tabs are Maintain newsletters, Maintain categories and Maintain checks; Users is its own page, Maintain users. The page heading always matches the tab name. "Category" is the only term used for what a story is filed under.
- Every Admin tab and Users show the list first, with the add button at the top right ("Add a newsletter", "Add a category", "Invite someone"). The add form is closed until pressed and has Add and Cancel. Edit opens a panel directly under its row, one at a time, with Save changes and Cancel. A locked row (published, approved or with the client) shows the reason and no Edit. The categories table has Category, Stories, Status (In use or Not used yet) and Actions. Maintain checks is a table of the checks and one compact card of settings with one Save.
- Stories has an always-visible filter row (Search, Status, Possible repeats, and Clear only when a filter is active) that stacks on a phone, with the "Showing N of M" line under it.
- What needs you is four equal tiles (New stories, Need a decision, Possible repeats, Pages to fill with the newsletter month beneath). Each is a whole button that opens the matching list or newsletter. A tile that needs attention has a gold border and a warning icon; a zero tile is white and still clickable. Less common actions stay as links under the tiles. The client page uses the same tiles (Waiting, Approved, Change asked).
- An open story shows a title with one status pill, one meta line (reference, category, sent date, writer, "Being reviewed by you"), the story text, a small row of icon buttons (Edit, and after an edit Changes and Original, with "Edited by Maren Holt, 12 Dec"), compact photos, one decision area with one primary button, and a collapsed "History log". "Saved" messages are a toast announced to screen readers that fades after about four seconds.
