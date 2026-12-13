# PR publishing preflight

Before the first push:

1. Choose the remote for the PR and check all its push URLs with `git remote get-url --push --all <remote>`. Confirm they point to the intended repository and name that remote explicitly when pushing.
2. Check that the session authorizes publishing to that destination. An existing request to push or open a PR covers the push to its intended repository. If the environment requires explicit authorization and the request only covers local work, ask for authorization before pushing and name the destination.
3. Check write access using the credential and transport that will perform the push. If Git uses the GitHub CLI credential helper for that remote, `gh repo view OWNER/REPO --json viewerPermission` checks the repository role of that account. If Git uses another credential or the push connection is uncertain, use `git push --dry-run <remote> HEAD:refs/heads/<branch>` to check the actual connection without updating the remote branch. If access is blocked, report the specific restriction and keep the commit local. Otherwise, push the branch and open the PR.
