# Padavan Build Manager MCP

Remote MCP control plane for the existing GitHub Actions firmware builder. **All compilation remains on GitHub-hosted Actions runners.** This service only validates build requests, dispatches the existing workflow, and reads run/job/artifact metadata.

## Current repository integration

The manager dispatches only:

- Workflow: .github/workflows/padavan-classic-builder.yml
- Event: workflow_dispatch
- Inputs: model, profile, config_overrides

This is the repository's unified workflow. It validates the selected board/profile through builder/cli/catalog.py, then calls the WR1200JS or recipient-board build workflow as appropriate. Do not dispatch the lower-level recipient workflow directly from this manager.

The workflow file must exist on the repository default branch for GitHub to expose workflow_dispatch. The requested branch is supplied as the dispatch ref, so the build checks out that branch's source. The manager checks the branch SHA before approval and again immediately before dispatch.

## Tools

| Tool | Effect |
| --- | --- |
| list_boards | Read build-enabled boards and supported profiles |
| prepare_build | Validate request; creates a short-lived, one-use approval |
| start_build | Dispatch workflow; requires approval ID and exact phrase |
| list_recent_builds | List recent workflow runs |
| get_build_status | Read run and job status |
| get_build_logs | Read job/step states and GitHub log links |
| get_build_artifacts | List artifact metadata and GitHub download page |

No tool changes source files, creates branches/PRs, merges PRs, pushes commits, or writes to routers. There is no automatic build on server startup.

## Approval flow

1. Call prepare_build with a board ID, profile and branch.
2. Show the returned repository, branch, exact commit SHA, model, profile and configuration override to the user.
3. Wait for explicit approval of that exact plan.
4. Only then call start_build with both approval_id and the exact confirmation_phrase.
5. The approval is one-use and expires after APPROVAL_TTL_SECONDS (default 10 minutes). If the branch SHA changes, dispatch is rejected and a new plan is required.

The server exposes start_build as a destructive/write tool so compatible MCP clients can apply their own confirmation UX as well. The one-use approval is an additional server-side gate, not a substitute for user consent.

## GitHub permissions

Create a fine-grained personal access token limited to this repository:

- Actions: Read and write — required for workflow dispatch and reading run metadata.
- Contents: Read-only — required to validate branches, workflow and board registry.

Do not put the token in the repository, image, MCP request, or ChatGPT prompt. Supply it only as a runtime secret. Prefer a dedicated GitHub App installation token if you later automate token rotation.

## Run with Docker

~~~sh
cp .env.example .env
# Edit .env and supply GITHUB_TOKEN and a random MCP_BEARER_TOKEN.
docker build -t padavan-build-manager-mcp .
docker run --rm --name padavan-build-manager-mcp \\
  --env-file .env -p 8787:8787 padavan-build-manager-mcp
~~~

Health check: GET /healthz

MCP endpoint: POST /mcp (Streamable HTTP, stateless). Protect it with HTTPS. Do not expose port 8787 directly to the public internet; put it behind a TLS reverse proxy or a supported secure MCP tunnel. Configure the MCP client with the public HTTPS URL and Bearer authentication using MCP_BEARER_TOKEN.

Run locally for development:

~~~sh
npm install
npm test
npm start
~~~

## Configuration

See .env.example. The default ref allowlist permits main and branches under feat/, fix/, port/, chore/, and codex/. Narrow or extend it deliberately. The process should run as one replica because pending one-time approvals are held in memory; use a shared, atomic approval store before scaling horizontally.

## Important operational limits

- GitHub Actions runner time, concurrency and artifact retention remain governed by repository settings and workflow definitions.
- Artifact contents are not proxied through this MCP server. The tool returns artifact metadata and the GitHub Actions run page where the user can download them.
- get_build_logs returns job/step summaries and GitHub log links; GitHub retains the raw logs.
- The manager never marks a board as hardware-tested. A successful CI image build is not physical device acceptance.
- A workflow dispatch uses the workflow definition on the default branch. Changes to the workflow file on a feature branch do not become dispatchable until that workflow change reaches the default branch.
- ChatGPT custom MCP connections require a supported workspace/plan and the ChatGPT web app. Mobile clients do not currently create custom MCP connections. Until the account supports custom MCP connections, this server can be tested with a compatible MCP client such as an MCP inspector; GitHub Actions still runs the builds.

## Security checklist before deployment

- Use a dedicated fine-grained token scoped to this repository.
- Generate a unique bearer secret of at least 32 random bytes.
- Terminate TLS; use a private tunnel if possible.
- Keep a narrow branch allowlist.
- Do not enable unauthenticated access to /mcp.
- Rotate credentials immediately if exposed.
- Keep a single server replica unless approval storage is moved to a shared transactional store.
