import crypto from "node:crypto";
import express from "express";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { z } from "zod";

const REPOSITORY = process.env.GITHUB_REPOSITORY || "Andrzej1973/padavan-classic-builder";
const DEFAULT_BRANCH = process.env.GITHUB_DEFAULT_BRANCH || "main";
const WORKFLOW_FILE = "padavan-classic-builder.yml";
const API_ROOT = "https://api.github.com";
const PORT = Number(process.env.PORT || 8787);
const TTL_SECONDS = Math.min(1800, Math.max(60, Number(process.env.APPROVAL_TTL_SECONDS || 600)));
const ALLOWED_REF = new RegExp(process.env.ALLOWED_REF_REGEX || "^(main|(?:feat|fix|port|chore|codex)/[A-Za-z0-9._/-]+)$");
const pendingApprovals = new Map();

for (const key of ["GITHUB_TOKEN", "MCP_BEARER_TOKEN"]) {
  if (!process.env[key] || process.env[key].length < (key === "MCP_BEARER_TOKEN" ? 32 : 20)) {
    throw new Error(key + " must be configured; refusing to start without credentials.");
  }
}
if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) throw new Error("PORT is invalid.");

const [OWNER, REPO] = REPOSITORY.split("/");
if (!OWNER || !REPO || REPOSITORY.split("/").length !== 2) throw new Error("GITHUB_REPOSITORY must be owner/repo.");

function safeRef(ref) {
  return typeof ref === "string" && ref.length <= 180 && !ref.startsWith("-") &&
    !ref.includes("..") && !/[~^:?*\\[\\]\\\\]/.test(ref) &&
    !ref.endsWith(".") && !ref.endsWith(".lock") && ALLOWED_REF.test(ref);
}
function equalSecret(a, b) {
  const aa = Buffer.from(String(a || ""));
  const bb = Buffer.from(String(b || ""));
  return aa.length === bb.length && crypto.timingSafeEqual(aa, bb);
}
function textResult(value) {
  return { content: [{ type: "text", text: typeof value === "string" ? value : JSON.stringify(value, null, 2) }] };
}
function githubUrl(path) { return API_ROOT + "/repos/" + OWNER + "/" + REPO + path; }

