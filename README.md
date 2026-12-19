# The Harbour Post: article portal

**Demo build with made-up data.** The Harbour Post is an invented monthly community newsletter. Every name, article and email is invented (emails use example.com). Nothing is sent or saved by the demo page.

<table><tr><td bgcolor="#111D36"><img src="assets/internova-logo.png" alt="InterNova" height="56"></td></tr></table>

*Connecting what is. Creating what's next.* The logo is one file, `assets/internova-logo.png`, made for dark navy backgrounds only, so it always sits on navy.

## What it does

People in the community send in articles with photos. Editors read them, accept the ones that fit and plan each monthly newsletter. An approver signs the newsletter off. Then the editor publishes it. The page checks every article at entry, so the editors only see articles that are complete.

## Try it

Open `docs/index.html` in any modern browser. There is no server. Choose **Sign in** to pick a role. The **Demo tools** link at the bottom right of the footer opens with today's date and holds **Pretend today is** (rebuilds the sample newsletters for that date, as `?today=2026-12-12` does), **Sample photos for the form** (sharp, blurred, tiny) and **Start again** (**Reset data**).

`npm run build` joins `build/template.html` and `build/core.js` into `docs/index.html`, `src/Checks.gs` and `src/Checks.html`. `npm test` runs the Node tests.

## Roles

Each role opens only its own pages. A person can hold more than one role and then gets the combined access: the sign-in page offers one card for every combination of roles that someone holds, so any mix set in Maintain users can sign in. The last Editor, the last Approver and the last Admin keep that role (its box is locked and an Info line says to make someone else one first) and cannot be removed.

| Role | Pages | What they do | Sign in |
|---|---|---|---|
| Contributor | Send an article, and My articles when signed in | Sends articles and follows them. | Optional |
| Editor | Articles (Inbox, Declined), Newsletters (Current, Upcoming, Past), Reports | Decides on articles and plans each newsletter. | Google sign-in |
| Approver | For approval | Approves each newsletter before it goes out. | Google sign-in |
| Admin | Admin (Maintain newsletters, Maintain categories, Maintain checks, Maintain users) | Sets up newsletters, checks and users. | Google sign-in |
| Editor and Approver | Editor and Approver pages together | Plans and approves each newsletter. | Google sign-in |
| Editor and Admin | Editor and Admin pages together | Sets up the system and plans each newsletter. | Google sign-in |
| Approver and Admin | Approver and Admin pages together | Sets up the system and approves each newsletter. | Google sign-in |
| Editor, Approver and Admin | All three sets of pages | Sets up the system, plans and approves each newsletter. | Google sign-in |

The sign-in cards and the header name roles in this order (Editor, Approver, Admin). Sample people: Aoife Bell (Contributor), Maren Holt (Editor), Jonas Pike (Approver), Ilse Verhoeven (Admin), Noor Haddad (Editor and Admin).

## The monthly process

1. **Send an article.** The contributor fills in About you, Your article and Photos, then chooses **Send my article**. Pressing Send with something missing shows one "Action needed" box at the top of the form, with a link to each field.
2. **Articles, Inbox.** Each article is New, then In review once an editor opens it. The editor chooses **Accept for January 2027** (with category, pages planned and newsletter), **Request changes** or **Decline**. Request changes and Decline need a reason.
3. **Changes requested.** The contributor sees a Check box on My articles and chooses **Send again**, which opens the Send again page, or **Withdraw article**. A withdrawn article has the same **Send again** button and page. Either way it returns to the Inbox as New.
4. **Newsletters, Current.** The editor puts accepted articles in order, checks the pages and chooses **Send for approval**. The Check line shows pages to fill and days left.
5. **For approval.** The approver answers each article with **Approve** or **Request changes**, then chooses **Approve newsletter** or **Request changes** for the whole newsletter. When it is sent back, the editor sees a Check box saying who asked and why. When the editor sends one article back to the approver, it returns to the approver as To approve with the editor's note, and the other approved articles stay approved. Sending the newsletter for approval again never resets approved articles.
6. **Set publish date, then Publish.** An approved newsletter shows "Check: Publish January 2027" on Current. Its button reads **Set publish date** while the publish date is in the future and **Publish** once it has come; both ask for the publish date. The panel keeps what was typed after an error. The panel starts with the planned publish date. An approved newsletter with a future publish date stays on Current as "Approved, publish 2 Jan 2027" with the Check until it is published; Upcoming holds only Planned newsletters. Publishing moves it to Past.
7. **Download PDF** prints the newsletter only. **Copy as HTML** copies it with full image addresses and shows "Copied." as a toast.

Article statuses: New, In review, Changes requested, Accepted, Declined, Withdrawn. The editor sees New, In review, Changes requested, Approver changes, Approver to check, Accepted, Waiting for approval, Approved, Published, Declined and Withdrawn. The contributor sees Received, In review, Changes requested, Accepted, Published, Declined and Withdrawn. The approver sees To approve, Approver changes and Approved. Newsletter states: Planned, Open, Waiting for approval, Approved, Published.

Each newsletter has dates in this order: **Articles by**, **Approve by**, **Publish**, and a page budget. The sample newsletters are November 2026 and December 2026 (both published), January 2027 (Open) and February 2027 (Planned), so Past always shows a published newsletter. The sample dates follow today's date, and names follow the publish month: when the next publish date is less than 13 days away, that newsletter is Approved and waiting to publish, and the one after it is Planned.

## Screens and labels

