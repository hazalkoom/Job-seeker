# Changelog

## 5.0.0

- Filter stale jobs and delivered URL aliases before applying pending notification limits.

- Refocused the app on public job discovery and Telegram links for manual applications.
- Removed submission automation, candidate profiles/answer banks, all working-tree CVs,
  CV generation, browser dependencies, inbox access, referral tools, and the web API.
- Replaced the submission workflow with scheduled discovery and persistent alert history.
- Kept all company registry entries and the existing local job database.
- Split matching and source code into small functions; enforce a 20-line production
  function limit with an architecture test.
- Added configurable source concurrency, page/query budgets, and bounded robots-aware
  crawling of public career websites.
- Retained discovery regressions and added offline tests for the simpler alert flow.
- Consolidated setup, configuration, architecture, source, operations, and development docs.

Earlier release details remain available in Git history.
