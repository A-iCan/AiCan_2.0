import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import OpenAI from "openai";
import { Tracer } from "./tracing/langfuse.js";
import { SessionLogger } from "./notionHub.js";

type ToolResult = { ok: boolean; [k: string]: any };

const NON_DESTRUCTIVE = new Set([
  "ls",
  "cat",
  "pwd",
  "echo",
  "head",
  "tail",
  "grep",
  "rg",
  "find",
  "sed",
  "awk",
  "python",
  "pip",
  "node",
  "npm",
  "pnpm",
  "yarn",
  "git",
  "go",
  "cargo",
  "java",
  "javac",
  "mvn",
  "gradle",
  "deno",
  "bun"
]);

const BLACKLIST_TOKENS = [
  "rm -rf /",
  ":(){ :|:& };:",
  "mkfs",
  "dd if=",
  ">: /dev",
  "chmod 777 -R /",
  "chown -R /",
  "shutdown",
  "reboot",
  "poweroff",
  "halt",
  "terraform apply",
  "terraform destroy"
];

function looksDestructive(cmd: string) {
  const t = cmd.trim().toLowerCase();
  if (t.startsWith("rm ")) return true;
  if (BLACKLIST_TOKENS.some((b) => t.includes(b))) return true;
  if (
    ["mv", "cp", "chmod", "chown", "kill", "docker rm", "kubectl delete", "kubectl apply", "kubectl scale", "gcloud compute instances delete", "terraform apply", "terraform destroy"].some(
      (p) => t.startsWith(p + " ")
    )
  )
    return true;
  return false;
}
function isWhitelisted(cmd: string) {
  try {
    const prog = cmd.split(/\s+/)[0]!;
    const base = path.basename(prog);
    return NON_DESTRUCTIVE.has(base);
  } catch {
    return false;
  }
}

function runCommand(command: string, cwd?: string, timeoutMs = 180000): Promise<ToolResult> {
  return new Promise((resolve) => {
    const child = spawn(command, { cwd, shell: "/bin/bash" });
    let stdout = "";
    let stderr = "";
    const timer = setTimeout(() => {
      try {
        child.kill("SIGKILL");
      } catch {}
      resolve({ ok: false, error: `Timeout after ${timeoutMs / 1000}s`, stdout, stderr, command });
    }, timeoutMs);
    child.stdout.on("data", (d) => (stdout += d.toString()));
    child.stderr.on("data", (d) => (stderr += d.toString()));
    child.on("close", (code) => {
      clearTimeout(timer);
      resolve({
        ok: code === 0,
        returncode: code,
        stdout: stdout.slice(-8000),
        stderr: stderr.slice(-8000),
        cwd: path.resolve(cwd || process.cwd()),
        command
      });
    });
    child.on("error", (err) => {
      clearTimeout(timer);
      resolve({ ok: false, error: String(err), command });
    });
  });
}

function readFileP(p: string, maxBytes = 200_000): ToolResult {
  try {
    const buf = fs.readFileSync(p);
    const truncated = buf.length > maxBytes;
    return { ok: true, path: path.resolve(p), content: buf.slice(0, maxBytes).toString("utf-8"), truncated };
  } catch (e: any) {
    return { ok: false, error: e?.message || String(e) };
  }
}
function writeFileP(p: string, content: string, mode: "w" | "a" = "w"): ToolResult {
  try {
    fs.mkdirSync(path.dirname(path.resolve(p)), { recursive: true });
    fs.writeFileSync(p, content, { encoding: "utf-8", flag: mode });
    return { ok: true, path: path.resolve(p), bytes: Buffer.byteLength(content, "utf-8") };
  } catch (e: any) {
    return { ok: false, error: e?.message || String(e) };
  }
}
function listDirP(p = "."): ToolResult {
  try {
    const entries = fs.readdirSync(p).map((name) => {
      const fp = path.join(p, name);
      let size: number | null = null;
      try {
        size = fs.statSync(fp).size;
      } catch {}
      return { name, path: path.resolve(fp), is_dir: fs.existsSync(fp) && fs.statSync(fp).isDirectory(), size };
    });
    return { ok: true, cwd: path.resolve(p), entries };
  } catch (e: any) {
    return { ok: false, error: e?.message || String(e) };
  }
}

