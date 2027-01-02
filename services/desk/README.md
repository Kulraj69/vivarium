# Rehoboam desk
The companion to the Forecast Atlas uses the hosted sign-in gateway and D1. Only deploy behind the trusted identity gateway that strips untrusted identity headers. Set REPORT_OWNER to the dashboard owner's verified account email in the runtime configuration. Run node test.mjs with Node 24. The test uses simulated gateway headers and an in-memory SQLite instance. Browser sign-in remains a separate hosted flow.

## How the two origins work

The Atlas stays on GitHub Pages. Public data continues to come directly from the published repository branches. The shared client lives in [desk.js](../../demo/desk.js) and [desk.css](../../demo/desk.css). After editing either, run `python scripts/sync_interface.py` and verify with `python scripts/sync_interface.py --check`.

1. A visitor chooses **My desk**. A browser save stores a label and relative view in local storage. Deleting browser storage removes these, including the usage preference. The limit is 50 local views.
2. **Save to account** navigates to the companion with the view route, selected identifiers and opt-in flag. It excludes free-text searches. Identity and sign-out happen on the companion. No access token or identity is sent back to GitHub Pages.
3. The server checks the view path and permitted parameters. An authenticated visitor confirms the label. A same-origin form submits the write. Each account can keep up to 100 bookmarks. Saving the same view updates its name.
4. D1 stores the site-scoped user ID, view, label and update time. Every read and deletion filters by user ID. Remove a saved link to delete its row. Signing out does not clear device saves.

## Owner analytics

Sign in on [My desk](https://rehoboam-my-desk.kulraj-1343.chatgpt.site/) with the owner account and select **Analytics**. The [report](https://rehoboam-my-desk.kulraj-1343.chatgpt.site/report) and [CSV](https://rehoboam-my-desk.kulraj-1343.chatgpt.site/report.csv) require the configured owner email. Never commit this value or a credential.

- The report covers 30 UTC dates including today. It groups counts by day, page and action. The database retains daily aggregate counts beyond the reporting window. Current library totals count existing saves and distinct accounts with at least one save across all dates.
- Visitors opt in under **My desk → Usage analytics** on the hosted Atlas. Only then does the browser send page and action labels. Events include visits, guide opens, exploration clicks, integration opens, copies, feed checks, desk opens and save intent. The account service counts opted-in sign-in returns and completed save requests. Returns are not an authentication audit log. No email, profile, search text, topic, visitor identifier or IP address is stored in the totals table. Hosting providers can process network metadata.
- A page view is a page load or initial opt-in. Hash-only changes do not re-count it. Counts can include repeat actions, automated traffic or forged public events. Do not treat them as unique users or as a conversion funnel. Consent is per browser. Opting out stops future client events and new handoffs. The analytics endpoint accepts only fixed event and surface names.
- An empty report is expected before opt-in. The signed-out report endpoint returns 403. The public site can still be browsed if the desk is unavailable.

## Reproducing the service

The source mirror contains the ESM worker, tests and SQL. Deployment is independent from Pages. Place the worker behind a gateway that supplies trusted site-scoped identity headers and handles sign-in and sign-out routes. Bind D1 as DB, apply the migration in drizzle, configure REPORT_OWNER in the hosted environment and keep the client host, CSP and origin allowlist in sync. Never run the worker directly on an untrusted network without this identity boundary. No private IDs or deploy tokens are required for tests.

Run `node services/desk/test.mjs` from the repository root with Node 24. The account workflow also checks signed-out access against production. The browser suite uses recorded public snapshots and intercepts analytics, leaving real totals untouched.