async function github(path, options = {}) {
  const response = await fetch(githubUrl(path), {
    ...options,
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: "Bearer " + process.env.GITHUB_TOKEN,
      "X-GitHub-Api-Version": "2022-11-28",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers
    }
  });
  const body = response.status === 204 ? null : await response.text();
  let data = null;
  if (body) { try { data = JSON.parse(body); } catch { data = body; } }
  if (!response.ok) {
    const message = data && typeof data === "object" ? data.message : String(data || response.statusText);
    throw new Error("GitHub API " + response.status + ": " + message);
  }
  return data;
}
async function getBranch(ref) {
  if (!safeRef(ref)) throw new Error("Branch is not allowed by ALLOWED_REF_REGEX.");
  const branch = await github("/branches/" + encodeURIComponent(ref));
  if (!branch?.commit?.sha) throw new Error("GitHub did not return a branch commit SHA.");
  return { name: branch.name, sha: branch.commit.sha };
}
async function getWorkflow() {
  const workflow = await github("/actions/workflows/" + WORKFLOW_FILE);
  if (workflow.state !== "active") throw new Error("Workflow " + WORKFLOW_FILE + " is not active.");
  const file = await github("/contents/.github/workflows/" + WORKFLOW_FILE + "?ref=" + encodeURIComponent(DEFAULT_BRANCH));
  const source = Buffer.from(file.content || "", "base64").toString("utf8");
  if (!/workflow_dispatch\\s*:/.test(source)) throw new Error("The default-branch workflow does not declare workflow_dispatch.");
  return workflow;
}
async function getBuildableBoard(ref, model) {
  const file = await github("/contents/.internal/firmware/boards/boards.json?ref=" + encodeURIComponent(ref));
  const registry = JSON.parse(Buffer.from(file.content || "", "base64").toString("utf8"));
  const board = (registry.boards || []).find(item => item.id === model);
  if (!board || board.build_enabled !== true) throw new Error("Board '" + model + "' is not build-enabled on " + ref + ".");
  if (!Array.isArray(board.profiles) || board.profiles.length === 0) throw new Error("Board has no buildable profiles.");
  return board;
}
function validateOverrides(value) {
  if (!value) return "";
  if (typeof value !== "string" || value.length > 240) throw new Error("config_overrides must be a short repository-relative path.");
  if (!/^\\.internal\\/firmware\\/boards\\/custom\\/[A-Za-z0-9._-]+\\.config$/.test(value) || value.includes("..")) {
    throw new Error("config_overrides must point to a committed .config under .internal/firmware/boards/custom/.");
  }
  return value;
}
async function assertOverrideExists(ref, path) {
  if (path) await github("/contents/" + path.split("/").map(encodeURIComponent).join("/") + "?ref=" + encodeURIComponent(ref));
}
async function findRunForDispatch(ref, sha, workflowId, createdAt) {
  for (let attempt = 0; attempt < 8; attempt++) {
    const result = await github("/actions/runs?branch=" + encodeURIComponent(ref) + "&event=workflow_dispatch&per_page=30");
    const match = (result.workflow_runs || []).find(run =>
      run.workflow_id === workflowId && run.head_sha === sha && Date.parse(run.created_at) >= createdAt - 5000
    );
    if (match) return match;
    await new Promise(resolve => setTimeout(resolve, 1500));
  }
  return null;
}
function cleanupApprovals() {
  const now = Date.now();
  for (const [id, item] of pendingApprovals) if (item.expiresAt <= now) pendingApprovals.delete(id);
}
setInterval(cleanupApprovals, 30_000).unref();