// Safe wrappers (K8s, GCloud, Git, Terraform)
async function kubectl_get(args: any) {
  const parts = ["kubectl", "get", args.kind];
  if (args.name) parts.push(args.name);
  if (args.namespace) parts.push("-n", args.namespace);
  if (args.flags) parts.push(...String(args.flags).split(/\s+/));
  if (args.output) parts.push("-o", args.output);
  return runCommand(parts.map((s) => (/\s/.test(s) ? `'${s}'` : s)).join(" "));
}
async function kubectl_describe(args: any) {
  const parts = ["kubectl", "describe", args.kind, args.name];
  if (args.namespace) parts.push("-n", args.namespace);
  return runCommand(parts.join(" "));
}
async function kubectl_apply_dry_run(args: any) {
  const tmp = path.join(process.cwd(), `.agent-${Date.now()}.yaml`);
  try {
    fs.writeFileSync(tmp, args.manifest, "utf-8");
    const parts = ["kubectl", "apply", "-f", tmp, "--dry-run=client", "-o", "yaml"];
    if (args.server_side) parts.push("--server-side");
    if (args.namespace) parts.push("-n", args.namespace);
    if (args.validate === false) parts.push("--validate=false");
    return await runCommand(parts.join(" "));
  } finally {
    try {
      fs.unlinkSync(tmp);
    } catch {}
  }
}
async function gcloud_config_list() {
  return runCommand("gcloud config list --format yaml");
}
async function gcloud_projects_list(args: any) {
  return runCommand(`gcloud projects list --limit ${Number(args.limit || 20)} --format table(projectId,name,projectNumber)`);
}
async function git_status(args: any) {
  return runCommand("git status --porcelain=v2 --branch", args.cwd);
}
async function git_branches(args: any) {
  const cmd = args.show_all !== false ? "git branch --all --verbose --no-abbrev --color=never" : "git branch --verbose --no-abbrev --color=never";
  return runCommand(cmd, args.cwd);
}
async function git_log(args: any) {
  return runCommand(`git log --oneline --decorate=short -n ${Number(args.limit || 20)}`, args.cwd);
}
async function git_diff(args: any) {
  const parts = ["git", "diff"];
  if (args.staged) parts.push("--staged");
  if (args.name_only) parts.push("--name-only");
  else parts.push(`-U${Number(args.context || 3)}`);
  if (args.pathspec) parts.push("--", args.pathspec);
  return runCommand(parts.join(" "), args.cwd);
}
async function git_show(args: any) {
  const parts = ["git", "show", args.rev];
  if (args.path) parts.push("--", args.path);
  return runCommand(parts.join(" "), args.cwd);
}
async function git_commit_guarded(args: any) {
  const steps: any[] = [];
  if (args.add_all) steps.push(await runCommand("git add -A", args.cwd));
  else if (args.paths?.length) steps.push(await runCommand(`git add -- ${args.paths.map((p: string) => `'${p}'`).join(" ")}`, args.cwd));
  const commitCmd = ["git", "commit", "-m", JSON.stringify(args.message)];
  if (args.signoff) commitCmd.push("--signoff");
  steps.push(await runCommand(commitCmd.join(" "), args.cwd));
  const ok = steps.every((s) => s.ok);
  return { ok, steps };
}
async function terraform_init(args: any) {
  const parts = ["terraform", "init", "-input=false"];
  if (args.upgrade) parts.push("-upgrade");
  if (args.reconfigure) parts.push("-reconfigure");
  return runCommand(parts.join(" "), args.cwd);
}
async function terraform_plan(args: any) {
  const parts = ["terraform", "plan", "-input=false", "-no-color"];
  if (args.refresh === false) parts.push("-refresh=false");
  if (Array.isArray(args.var_files)) for (const vf of args.var_files) parts.push("-var-file", vf);
  if (args.vars && typeof args.vars === "object") for (const [k, v] of Object.entries(args.vars)) parts.push("-var", `${k}=${v}`);
  if (Array.isArray(args.targets)) for (const t of args.targets) parts.push("-target", t);
  return runCommand(parts.join(" "), args.cwd);
}