- **Send an article:** About you (Name, Email), Your article (Article title, Article text), Photos (Add photos (optional), with **Choose photos**). Each photo has a caption, a credit and who is in it. A photo with an error shows a red pill and opens by itself. Send my article.
- **My articles:** a summary line, then Current and Past lists. Each row opens to the article, its status and its buttons.
- **Articles:** tabs Inbox and Declined. The Inbox has a search, a status filter and a Possible repeats filter, a summary, three tiles (New, In review, Approver changes) and the list. Declined lists declined articles, then those withdrawn by the contributor.
- **Newsletters:** tabs Current, Upcoming and Past, with From year and To year on Upcoming and Past. Each newsletter on Upcoming and Past is one row that opens in place. A newsletter shows its dates, any Check lines, one button row that starts with **Preview newsletter** and then its action button, and Articles by category.
- **Reports:** tabs Pages planned, Article progress, Deadline risk and Top contributors. Each has a From year, To year and Newsletter choice. With All newsletters, each report keeps its own columns, one row per newsletter; Deadline risk shows each newsletter's status, and a Check or Action needed line, with a link to the fix, only under a newsletter at risk. Every article counts, in the reports, towards the newsletter whose Articles by date it was sent before, so publishing never changes a newsletter's figures.
- **For approval:** one sentence ("January 2027: 4 articles, approve by 22 Dec 2026." or "None waiting for approval."), tiles To approve, Approver changes and Approved, the newsletter card (dates, any Check line, then **Preview newsletter**, **Approve newsletter** and **Request changes** in one row), then the articles, and Past, where each published newsletter opens in its row.
- **Admin:** Maintain newsletters (**Add a newsletter**), Maintain categories (**Add a category**), Maintain checks (sizes, limits and the pause switch) and Maintain users (**Add a user**, which sends the invite). Removing access shows a Check box with **Remove access** and **Cancel**.

The sub-tab band sits under the header, above the page title, on every page that has sub-tabs (Articles, Newsletters, Reports and Admin), at every screen width.

## Messages

- Errors use one box headed "Action needed: N things to fix". Each line links to its field and the field shows its message.
- Warnings use a gold Check box whose headline says what to check ("Check: Publish January 2027", "Check: Make the changes the editor asked for"). Information (for example the paused notice and the possible repeat note) uses the Info box: Nebula blue bar on a Stardust background, marked info.
- Toasts say what happened and to what: "Accepted for January 2027: “Title”.", "Declined: “Title”.", "Changes requested: “Title”.", "Category added: Sport.", "March 2027 added.", "Access removed: Maren Holt.", "Invite sent to name@example.com."
- Empty lists say "None."

## The live checks

Maintain checks lists 10 checks: Required fields, Article length, File type, Photo size, Sharpness, Words allowed in capitals, Caption and photo credit, People and consent, Names re-read and Possible repeat. Sizes, word limits, the maximum title length and the number of photos are settings. Admin can also pause new articles ("New articles paused.").

## Photo files

Sample photos are in `assets/photos/` (the build copies `assets/` to `docs/assets/`). Every sample photo is at least 1600 x 1067 pixels and none shows a season or people who do not match the caption. Some sample articles have no photo. If a file is missing the page shows a neutral block.

- `lifeboat-open-day-1.jpg`, `lifeboat-open-day-2.jpg`, `lifeboat-open-day-raffle-1.jpg`
- `harbour-wall-1.jpg`, `harbour-wall-update-1.jpg`

## The Apps Script version (`src/`)

It runs in the client's own Google account. Google's usage limits apply (see `docs/FACTS.md`).

- `Code.gs`: the web app, saving each submission to its own Drive folder and one row in the tracker Sheet, and every decision with who and when.
- `Checks.gs` and `Checks.html`: the same check logic as the demo page, copied from `build/core.js`.
- `Form.html`, `Team.html`, `Client.html`: simple pages. The demo page is the design reference.
- `appsscript.json` and `sheet-*.csv`: settings, and the layout of the tracker Sheet with made-up data (Submissions, Issues, Log, Settings). `setup()` makes the Users tab.

Hand-over: make a project in the client's Google account, add the files, run `setup()`, put the admin's Google email in the Users tab, deploy as a web app (form link open to all, team link for signed-in users), then test sign-in with the real accounts. If the signed-in email comes back blank the page stays closed.

## Tests

- `npm test`: the shared logic (`tests/core.test.js`), `Code.gs` against mock Google services (`tests/appsscript.mock.test.js`) and `tests/acceptance_check.py`, which clicks through the real screens (send back to approver, future publish date, sample dates at 12 Dec, 31 Dec, 1 Jan and 15 Jun, withdraw and send again, PDF, Copy as HTML, access by role, paused form, every sample article and photo).
- Browser suites (Python Playwright, Chromium, 1280 and 390): `design`, `qa`, `browser`, `fixes`, `month`, `drag`, `repeat`, `writing`, `overflow`, `flow`, `clear`, `levels`, `dates`, `round3`, `round4` and `crawl`, each run as `python3 tests/NAME_check.py`.
- `tests/app_map.json` and the `data-ic` markup in the page let InterNova's shared rules check read each screen.
- `python3 tests/screenshots.py` retakes the screenshots in `screenshots/`.
- The Apps Script files were tested with mocks only, never in a real Google account.

## Not verified

- Google sign-in, Drive and Sheets limits and the Apps Script deployment were not tried in a real account.
- Email sending is not part of this demo.