function registerTools(server) {
  server.registerTool("list_boards", {
    title: "List buildable Padavan boards",
    description: "Read-only. Lists only boards marked build_enabled in the canonical registry at the selected branch.",
    inputSchema: { ref: z.string().default(DEFAULT_BRANCH) },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
  }, async ({ ref }) => {
    const branch = await getBranch(ref);
    const file = await github("/contents/.internal/firmware/boards/boards.json?ref=" + encodeURIComponent(ref));
    const registry = JSON.parse(Buffer.from(file.content || "", "base64").toString("utf8"));
    const boards = (registry.boards || []).filter(board => board.build_enabled === true).map(board => ({
      id: board.id, name: board.name, profiles: board.profiles || [], platform: board.platform,
      linux: board.linux, status: board.status
    }));
    return textResult({ repository: REPOSITORY, ref, sha: branch.sha, buildable_boards: boards });
  });

  server.registerTool("prepare_build", {
    title: "Prepare a firmware build",
    description: "Does not start a build. Validates branch, exact SHA, build-enabled board, profile, committed overrides and the default-branch dispatch workflow. Returns a one-time approval ID and exact confirmation phrase. The user must explicitly approve these exact parameters before start_build is called.",
    inputSchema: {
      model: z.string().min(1).max(80),
      profile: z.enum(["All", "Standard", "SQM", "IoT", "Performance"]).default("All"),
      ref: z.string().min(1).max(180).default(DEFAULT_BRANCH),
      config_overrides: z.string().max(240).optional().default("")
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: false, openWorldHint: false }
  }, async ({ model, profile, ref, config_overrides }) => {
    const branch = await getBranch(ref);
    const [board, workflow] = await Promise.all([getBuildableBoard(ref, model), getWorkflow()]);
    if (profile !== "All" && !board.profiles.includes(profile)) {
      throw new Error(model + " supports: " + board.profiles.join(", ") + ". Requested: " + profile + ".");
    }
    const overrides = validateOverrides(config_overrides);
    await assertOverrideExists(ref, overrides);
    const id = crypto.randomUUID();
    const phrase = "CONFIRM BUILD " + id.slice(0, 8).toUpperCase();
    pendingApprovals.set(id, {
      phrase, ref, sha: branch.sha, model, profile, config_overrides: overrides,
      workflowId: workflow.id, expiresAt: Date.now() + TTL_SECONDS * 1000
    });
    return textResult({
      status: "awaiting_user_approval", approval_id: id, confirmation_phrase: phrase,
      expires_in_seconds: TTL_SECONDS, repository: REPOSITORY, workflow: WORKFLOW_FILE,
      ref, commit_sha: branch.sha,
      board: { id: board.id, name: board.name, supported_profiles: board.profiles },
      selected_profile: profile, config_overrides: overrides || null,
      effect: "A GitHub Actions workflow_dispatch will compile firmware and upload artifacts. No source files, branches, PRs or router devices will be changed."
    });
  });

  server.registerTool("start_build", {
    title: "Start approved GitHub Actions build",
    description: "WRITE ACTION. Call only after the user explicitly approves the exact plan returned by prepare_build. Requires the one-time approval ID and exact confirmation phrase. Rechecks that the branch still points to the prepared SHA, then dispatches only padavan-classic-builder.yml.",
    inputSchema: { approval_id: z.string().uuid(), confirmation_phrase: z.string().min(10).max(80) },
    annotations: { readOnlyHint: false, destructiveHint: true, idempotentHint: false, openWorldHint: true }
  }, async ({ approval_id, confirmation_phrase }) => {
    const item = pendingApprovals.get(approval_id);
    if (!item || item.expiresAt <= Date.now()) {
      pendingApprovals.delete(approval_id);
      throw new Error("Approval is missing or expired. Run prepare_build again.");
    }
    if (!equalSecret(item.phrase, confirmation_phrase)) throw new Error("Confirmation phrase does not match; no build was started.");
    const branch = await getBranch(item.ref);
    if (branch.sha !== item.sha) {
      pendingApprovals.delete(approval_id);
      throw new Error("Branch HEAD changed after approval. No build was started; prepare a new plan.");
    }
    const workflow = await getWorkflow();
    if (workflow.id !== item.workflowId) throw new Error("Workflow identity changed after approval. Prepare a new plan.");
    pendingApprovals.delete(approval_id);
    const createdAt = Date.now();
    const dispatch = await github("/actions/workflows/" + WORKFLOW_FILE + "/dispatches", {
      method: "POST",
      body: JSON.stringify({ ref: item.ref, inputs: {
        model: item.model, profile: item.profile, config_overrides: item.config_overrides
      } })
    });
    let run = dispatch?.workflow_run_id
      ? await github("/actions/runs/" + dispatch.workflow_run_id)
      : await findRunForDispatch(item.ref, item.sha, workflow.id, createdAt);
    return textResult({
      status: run ? run.status : "dispatch_accepted_run_lookup_pending",
      run_id: run?.id ?? dispatch?.workflow_run_id ?? null,
      run_url: run?.html_url ?? dispatch?.run_url ?? null,
      repository: REPOSITORY, workflow: WORKFLOW_FILE, ref: item.ref, commit_sha: item.sha,
      model: item.model, profile: item.profile,
      message: run ? "GitHub Actions accepted the build. Use get_build_status to monitor it." : "Dispatch was accepted; query recent runs shortly if run_id is not yet available."
    });
  });

  server.registerTool("list_recent_builds", {
    title: "List recent firmware builds",
    description: "Read-only. Lists recent runs of the unified Padavan Classic Builder workflow.",
    inputSchema: { ref: z.string().optional() },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
  }, async ({ ref }) => {
    const workflow = await getWorkflow();
    const query = ref ? "?branch=" + encodeURIComponent(ref) + "&per_page=20" : "?per_page=20";
    const result = await github("/actions/workflows/" + workflow.id + "/runs" + query);
    return textResult((result.workflow_runs || []).map(run => ({
      id: run.id, name: run.name, display_title: run.display_title, status: run.status,
      conclusion: run.conclusion, branch: run.head_branch, sha: run.head_sha,
      created_at: run.created_at, updated_at: run.updated_at, url: run.html_url
    })));
  });

  server.registerTool("get_build_status", {
    title: "Get firmware build status",
    description: "Read-only. Returns run state and job-level conclusions for a GitHub Actions build.",
    inputSchema: { run_id: z.number().int().positive() },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
  }, async ({ run_id }) => {
    const [run, jobs] = await Promise.all([
      github("/actions/runs/" + run_id), github("/actions/runs/" + run_id + "/jobs?per_page=100")
    ]);
    return textResult({
      id: run.id, status: run.status, conclusion: run.conclusion, branch: run.head_branch,
      sha: run.head_sha, created_at: run.created_at, updated_at: run.updated_at, url: run.html_url,
      jobs: (jobs.jobs || []).map(job => ({
        name: job.name, status: job.status, conclusion: job.conclusion,
        started_at: job.started_at, completed_at: job.completed_at, url: job.html_url
      }))
    });
  });

  server.registerTool("get_build_logs", {
    title: "Get build job and step log index",
    description: "Read-only. Returns job/step states and direct GitHub Actions log-page links. Raw log archives remain hosted by GitHub and are opened from those links.",
    inputSchema: { run_id: z.number().int().positive() },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
  }, async ({ run_id }) => {
    const jobs = await github("/actions/runs/" + run_id + "/jobs?per_page=100");
    return textResult((jobs.jobs || []).map(job => ({
      job: job.name, status: job.status, conclusion: job.conclusion, url: job.html_url,
      steps: (job.steps || []).map(step => ({ name: step.name, status: step.status, conclusion: step.conclusion, number: step.number }))
    })));
  });

  server.registerTool("get_build_artifacts", {
    title: "List firmware build artifacts",
    description: "Read-only. Lists artifact names, sizes and expiry. Open the run URL in GitHub to download firmware ZIPs/images.",
    inputSchema: { run_id: z.number().int().positive() },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
  }, async ({ run_id }) => {
    const [run, result] = await Promise.all([
      github("/actions/runs/" + run_id), github("/actions/runs/" + run_id + "/artifacts?per_page=100")
    ]);
    return textResult({
      run_url: run.html_url,
      artifacts: (result.artifacts || []).map(item => ({
        name: item.name, size_in_bytes: item.size_in_bytes, expired: item.expired, expires_at: item.expires_at
      })),
      note: "Firmware downloads are available from the Artifacts section of run_url."
    });
  });
}

const app = express();
app.disable("x-powered-by");
app.use(express.json({ limit: "1mb" }));
app.get("/healthz", (_req, res) => res.status(200).json({ ok: true, service: "padavan-build-manager-mcp" }));
app.post("/mcp", async (req, res) => {
  const supplied = (req.headers.authorization || "").replace(/^Bearer\\s+/i, "");
  if (!equalSecret(supplied, process.env.MCP_BEARER_TOKEN)) return res.status(401).json({ error: "Unauthorized" });
  const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
  const requestServer = new McpServer({ name: "padavan-build-manager", version: "0.1.0" });
  registerTools(requestServer);
  res.on("close", () => { void transport.close(); void requestServer.close(); });
  try {
    await requestServer.connect(transport);
    await transport.handleRequest(req, res, req.body);
  } catch (error) {
    if (!res.headersSent) res.status(500).json({ error: error.message || "MCP request failed" });
  }
});
app.listen(PORT, "0.0.0.0", () => {
  process.stdout.write("Padavan Build Manager MCP listening on 0.0.0.0:" + PORT + "/mcp\\n");
});
