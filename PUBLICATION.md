# GitHub publication

Target: `RabariDev/student-engagement-risk-intelligence`.

Prepared locally on 26 November 2026. Publication has not yet been completed
at this document revision. GitHub connector and Git Credential Manager both
authenticated as RabariDev. Target repository lookup returned absent.
The original upstream commit is preserved as the parent of the adaptation.
Creation/push will use normal Git operations, without force or replacement
of an existing repository.

If automatic creation is unavailable, after signing into GitHub as RabariDev,
create an **empty** public repository named `student-engagement-risk-intelligence`
with no generated README/licence. From this project root:

```powershell
git status
git remote -v
# Run remote add only if origin is absent:
git remote add origin https://github.com/RabariDev/student-engagement-risk-intelligence.git
git push -u origin main
```

Do not replace a different existing origin and do not force-push. The helper
`python scripts/publish.py` checks authentication/absence without mutation;
`python scripts/publish.py --publish` creates and pushes only when the target
is absent and the reviewed working tree is clean.
