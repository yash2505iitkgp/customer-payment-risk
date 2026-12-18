# Consumer Payment Risk

Deploy this folder as a standalone static site. Use Vercel Other, leave the build command empty and use public for the output directory. For a local preview open public/index.html in a current browser.

The default 480 synthetic records demonstrate the controls. For a private walkthrough choose Load local data and select Bills-private.json from your own device. Keep this file and exported CSVs outside the repository and deployment. Reload to clear the session. Use only an authorized device and a trusted deployment.

The local file contains previously scored bills, date-specific changes in reconciliation and eligibility, audit groups and historical evaluation labels. The browser replays policy decisions and ranking for 27 Sep through 16 Dec 2025. It does not run training or predict new bills. No staff logs are included. Follow-up is temporary and no action is sent.

For a walkthrough use the default date with local data. Try C004602-36 for squad, C000003-36 for call, C000009-36 for SMS and C000123-36 for combined contact. Change visit slots and review the waitlist. The global ranking precedes month filtering. Group labels are used for the audit only. Historical payment outcomes are only used in Shadow comparison.

Vercel Hobby is for personal non-commercial use. Use an appropriate plan for a commercial deployment.