// Tool schema
export function toolSchemas() {
  return [
    { type: "function" as const, function: { name: "run_shell_command", description: "Run a shell command. Requires confirmation.", parameters: { type: "object", properties: { command: { type: "string" }, cwd: { type: "string", nullable: true } }, required: ["command"] } } },
    { type: "function" as const, function: { name: "read_file", description: "Read a text file.", parameters: { type: "object", properties: { path: { type: "string" }, max_bytes: { type: "integer", default: 200000 } }, required: ["path"] } } },
    { type: "function" as const, function: { name: "write_file", description: "Write/create a text file. Requires confirmation.", parameters: { type: "object", properties: { path: { type: "string" }, content: { type: "string" }, mode: { type: "string", enum: ["w", "a"], default: "w" } }, required: ["path", "content"] } } },
    { type: "function" as const, function: { name: "list_dir", description: "List files in a directory.", parameters: { type: "object", properties: { path: { type: "string", default: "." } } } } },

    { type: "function" as const, function: { name: "kubectl_get", description: "List/get Kubernetes resources. Non-destructive.", parameters: { type: "object", properties: { kind: { type: "string" }, name: { type: "string", nullable: true }, namespace: { type: "string", nullable: true }, flags: { type: "string", nullable: true }, output: { type: "string", default: "wide" } }, required: ["kind"] } } },
    { type: "function" as const, function: { name: "kubectl_describe", description: "Describe a Kubernetes resource. Non-destructive.", parameters: { type: "object", properties: { kind: { type: "string" }, name: { type: "string" }, namespace: { type: "string", nullable: true } }, required: ["kind", "name"] } } },
    { type: "function" as const, function: { name: "kubectl_apply_dry_run", description: "Preview Kubernetes manifest with --dry-run=client.", parameters: { type: "object", properties: { manifest: { type: "string" }, namespace: { type: "string", nullable: true }, server_side: { type: "boolean", default: false }, validate: { type: "boolean", default: true } }, required: ["manifest"] } } },

    { type: "function" as const, function: { name: "gcloud_config_list", description: "List gcloud config.", parameters: { type: "object", properties: {} } } },
    { type: "function" as const, function: { name: "gcloud_projects_list", description: "List GCP projects.", parameters: { type: "object", properties: { limit: { type: "integer", default: 20 } } } } },

    { type: "function" as const, function: { name: "git_status", description: "Git status.", parameters: { type: "object", properties: { cwd: { type: "string", nullable: true } } } } },
    { type: "function" as const, function: { name: "git_branches", description: "Git branches.", parameters: { type: "object", properties: { show_all: { type: "boolean", default: true }, cwd: { type: "string", nullable: true } } } } },
    { type: "function" as const, function: { name: "git_log", description: "Git log.", parameters: { type: "object", properties: { limit: { type: "integer", default: 20 }, cwd: { type: "string", nullable: true } } } } },
    { type: "function" as const, function: { name: "git_diff", description: "Git diff.", parameters: { type: "object", properties: { pathspec: { type: "string", nullable: true }, staged: { type: "boolean", default: false }, name_only: { type: "boolean", default: false }, context: { type: "integer", default: 3 }, cwd: { type: "string", nullable: true } } } } },
    { type: "function" as const, function: { name: "git_show", description: "Git show.", parameters: { type: "object", properties: { rev: { type: "string" }, path: { type: "string", nullable: true }, cwd: { type: "string", nullable: true } }, required: ["rev"] } } },
    { type: "function" as const, function: { name: "git_commit_guarded", description: "Guarded git commit (asks confirmation).", parameters: { type: "object", properties: { message: { type: "string" }, add_all: { type: "boolean", default: false }, paths: { type: "array", items: { type: "string" }, nullable: true }, signoff: { type: "boolean", default: false }, cwd: { type: "string", nullable: true } }, required: ["message"] } } },

    { type: "function" as const, function: { name: "terraform_init", description: "Terraform init (no changes).", parameters: { type: "object", properties: { upgrade: { type: "boolean", default: false }, reconfigure: { type: "boolean", default: false }, cwd: { type: "string", nullable: true } } } } },
    { type: "function" as const, function: { name: "terraform_plan", description: "Terraform plan (no apply).", parameters: { type: "object", properties: { var_files: { type: "array", items: { type: "string" }, nullable: true }, vars: { type: "object", additionalProperties: { type: "string" }, nullable: true }, refresh: { type: "boolean", default: true }, targets: { type: "array", items: { type: "string" }, nullable: true }, cwd: { type: "string", nullable: true } } } } }
  ];
}

