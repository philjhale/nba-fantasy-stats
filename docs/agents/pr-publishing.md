# PR publishing preflight

Before the first push:

1. Check the configured push URL with `git remote -v`. Confirm it points to the repository intended for the PR.
2. Check that the session authorizes publishing to that destination. An existing request to push or open a PR covers the push to its intended repository. If the environment requires explicit authorization and the request only covers local work, ask for authorization before pushing and name the destination.
3. Check the configured GitHub connection for repo write access when it exposes that information. For a GitHub CLI connection, use `gh repo view OWNER/REPO --json viewerPermission`. If access is blocked, report the specific restriction and keep the commit local. Once the destination and authorization are confirmed and the connection is usable, push the branch and open the PR.
