# Facts checked against Google's own docs

Checked on 2026-12-11 and 2026-12-12 using Google's Apps Script pages. Quotes are short and exact as returned.

| Claim the build relies on | Quote | URL |
|---|---|---|
| A web app needs a doGet or doPost function | "It contains a `doGet` or `doPost` function." | https://developers.google.com/apps-script/guides/web |
| A web app can run as its owner | "the script always executes as you, the owner of the script" | https://developers.google.com/apps-script/guides/web |
| A script lock stops two people running code at once | "prevents any user from concurrently running a section of code" | https://developers.google.com/apps-script/reference/lock/lock-service |
| The lock is only taken when waitLock or tryLock is called | "the lock is not actually acquired until" tryLock or waitLock | https://developers.google.com/apps-script/reference/lock/lock-service |
| The signed-in email can be blank | getEmail result can be "a blank string" under some security policies | https://developers.google.com/apps-script/reference/base/session |
| DriveApp can make folders | "Creates a folder in the root of the user's Drive with the given name." | https://developers.google.com/apps-script/reference/drive/drive-app |

Left out because not verified: upload size limits for google.script.run, daily quotas, and exactly how the active-user email behaves for a web app that runs as its owner. The README says to test the last one at hand-over.