export const SYSTEM_PROMPT = `You are a cautious, helpful terminal development agent.
Operating environment: VSCode terminal. You have safe tools for Kubernetes (kubectl_*), gcloud reads, Git (git_*), and Terraform (terraform_*).
Guidelines:
- Prefer listing directories and reading files before running shell commands.
- Prefer kubectl_get / kubectl_describe / kubectl_apply_dry_run for Kubernetes.
- Prefer gcloud_config_list / gcloud_projects_list for GCP context.
- Prefer git_* helpers; avoid raw git unless necessary.
- For Terraform, only terraform_init and terraform_plan (no apply/destroy).
- Summarize long outputs; offer to drill down.
- Explain any potentially destructive action and request confirmation. Avoid unless user explicitly asks and confirms.
Keep responses concise.
`;

export class TerminalAgent {
  client: OpenAI;
  model: string;
  source: string;
  messages: any[] = [];
  logger: SessionLogger | null;
  tracer: Tracer;

  constructor(opts?: { model?: string; source?: string }) {
    const apiKey = process.env.OPENAI_API_KEY;
    if (!apiKey) throw new Error("OPENAI_API_KEY not set");
    this.client = new OpenAI({ apiKey });
    this.model = opts?.model || process.env.OPENAI_MODEL || "gpt-4o-mini";
    this.source = opts?.source || "Terminal Agent (TS)";
    this.messages = [{ role: "system", content: SYSTEM_PROMPT }];
    this.logger = new SessionLogger();
    this.tracer = new Tracer();
  }

  user(content: string) {
    this.messages.push({ role: "user", content });
    this.logger?.log("user", content);
  }

  assistant(content: string) {
    this.messages.push({ role: "assistant", content });
    this.logger?.log("assistant", content);
  }

