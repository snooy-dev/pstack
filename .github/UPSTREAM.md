# Syncing snooy-dev/pstack

The [workflow](workflows/sync-upstream.yml) checks `backnotprop/pstack:main` every day at 19:17 UTC (04:17 KST the following day). Use **Actions → Sync pstack upstream → Run workflow** on main for a manual check. GitHub may delay scheduled runs. The upstream mirror maintains its own Cursor sync process described in MIRROR.md.

Enable Actions in the fork. The workflow needs permission to push to main and **Settings → Actions → General → Allow GitHub Actions to create and approve pull requests** to open PRs. It never approves them. If PR creation is denied, use the comparison link in the run summary.

Clean merges retain both histories. Conflicts, README or marketplace edits, changes under .github, and changes to matching Codex model rules go to `sync/pstack-upstream` for review. While its PR is open, further syncs wait. Resolve conflicts on that branch, merge with **Create a merge commit**, then delete the review branch. Squashing loses the upstream ancestry. A failed push never forces an update. Changes to workflow files may require a maintainer with workflow write permission.
