# ChatGPT build control through GitHub PR comments

This is an optional control channel for the existing Padavan Classic Builder.
It avoids a custom MCP server and does not store a personal access token.

## How it works

1. ChatGPT prepares the target list and reads the current default-branch SHA.
2. The user explicitly confirms the exact command and SHA.
3. The linked GitHub integration posts that command as a top-level comment on an
   **open pull request targeting the default branch**.
4. The `issue_comment` workflow accepts commands only from the repository owner.
5. The workflow verifies the PR is still open, its base is the default branch,
   and the SHA in the comment still equals the default-branch head.
6. It enumerates the canonical build-enabled board catalogue and validates
   `All` for every board, then dispatches the existing
   `padavan-classic-builder.yml` workflow once per board.

All compilation remains on GitHub Actions runners. This controller does not
compile locally, merge pull requests, publish releases, or flash devices.

## Exact command

The command must be the entire comment body, with no additional text:

```text
/padavan-build-all CONFIRM <40-character-lowercase-main-SHA>
```

The SHA must be the current default-branch commit. This makes the user's
approval specific to the source revision being built. If the branch moves
before all dispatches complete, the controller stops sending further requests.
The workflow summary lists successful and failed dispatch requests.

## Permissions and safeguards

- Uses the workflow's short-lived `GITHUB_TOKEN`, not a PAT or stored secret.
- Workflow permissions are limited to `contents: read`, `pull-requests: read`,
  and `actions: write`.
- Only the repository owner's GitHub user account can issue the command.
- Only comments on open PRs targeting the default branch are considered.
- The command must match exactly; ordinary comments do nothing.
- Each board is validated through the Builder's own catalog validator before
  any workflow is dispatched.
- `All` means all profiles supported by that board; unsupported profiles are
  not fabricated.
- A rerun of the controller workflow should not be used to repeat a batch:
  inspect the already-created workflow runs first.

## Enabling it

The workflow must first be merged into the default branch. After that, ChatGPT
can post the exact confirmation comment to any open PR targeting the default
branch, using the linked GitHub integration. No build is started merely by
merging this controller PR.