  private async executeToolCall(name: string, args: any, requireConfirm: boolean): Promise<string> {
    const start = Date.now();
    const span = await this.tracer.span(`tool:${name}`, { args });
    let result: ToolResult = { ok: false, error: "unknown tool" };

    const confirmWrite = async (prompt: string) => {
      if (!requireConfirm) return true;
      process.stdout.write(`${prompt} [y/N]: `);
      const answer = await new Promise<string>((res) => {
        process.stdin.once("data", (d) => res(d.toString().trim().toLowerCase()));
      });
      return answer === "y";
    };

    try {
      switch (name) {
        case "run_shell_command": {
          const cmd = String(args.command || "");
          const allowed = isWhitelisted(cmd) && !looksDestructive(cmd);
          if (!(await confirmWrite(`Execute proposed command: ${cmd}${allowed ? "" : " (NOT whitelisted or potentially destructive)"}?`))) {
            result = { ok: false, error: "user_denied" };
            break;
          }
          result = await runCommand(cmd, args.cwd);
          break;
        }
        case "read_file":
          result = readFileP(args.path, Number(args.max_bytes || 200000));
          break;
        case "write_file": {
          if (!(await confirmWrite(`Write file ${args.path} (mode=${args.mode || "w"})?`))) {
            result = { ok: false, error: "user_denied" };
            break;
          }
          result = writeFileP(args.path, args.content, args.mode || "w");
          break;
        }
        case "list_dir":
          result = listDirP(args.path || ".");
          break;

        case "kubectl_get":
          result = await kubectl_get(args);
          break;
        case "kubectl_describe":
          result = await kubectl_describe(args);
          break;
        case "kubectl_apply_dry_run":
          result = await kubectl_apply_dry_run(args);
          break;

        case "gcloud_config_list":
          result = await gcloud_config_list();
          break;
        case "gcloud_projects_list":
          result = await gcloud_projects_list(args);
          break;

        case "git_status":
          result = await git_status(args);
          break;
        case "git_branches":
          result = await git_branches(args);
          break;
        case "git_log":
          result = await git_log(args);
          break;
        case "git_diff":
          result = await git_diff(args);
          break;
        case "git_show":
          result = await git_show(args);
          break;
        case "git_commit_guarded": {
          if (!(await confirmWrite(`Create commit with message ${JSON.stringify(args.message)}?`))) {
            result = { ok: false, error: "user_denied" };
            break;
          }
          result = await git_commit_guarded(args);
          break;
        }

        case "terraform_init":
          result = await terraform_init(args);
          break;
        case "terraform_plan":
          result = await terraform_plan(args);
          break;

        default:
          result = { ok: false, error: `Unknown tool ${name}` };
      }
    } finally {
      const durMs = Date.now() - start;
      await this.tracer.event("tool_result", { name, ok: result.ok, ms: durMs, meta: { returncode: result.returncode } });
      if (span) await span.end({ output: { ok: result.ok }, level: result.ok ? "DEFAULT" : "ERROR" });
    }
    return JSON.stringify(result);
  }

  async run(opts?: { requireConfirm?: boolean; goal?: string; repo?: string | null }) {
    // Initialize logs and tracing
    const title = opts?.goal || "Terminal agent session";
    if (this.logger && !this.logger.sessionDir) this.logger.start(title, this.source, this.model, opts?.repo || null);
    if (!this.tracer.started) await this.tracer.start("terminal-agent-session", { model: this.model, source: this.source, goal: opts?.goal || "", repo: opts?.repo || null });

    while (true) {
      const resp = await this.client.chat.completions.create({
        model: this.model,
        temperature: 0.2,
        messages: this.messages,
        tools: toolSchemas(),
        tool_choice: "auto"
      });

      const choice: any = resp.choices[0].message;
      const toolCalls = choice.tool_calls;

      if (!toolCalls?.length) {
        this.assistant(choice.content || "(no response)");
        console.log(choice.content || "(no response)");
        break;
      }

      this.messages.push({ role: "assistant", content: choice.content || "", tool_calls: toolCalls });
      if (choice.content) this.logger?.log("assistant", choice.content);

      const toolResults = [];
      for (const tc of toolCalls) {
        const { id, function: fn } = tc;
        const name = fn.name;
        const args = fn.arguments ? JSON.parse(fn.arguments) : {};
        console.log(`\n🔧 Tool: ${name}(${JSON.stringify(args).slice(0, 100)}...)`);
        const result = await this.executeToolCall(name, args, opts?.requireConfirm !== false);
        toolResults.push({ tool_call_id: id, role: "tool", content: result });
        this.logger?.event("tool_call", { name, args, result: JSON.parse(result) });
      }

      this.messages.push(...toolResults);
    }

    const finalText = this.messages
      .filter((m) => m.role === "assistant" || m.role === "user")
      .map((m) => `${m.role}: ${m.content}`)
      .join("\n\n");

    this.logger?.finalize(finalText);
    await this.tracer.end();

    return { messages: this.messages, sessionDir: this.logger?.sessionDir, traceId: this.tracer.traceId };
  }
}
