# GitHub publication

Target: `RabariDev/student-engagement-risk-intelligence`.

**Published and verified on 26 November 2026:**
[RabariDev/student-engagement-risk-intelligence](https://github.com/RabariDev/student-engagement-risk-intelligence).
Visibility: public; default branch: `codex/standalone-history`.

## Standalone commit history

The default branch starts from a new snapshot commit authored and committed
by RabariDev. It has no inherited parent commits. The snapshot's file tree
was verified identical to the previously published project before these
publication notes were updated; application code, models, measured results,
licences and source acknowledgements are unchanged.

The former `main` branch is retained as a non-default history backup, and a
complete local backup is stored at `.git/history-backup-20261126.bundle`.
No force-push, commit-author reassignment, repository deletion or branch
deletion was used. GitHub contributor displays use default-branch history;
their cached data can take about 24 hours to refresh. See
[GitHub's contributor documentation](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-a-projects-contributors).

Source code remains credited in `NOTICE.md` and `LICENSE`. A fresh snapshot
commit records publication of the assembled project, not original authorship
of every source file.

Project presentation uses standalone Student Engagement Risk Intelligence
branding maintained by RabariDev. The repository description, README and
dashboard describe platform capabilities; source acknowledgements are in
`NOTICE.md` alongside the unchanged MIT licence and separate dataset credits.

GitHub connector and Git Credential Manager both authenticated as RabariDev.
The target was absent before creation. Created an empty repository and pushed
normally; no force-push, remote replacement or existing repository overwrite.
GitHub metadata confirms the owner/name and push/admin permissions.

The historical publication on the backup `main` branch began with
commit `c10ce56097b6b304909a3e8e222345db55b1f710`.
`git ls-remote origin refs/heads/main` matched local HEAD immediately after
publication. Original upstream parent:
`f42e3b5d62cd570f2a693f1dbca53810d04a5d8c`.
Subsequent documentation commits record this verification receipt.

Configured remotes:

- `origin`: this new RabariDev repository.
- `upstream`: DEADSERPENT/The-Dropout-Signal (read-only reference during this task).

For reviewed future changes, from the project root:

```powershell
git status
git remote -v
git push origin codex/standalone-history
```

Do not replace a different existing origin and do not force-push. The helper
`python scripts/publish.py` checks authentication/absence without mutation;
`python scripts/publish.py --publish` creates and pushes only when the target
is absent and the reviewed working tree is clean.

The heuristic staged-file scan found no secret-pattern matches or excluded
generated/private paths. `LICENSE` is unchanged from upstream. Generated models,
student-level holdouts, MLflow data, venv, node_modules and `.env` were excluded.
Public UCI data, its separate attribution/licence notice and aggregate measured
evidence were included. No credentials were printed or written to project files.
