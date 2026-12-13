# Screenshots for visual pull requests

1. Capture a PNG of the changed view with enough context to identify the affected screen. Use representative data and exclude unrelated private details.
2. Add the screenshot to the GitHub PR description. In the description editor, drag in the PNG or use the attachment picker. Wait for the upload to finish, give the image descriptive alt text, and save the description.
3. If the attachment control is unavailable, publish the PNG on a screenshot-only branch in the same repository. Embed the commit-pinned image in the description using GitHub Markdown. Keep the branch available so the image link stays usable.

   ```markdown
   ![Season standings showing Hale League ranks](https://github.com/OWNER/REPO/blob/COMMIT_SHA/standings.png?raw=true)
   ```

4. Reload the saved GitHub PR page and verify that the full image renders inline in the description. Report the PR ready after that check passes. If upload or render verification is blocked, report the specific blocker with the PR link.
