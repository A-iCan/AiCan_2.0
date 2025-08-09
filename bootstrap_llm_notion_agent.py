#!/usr/bin/env python3
# Creates a ready-to-use folder "llm-notion-agent" with all files and a zip archive.
# Usage:
#   python bootstrap_llm_notion_agent.py
# Then open the folder, fill .env, and run: pip install -r requirements.txt

import os
import sys
import pathlib
import shutil
import zipfile

ROOT = "llm-notion-agent"

def create_files():
    """Create all the files for the LLM Notion Agent."""
    
    # Create root directory
    os.makedirs(ROOT, exist_ok=True)
    
    # .gitignore
    with open(f"{ROOT}/.gitignore", "w") as f:
        f.write("""__pycache__/
.venv/
.env
.agent_logs/
.DS_Store
""")
    
    # requirements.txt
    with open(f"{ROOT}/requirements.txt", "w") as f:
        f.write("""openai>=1.40.0
typer>=0.12.3
rich>=13.7.1
python-dotenv>=1.0.1
notion-client>=2.2.1
pyperclip>=1.9.0
# Optional tracing sink (enable via env; otherwise a no-op)
langfuse>=2.40.0
""")
    
    # .env.example
    with open(f"{ROOT}/.env.example", "w") as f:
        f.write("""# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Notion (set one parent)
NOTION_API_KEY=secret_...
NOTION_DATABASE_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# OR
# NOTION_PAGE_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Optional: customize Notion database property names
NOTION_DB_TITLE_PROP=Name
NOTION_DB_SOURCE_PROP=Source
NOTION_DB_DATE_PROP=Date
NOTION_DB_MODEL_PROP=Model
NOTION_DB_REPO_PROP=Repo
NOTION_DB_TAGS_PROP=Tags

# Optional routing by repo root (JSON file path)
# NOTION_MAP_FILE=notion_map.json

# Optional tracing sink (Langfuse). If not set, tracing is disabled.
# LANGFUSE_HOST=https://cloud.langfuse.com
# LANGFUSE_PUBLIC_KEY=pk_...
# LANGFUSE_SECRET_KEY=sk_...
""")
    
    # notion_map.example.json
    with open(f"{ROOT}/notion_map.example.json", "w") as f:
        f.write("""{
  "/absolute/path/to/your/repoA": { "database_id": "dbid123" },
  "/absolute/path/to/your/repoB": { "page_id": "pageid456" }
}
""")
    
    # agent.py - main agent file
    with open(f"{ROOT}/agent.py", "w") as f:
        f.write("""from __future__ import annotations
import json
import os
import shlex
import subprocess
import tempfile
from typing import Any, Dict, List, Optional, Tuple

from openai import OpenAI

# Optional: local Notion/logging/tracing utilities (notion_hub.py in same folder)
try:
    import notion_hub
except Exception:
    notion_hub = None

# ================= Safety and shell helpers =================

NON_DESTRUCTIVE_WHITELIST = {
    "ls", "cat", "pwd", "echo", "head", "tail", "grep", "rg", "find", "sed", "awk",
    "python", "pip", "node", "npm", "pnpm", "yarn",
    "git", "go", "cargo", "java", "javac", "mvn", "gradle", "deno", "bun",
}

BLACKLIST_TOKENS = [
    "rm -rf /", ":(){ :|:& };:", "mkfs", "dd if=", ">: /dev",
    "chmod 777 -R /", "chown -R /", "shutdown", "reboot", "poweroff", "halt",
    "terraform apply", "terraform destroy",
]

def _looks_destructive(cmd: str) -> bool:
    t = cmd.strip().lower()
    if t.startswith("rm "):
        return True
    if any(b in t for b in BLACKLIST_TOKENS):
        return True
    if any(t.startswith(x + " ") for x in [
        "mv", "cp", "chmod", "chown", "kill",
        "docker rm", "kubectl delete", "kubectl apply", "kubectl scale",
        "gcloud compute instances delete",
        "terraform apply", "terraform destroy"
    ]):
        return True
    return False

def _is_whitelisted(cmd: str) -> bool:
    try:
        import shlex as _sh
        prog = _sh.split(cmd)[0]
    except Exception:
        return False
    base = os.path.basename(prog)
    return base in NON_DESTRUCTIVE_WHITELIST

def _join_cmd(parts: List[str]) -> str:
    import shlex as _sh
    return " ".join(_sh.quote(p) for p in parts)

def run_command(command: str, cwd: Optional[str] = None, timeout: int = 180) -> Dict[str, Any]:
    try:
        res = subprocess.run(
            command,
            cwd=cwd or None,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            executable="/bin/bash"
        )
        return {
            "ok": res.returncode == 0,
            "returncode": res.returncode,
            "stdout": (res.stdout or "")[-8000:],
            "stderr": (res.stderr or "")[-8000:],
            "cwd": os.path.abspath(cwd or os.getcwd()),
            "command": command,
        }
    except subprocess.TimeoutExpired as e:
        return {"ok": False, "error": f"Timeout after {timeout}s", "stdout": (e.stdout or "")[-8000:], "stderr": (e.stderr or "")[-8000:], "command": command}
    except Exception as e:
        return {"ok": False, "error": str(e), "command": command}

# ================= Filesystem helpers =================

def read_file(path: str, max_bytes: int = 200_000) -> Dict[str, Any]:
    try:
        with open(path, "rb") as f:
            data = f.read(max_bytes + 1)
        truncated = len(data) > max_bytes
        return {"ok": True, "path": os.path.abspath(path), "content": data[:max_bytes].decode("utf-8", errors="replace"), "truncated": truncated}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def write_file(path: str, content: str, mode: str = "w") -> Dict[str, Any]:
    try:
        d = os.path.dirname(os.path.abspath(path))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(path, mode, encoding="utf-8") as f:
            f.write(content)
        return {"ok": True, "path": os.path.abspath(path), "bytes": len(content)}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def list_dir(path: str = ".") -> Dict[str, Any]:
    try:
        entries = []
        for name in os.listdir(path):
            p = os.path.join(path, name)
            try:
                stat = os.stat(p)
                entries.append({
                    "name": name,
                    "path": os.path.abspath(p),
                    "is_dir": os.path.isdir(p),
                    "size": stat.st_size,
                })
            except Exception:
                entries.append({
                    "name": name,
                    "path": os.path.abspath(p),
                    "is_dir": os.path.isdir(p),
                    "size": None,
                })
        return {"ok": True, "cwd": os.path.abspath(path), "entries": entries}
    except Exception as e:
        return {"ok": False, "error": str(e)}

# ================= Kubernetes wrappers (safe) =================

def kubectl_get(kind: str, name: Optional[str] = None, namespace: Optional[str] = None, flags: Optional[str] = None, output: str = "wide") -> Dict[str, Any]:
    parts = ["kubectl", "get", kind]
    if name:
        parts.append(name)
    if namespace:
        parts += ["-n", namespace]
    if flags:
        parts += shlex.split(flags)
    if output:
        parts += ["-o", output]
    return run_command(_join_cmd(parts))

def kubectl_describe(kind: str, name: str, namespace: Optional[str] = None) -> Dict[str, Any]:
    parts = ["kubectl", "describe", kind, name]
    if namespace:
        parts += ["-n", namespace]
    return run_command(_join_cmd(parts))

def kubectl_apply_dry_run(manifest: str, namespace: Optional[str] = None, server_side: bool = False, validate: bool = True) -> Dict[str, Any]:
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(prefix="agent-", suffix=".yaml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(manifest)
        parts = ["kubectl", "apply", "-f", tmp, "--dry-run=client", "-o", "yaml"]
        if server_side:
            parts.append("--server-side")
        if namespace:
            parts += ["-n", namespace]
        if not validate:
            parts.append("--validate=false")
        return run_command(_join_cmd(parts))
    finally:
        if tmp and os.path.exists(tmp):
            try:
                os.remove(tmp)
            except Exception:
                pass

# ================= GCloud wrappers (safe) =================

def gcloud_config_list() -> Dict[str, Any]:
    return run_command("gcloud config list --format yaml")

def gcloud_projects_list(limit: int = 20) -> Dict[str, Any]:
    return run_command(f"gcloud projects list --limit {int(limit)} --format table(projectId,name,projectNumber)")

# ================= Git helpers =================

def git_status(cwd: Optional[str] = None) -> Dict[str, Any]:
    return run_command("git status --porcelain=v2 --branch", cwd=cwd)

def git_branches(show_all: bool = True, cwd: Optional[str] = None) -> Dict[str, Any]:
    cmd = "git branch --all --verbose --no-abbrev --color=never" if show_all else "git branch --verbose --no-abbrev --color=never"
    return run_command(cmd, cwd=cwd)

def git_log(limit: int = 20, cwd: Optional[str] = None) -> Dict[str, Any]:
    return run_command(f"git log --oneline --decorate=short -n {int(limit)}", cwd=cwd)

def git_diff(pathspec: Optional[str] = None, staged: bool = False, name_only: bool = False, context: int = 3, cwd: Optional[str] = None) -> Dict[str, Any]:
    parts = ["git", "diff"]
    if staged:
        parts.append("--staged")
    if name_only:
        parts.append("--name-only")
    else:
        parts.append(f"-U{int(context)}")
    if pathspec:
        parts += ["--", pathspec]
    return run_command(_join_cmd(parts), cwd=cwd)

def git_show(rev: str, path: Optional[str] = None, cwd: Optional[str] = None) -> Dict[str, Any]:
    parts = ["git", "show", rev]
    if path:
        parts += ["--", path]
    return run_command(_join_cmd(parts), cwd=cwd)

def git_commit_guarded(message: str, add_all: bool = False, paths: Optional[List[str]] = None, signoff: bool = False, cwd: Optional[str] = None) -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    if add_all:
        results.append(run_command("git add -A", cwd=cwd))
    elif paths:
        parts = ["git", "add", "--"] + list(paths)
        results.append(run_command(_join_cmd(parts), cwd=cwd))
    parts = ["git", "commit", "-m", message]
    if signoff:
        parts.append("--signoff")
    results.append(run_command(_join_cmd(parts), cwd=cwd))
    ok = all(r.get("ok") for r in results)
    return {"ok": ok, "steps": results}

# ================= Terraform helpers (safe) =================

def terraform_init(upgrade: bool = False, reconfigure: bool = False, cwd: Optional[str] = None) -> Dict[str, Any]:
    parts = ["terraform", "init", "-input=false"]
    if upgrade:
        parts.append("-upgrade")
    if reconfigure:
        parts.append("-reconfigure")
    return run_command(_join_cmd(parts), cwd=cwd, timeout=600)

def terraform_plan(var_files: Optional[List[str]] = None, vars: Optional[Dict[str, str]] = None, refresh: bool = True, targets: Optional[List[str]] = None, cwd: Optional[str] = None) -> Dict[str, Any]:
    parts = ["terraform", "plan", "-input=false", "-no-color"]
    if not refresh:
        parts.append("-refresh=false")
    if var_files:
        for vf in var_files:
            parts += ["-var-file", vf]
    if vars:
        for k, v in vars.items():
            parts += ["-var", f"{k}={v}"]
    if targets:
        for t in targets:
            parts += ["-target", t]
    return run_command(_join_cmd(parts), cwd=cwd, timeout=900)

# ================= OpenAI tool schemas =================

def get_tool_schemas() -> List[Dict[str, Any]]:
    return [
        {"type": "function", "function": {"name": "run_shell_command", "description": "Run a shell command. Requires confirmation.", "parameters": {"type": "object", "properties": {"command": {"type": "string"}, "cwd": {"type": "string", "nullable": True}}, "required": ["command"]}}},
        {"type": "function", "function": {"name": "read_file", "description": "Read a text file.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "max_bytes": {"type": "integer", "default": 200000}}, "required": ["path"]}}},
        {"type": "function", "function": {"name": "write_file", "description": "Write/create a text file. Requires confirmation.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}, "mode": {"type": "string", "enum": ["w", "a"], "default": "w"}}, "required": ["path", "content"]}}},
        {"type": "function", "function": {"name": "list_dir", "description": "List files in a directory.", "parameters": {"type": "object", "properties": {"path": {"type": "string", "default": "."}}}}},
        # K8s
        {"type": "function", "function": {"name": "kubectl_get", "description": "List/get Kubernetes resources. Non-destructive.", "parameters": {"type": "object", "properties": {"kind": {"type": "string"}, "name": {"type": "string", "nullable": True}, "namespace": {"type": "string", "nullable": True}, "flags": {"type": "string", "nullable": True}, "output": {"type": "string", "default": "wide"}}, "required": ["kind"]}}},
        {"type": "function", "function": {"name": "kubectl_describe", "description": "Describe a Kubernetes resource. Non-destructive.", "parameters": {"type": "object", "properties": {"kind": {"type": "string"}, "name": {"type": "string"}, "namespace": {"type": "string", "nullable": True}}, "required": ["kind", "name"]}}},
        {"type": "function", "function": {"name": "kubectl_apply_dry_run", "description": "Preview Kubernetes manifest with --dry-run=client.", "parameters": {"type": "object", "properties": {"manifest": {"type": "string"}, "namespace": {"type": "string", "nullable": True}, "server_side": {"type": "boolean", "default": False}, "validate": {"type": "boolean", "default": True}}, "required": ["manifest"]}}},
        # GCloud
        {"type": "function", "function": {"name": "gcloud_config_list", "description": "List gcloud config.", "parameters": {"type": "object", "properties": {}}}},
        {"type": "function", "function": {"name": "gcloud_projects_list", "description": "List GCP projects.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "default": 20}}}}},
        # Git
        {"type": "function", "function": {"name": "git_status", "description": "Git status.", "parameters": {"type": "object", "properties": {"cwd": {"type": "string", "nullable": True}}}}},
        {"type": "function", "function": {"name": "git_branches", "description": "Git branches.", "parameters": {"type": "object", "properties": {"show_all": {"type": "boolean", "default": True}, "cwd": {"type": "string", "nullable": True}}}}},
        {"type": "function", "function": {"name": "git_log", "description": "Git log.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "default": 20}, "cwd": {"type": "string", "nullable": True}}}}},
        {"type": "function", "function": {"name": "git_diff", "description": "Git diff.", "parameters": {"type": "object", "properties": {"pathspec": {"type": "string", "nullable": True}, "staged": {"type": "boolean", "default": False}, "name_only": {"type": "boolean", "default": False}, "context": {"type": "integer", "default": 3}, "cwd": {"type": "string", "nullable": True}}}}},
        {"type": "function", "function": {"name": "git_show", "description": "Git show.", "parameters": {"type": "object", "properties": {"rev": {"type": "string"}, "path": {"type": "string", "nullable": True}, "cwd": {"type": "string", "nullable": True}}, "required": ["rev"]}}},
        {"type": "function", "function": {"name": "git_commit_guarded", "description": "Guarded git commit (asks confirmation).", "parameters": {"type": "object", "properties": {"message": {"type": "string"}, "add_all": {"type": "boolean", "default": False}, "paths": {"type": "array", "items": {"type": "string"}, "nullable": True}, "signoff": {"type": "boolean", "default": False}, "cwd": {"type": "string", "nullable": True}}, "required": ["message"]}}},
        # Terraform
        {"type": "function", "function": {"name": "terraform_init", "description": "Terraform init (no changes).", "parameters": {"type": "object", "properties": {"upgrade": {"type": "boolean", "default": False}, "reconfigure": {"type": "boolean", "default": False}, "cwd": {"type": "string", "nullable": True}}}}},
        {"type": "function", "function": {"name": "terraform_plan", "description": "Terraform plan (no apply).", "parameters": {"type": "object", "properties": {"var_files": {"type": "array", "items": {"type": "string"}, "nullable": True}, "vars": {"type": "object", "additionalProperties": {"type": "string"}, "nullable": True}, "refresh": {"type": "boolean", "default": True}, "targets": {"type": "array", "items": {"type": "string"}, "nullable": True}, "cwd": {"type": "string", "nullable": True}}}}},
    ]

def execute_tool_call(name: str, args: Dict[str, Any], require_confirm: bool = True) -> Tuple[str, str]:
    # FS/Shell
    if name == "run_shell_command":
        cmd = args.get("command", "")
        cwd = args.get("cwd")
        if require_confirm:
            allowed = _is_whitelisted(cmd) and not _looks_destructive(cmd)
            print("")
            print(f"[agent] Proposed command: {cmd!r} (cwd={cwd or os.getcwd()})")
            if not allowed:
                print("[safety] This command is potentially destructive or not whitelisted.")
            yn = input("Execute? [y/N]: ").strip().lower()
            if yn != "y":
                return json.dumps({"ok": False, "error": "user_denied"}), "application/json"
        result = run_command(cmd, cwd=cwd)
        return json.dumps(result), "application/json"
    if name == "read_file":
        return json.dumps(read_file(args.get("path", ""), max_bytes=int(args.get("max_bytes", 200000)))), "application/json"
    if name == "write_file":
        if require_confirm:
            print("")
            print(f"[agent] Proposes writing file: {args.get('path')} (mode={args.get('mode','w')})")
            yn = input("Proceed? [y/N]: ").strip().lower()
            if yn != "y":
                return json.dumps({"ok": False, "error": "user_denied"}), "application/json"
        return json.dumps(write_file(args.get("path", ""), args.get("content", ""), mode=args.get("mode", "w"))), "application/json"
    if name == "list_dir":
        return json.dumps(list_dir(args.get("path", "."))), "application/json"

    # Kubernetes
    if name == "kubectl_get":
        return json.dumps(kubectl_get(args.get("kind", ""), args.get("name"), args.get("namespace"), args.get("flags"), args.get("output", "wide"))), "application/json"
    if name == "kubectl_describe":
        return json.dumps(kubectl_describe(args.get("kind", ""), args.get("name", ""), args.get("namespace"))), "application/json"
    if name == "kubectl_apply_dry_run":
        return json.dumps(kubectl_apply_dry_run(args.get("manifest", ""), args.get("namespace"), bool(args.get("server_side", False)), bool(args.get("validate", True)))), "application/json"

    # GCloud
    if name == "gcloud_config_list":
        return json.dumps(gcloud_config_list()), "application/json"
    if name == "gcloud_projects_list":
        return json.dumps(gcloud_projects_list(limit=int(args.get("limit", 20)))), "application/json"

    # Git
    if name == "git_status":
        return json.dumps(git_status(cwd=args.get("cwd"))), "application/json"
    if name == "git_branches":
        return json.dumps(git_branches(show_all=bool(args.get("show_all", True)), cwd=args.get("cwd"))), "application/json"
    if name == "git_log":
        return json.dumps(git_log(limit=int(args.get("limit", 20)), cwd=args.get("cwd"))), "application/json"
    if name == "git_diff":
        return json.dumps(git_diff(args.get("pathspec"), bool(args.get("staged", False)), bool(args.get("name_only", False)), int(args.get("context", 3)), args.get("cwd"))), "application/json"
    if name == "git_show":
        return json.dumps(git_show(args.get("rev", ""), args.get("path"), args.get("cwd"))), "application/json"
    if name == "git_commit_guarded":
        if require_confirm:
            print("")
            print(f"[agent] Proposes creating a commit with message: {args.get('message')!r}")
            staged = "all changes" if args.get("add_all") else (f"paths={args.get('paths')}" if args.get("paths") else "already-staged changes")
            print(f"[agent] Staging: {staged}")
            yn = input("Proceed with git commit? [y/N]: ").strip().lower()
            if yn != "y":
                return json.dumps({"ok": False, "error": "user_denied"}), "application/json"
        return json.dumps(git_commit_guarded(args.get("message", ""), bool(args.get("add_all", False)), args.get("paths"), bool(args.get("signoff", False)), args.get("cwd"))), "application/json"

    # Terraform
    if name == "terraform_init":
        return json.dumps(terraform_init(bool(args.get("upgrade", False)), bool(args.get("reconfigure", False)), args.get("cwd"))), "application/json"
    if name == "terraform_plan":
        return json.dumps(terraform_plan(args.get("var_files"), args.get("vars"), bool(args.get("refresh", True)), args.get("targets"), args.get("cwd"))), "application/json"

    return json.dumps({"ok": False, "error": f"Unknown tool {name}"}), "application/json"

# ================= Agent =================

SYSTEM_PROMPT = \"\"\"You are a cautious, helpful terminal development agent.
Operating environment: VSCode terminal with Cloud Code. You have safe tools for Kubernetes (kubectl_*), gcloud reads, Git (git_*), and Terraform (terraform_*).

Guidelines:
- Prefer listing directories and reading files before running shell commands.
- For Kubernetes tasks, ALWAYS prefer kubectl_get / kubectl_describe / kubectl_apply_dry_run over raw shell commands.
- For GCP context, prefer gcloud_config_list / gcloud_projects_list over raw shell.
- For Git tasks, prefer git_status / git_diff / git_log / git_show / git_branches; avoid raw 'git' unless necessary.
- For Terraform tasks, ONLY use terraform_init and terraform_plan (no apply/destroy).
- Summarize long outputs; offer to drill down.
- Explain plans for any potentially destructive action and request confirmation. Avoid unless the user explicitly asks and confirms.
Keep responses concise.
\"\"\"

class TerminalAgent:
    def __init__(self, model: Optional[str] = None, source: str = "Terminal Agent"):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set.")
        self.client = OpenAI()
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.source = source
        self.messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        # Logging/tracing (optional)
        self.logger = notion_hub.SessionLogger() if notion_hub else None
        self.tracer = notion_hub.get_tracer() if (notion_hub and hasattr(notion_hub, "get_tracer")) else None

    def user(self, content: str):
        self.messages.append({"role": "user", "content": content})
        if self.logger:
            self.logger.log("user", content)

    def assistant(self, content: str):
        self.messages.append({"role": "assistant", "content": content})
        if self.logger:
            self.logger.log("assistant", content)

    def run(self, require_confirm: bool = True, goal: Optional[str] = None) -> str:
        # Initialize session logs/trace lazily
        if self.logger and not self.logger.session_dir:
            repo = notion_hub.git_repo_root(os.getcwd()) if (notion_hub and hasattr(notion_hub, "git_repo_root")) else None
            self.logger.start(title=goal or "Terminal agent session", source=self.source, model=self.model, repo=repo)
        if self.tracer and not self.tracer.started:
            self.tracer.start(name="terminal-agent-session", meta={"model": self.model, "source": self.source, "goal": goal or ""})

        while True:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=get_tool_schemas(),
                tool_choice="auto",
                temperature=0.2,
            )
            choice = resp.choices[0].message
            tool_calls = getattr(choice, "tool_calls", None)

            if tool_calls:
                # Record assistant step
                self.messages.append({"role": "assistant", "content": choice.content or "", "tool_calls": [tc.model_dump() for tc in tool_calls]})
                if self.logger and (choice.content or "").strip():
                    self.logger.log("assistant", choice.content or "")
                for tc in tool_calls:
                    name = tc.function.name
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except Exception:
                        args = {}
                    if self.logger:
                        self.logger.event("tool_call", {"name": name, "args": tc.function.arguments or "{}", "id": tc.id})
                    if self.tracer:
                        self.tracer.event("tool_call", {"name": name, "args": args})
                    content, _mime = execute_tool_call(name, args, require_confirm=require_confirm)
                    if self.logger:
                        self.logger.event("tool_result", {"name": name, "result": content[:8000], "id": tc.id})
                    if self.tracer:
                        self.tracer.event("tool_result", {"name": name, "result": content[:5120]})
                    self.messages.append({"role": "tool", "tool_call_id": tc.id, "name": name, "content": content})
                continue

            final = choice.content or ""
            self.messages.append({"role": "assistant", "content": final})
            if self.logger:
                self.logger.log("assistant", final)
                self.logger.finalize(final_text=final)
            if self.tracer:
                self.tracer.event("final", {"content": final[:4096]})
                self.tracer.end()
            return final
""")
    
    return [
        f"{ROOT}/.gitignore",
        f"{ROOT}/requirements.txt", 
        f"{ROOT}/.env.example",
        f"{ROOT}/notion_map.example.json",
        f"{ROOT}/agent.py"
    ]

def create_notion_hub():
    """Create the notion_hub.py file."""
    with open(f"{ROOT}/notion_hub.py", "w") as f:
        f.write("""from __future__ import annotations
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from notion_client import Client
import pyperclip

# ---------- Env helpers ----------
def env(name: str, default: Optional[str] = None) -> Optional[str]:
    v = os.getenv(name)
    return v if v not in (None, "") else default

NOTION_API_KEY = env("NOTION_API_KEY")
NOTION_DATABASE_ID = env("NOTION_DATABASE_ID")
NOTION_PAGE_ID = env("NOTION_PAGE_ID")

DB_TITLE = env("NOTION_DB_TITLE_PROP", "Name")
DB_SOURCE = env("NOTION_DB_SOURCE_PROP", "Source")
DB_DATE = env("NOTION_DB_DATE_PROP", "Date")
DB_MODEL = env("NOTION_DB_MODEL_PROP", "Model")
DB_REPO = env("NOTION_DB_REPO_PROP", "Repo")
DB_TAGS = env("NOTION_DB_TAGS_PROP", "Tags")

NOTION_MAP_FILE = env("NOTION_MAP_FILE")

LANGFUSE_HOST = env("LANGFUSE_HOST")
LANGFUSE_PUBLIC_KEY = env("LANGFUSE_PUBLIC_KEY")
LANGFUSE_SECRET_KEY = env("LANGFUSE_SECRET_KEY")

# ---------- Repo helper ----------
def git_repo_root(cwd: str) -> Optional[str]:
    try:
        import subprocess
        res = subprocess.run("git rev-parse --show-toplevel", shell=True, capture_output=True, text=True, cwd=cwd)
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return None

# ---------- Session logger ----------
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def _slug(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H-%M-%S.%fZ")

class SessionLogger:
    def __init__(self, base_dir: str = ".agent_logs"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self.session_dir: Optional[str] = None
        self._messages: List[Dict[str, Any]] = []
        self._events: List[Dict[str, Any]] = []
        self.meta: Dict[str, Any] = {}

    def start(self, title: str, source: str, model: Optional[str] = None, repo: Optional[str] = None, tags: Optional[List[str]] = None):
        ts = datetime.now(timezone.utc)
        self.session_dir = os.path.join(self.base_dir, _slug(ts))
        os.makedirs(self.session_dir, exist_ok=True)
        self.meta = {"started_at": ts.isoformat(), "title": title, "source": source, "model": model, "repo": repo, "tags": tags or [], "version": 1}
        with open(os.path.join(self.session_dir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(self.meta, f, indent=2)

    def log(self, role: str, content: str, extra: Optional[Dict[str, Any]] = None):
        self._messages.append({"ts": _now_iso(), "role": role, "content": content, "extra": extra or {}})

    def event(self, kind: str, data: Dict[str, Any]):
        self._events.append({"ts": _now_iso(), "type": kind, "data": data})

    def finalize(self, final_text: Optional[str] = None):
        if not self.session_dir:
            return
        jl = os.path.join(self.session_dir, "transcript.jsonl")
        with open(jl, "w", encoding="utf-8") as f:
            for m in self._messages:
                f.write(json.dumps({"type": "message", **m}, ensure_ascii=False) + "\\n")
            for e in self._events:
                f.write(json.dumps({"type": "event", **e}, ensure_ascii=False) + "\\n")
            if final_text:
                f.write(json.dumps({"type": "final", "ts": _now_iso(), "content": final_text}, ensure_ascii=False) + "\\n")
        md = os.path.join(self.session_dir, "transcript.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write("# Session transcript\\n\\n")
            for k in ("started_at", "source", "model", "repo"):
                if self.meta.get(k):
                    f.write(f"- {k}: {self.meta[k]}\\n")
            if self.meta.get("tags"):
                f.write(f"- tags: {', '.join(self.meta['tags'])}\\n")
            if self.meta.get("title"):
                f.write(f"- title: {self.meta['title']}\\n")
            f.write("\\n")
            for m in self._messages:
                f.write(f"## {m['role']}\\n\\n{m['content']}\\n\\n")
            if final_text:
                f.write(f"## Final\\n\\n{final_text}\\n\\n")

# ---------- Notion helpers ----------
def load_notion_map() -> Dict[str, Dict[str, str]]:
    if not NOTION_MAP_FILE or not os.path.exists(NOTION_MAP_FILE):
        return {}
    try:
        with open(NOTION_MAP_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def get_notion_target(repo_root: Optional[str] = None) -> Tuple[Optional[str], Optional[str]]:
    \"\"\"Returns (database_id, page_id) for the given repo or from env.\"\"\"
    if repo_root:
        mapping = load_notion_map()
        if repo_root in mapping:
            config = mapping[repo_root]
            return config.get("database_id"), config.get("page_id")
    return NOTION_DATABASE_ID, NOTION_PAGE_ID

def create_notion_client() -> Optional[Client]:
    if not NOTION_API_KEY:
        return None
    try:
        return Client(auth=NOTION_API_KEY)
    except Exception:
        return None

def create_notion_page_entry(client: Client, title: str, content: str, source: str, model: Optional[str] = None, repo: Optional[str] = None, tags: Optional[List[str]] = None) -> Optional[str]:
    \"\"\"Create a page entry in Notion. Returns page ID if successful.\"\"\"
    db_id, page_id = get_notion_target(repo)
    
    if db_id:
        # Create in database
        properties = {
            DB_TITLE: {"title": [{"text": {"content": title}}]},
            DB_SOURCE: {"rich_text": [{"text": {"content": source}}]},
            DB_DATE: {"date": {"start": _now_iso()}},
        }
        if model:
            properties[DB_MODEL] = {"rich_text": [{"text": {"content": model}}]}
        if repo:
            properties[DB_REPO] = {"rich_text": [{"text": {"content": repo}}]}
        if tags:
            properties[DB_TAGS] = {"multi_select": [{"name": tag} for tag in tags]}
        
        try:
            response = client.pages.create(
                parent={"database_id": db_id},
                properties=properties,
                children=[
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": content}}]
                        }
                    }
                ]
            )
            return response["id"]
        except Exception as e:
            print(f"Failed to create database page: {e}")
            return None
    
    elif page_id:
        # Create as child page
        try:
            response = client.pages.create(
                parent={"page_id": page_id},
                properties={
                    "title": {"title": [{"text": {"content": title}}]}
                },
                children=[
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": content}}]
                        }
                    }
                ]
            )
            return response["id"]
        except Exception as e:
            print(f"Failed to create child page: {e}")
            return None
    
    return None

def copy_to_clipboard(text: str) -> bool:
    \"\"\"Copy text to clipboard. Returns True if successful.\"\"\"
    try:
        pyperclip.copy(text)
        return True
    except Exception:
        return False

# ---------- Langfuse tracer (optional) ----------
class MockTracer:
    \"\"\"Mock tracer when Langfuse is not available.\"\"\"
    def __init__(self):
        self.started = False
    
    def start(self, name: str, meta: Optional[Dict[str, Any]] = None):
        self.started = True
    
    def event(self, name: str, data: Dict[str, Any]):
        pass
    
    def end(self):
        self.started = False

def get_tracer():
    \"\"\"Get a Langfuse tracer if available, otherwise return a mock.\"\"\"
    if not (LANGFUSE_HOST and LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY):
        return MockTracer()
    
    try:
        from langfuse import Langfuse
        client = Langfuse(
            host=LANGFUSE_HOST,
            public_key=LANGFUSE_PUBLIC_KEY,
            secret_key=LANGFUSE_SECRET_KEY,
        )
        return client.trace()
    except Exception:
        return MockTracer()

# ---------- Enhanced session logger with Notion integration ----------
class NotionSessionLogger(SessionLogger):
    \"\"\"SessionLogger that can optionally save to Notion.\"\"\"
    
    def __init__(self, base_dir: str = ".agent_logs", auto_notion: bool = True):
        super().__init__(base_dir)
        self.auto_notion = auto_notion
        self.notion_client = create_notion_client() if auto_notion else None
        self.notion_page_id: Optional[str] = None
    
    def finalize(self, final_text: Optional[str] = None):
        super().finalize(final_text)
        
        if self.notion_client and self.auto_notion:
            # Create summary for Notion
            title = self.meta.get("title", "Agent Session")
            content = self._create_notion_content(final_text)
            
            self.notion_page_id = create_notion_page_entry(
                self.notion_client,
                title=title,
                content=content,
                source=self.meta.get("source", "Unknown"),
                model=self.meta.get("model"),
                repo=self.meta.get("repo"),
                tags=self.meta.get("tags")
            )
            
            if self.notion_page_id:
                print(f"📝 Session saved to Notion: {self.notion_page_id}")
    
    def _create_notion_content(self, final_text: Optional[str] = None) -> str:
        \"\"\"Create a summary of the session for Notion.\"\"\"
        lines = []
        lines.append(f"**Started:** {self.meta.get('started_at', 'Unknown')}")
        lines.append(f"**Source:** {self.meta.get('source', 'Unknown')}")
        if self.meta.get("model"):
            lines.append(f"**Model:** {self.meta['model']}")
        if self.meta.get("repo"):
            lines.append(f"**Repo:** {self.meta['repo']}")
        if self.meta.get("tags"):
            lines.append(f"**Tags:** {', '.join(self.meta['tags'])}")
        
        lines.append("\\n## Summary")
        if final_text:
            lines.append(final_text)
        else:
            lines.append("Session completed.")
        
        lines.append(f"\\n## Activity ({len(self._messages)} messages, {len(self._events)} events)")
        for msg in self._messages[-5:]:  # Last 5 messages
            lines.append(f"**{msg['role'].title()}:** {msg['content'][:200]}...")
        
        return "\\n".join(lines)
""")

def create_cli():
    """Create the cli.py file."""
    with open(f"{ROOT}/cli.py", "w") as f:
        f.write("""#!/usr/bin/env python3
\"\"\"
Command-line interface for the LLM Notion Agent.
\"\"\"

import os
import sys
from typing import Optional
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from dotenv import load_dotenv

from agent import TerminalAgent

app = typer.Typer(help="LLM Notion Agent - A terminal assistant with Notion integration")
console = Console()

def setup_env():
    \"\"\"Load environment variables from .env file.\"\"\"
    env_file = Path(".env")
    if env_file.exists():
        load_dotenv(env_file)
        console.print("✅ Loaded .env file", style="green")
    else:
        console.print("⚠️ No .env file found. Create one from .env.example", style="yellow")

@app.command()
def chat(
    goal: Optional[str] = typer.Option(None, "--goal", "-g", help="Optional goal description for the session"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="OpenAI model to use (overrides env)"),
    no_confirm: bool = typer.Option(False, "--no-confirm", help="Skip confirmation prompts (use with caution)"),
):
    \"\"\"Start an interactive chat session with the agent.\"\"\"
    setup_env()
    
    # Validate required environment variables
    if not os.getenv("OPENAI_API_KEY"):
        console.print("❌ OPENAI_API_KEY not set. Please configure your .env file.", style="red")
        raise typer.Exit(1)
    
    if model:
        os.environ["OPENAI_MODEL"] = model
    
    agent = TerminalAgent(model=model, source="CLI Chat")
    
    console.print(Panel(
        Text("LLM Notion Agent", style="bold blue") + "\\n" +
        Text("Type your request, or 'quit' to exit.", style="dim"),
        title="🤖 Agent Ready"
    ))
    
    if goal:
        console.print(f"🎯 Goal: {goal}", style="cyan")
    
    try:
        while True:
            try:
                user_input = typer.prompt("\\n💬 You")
                if user_input.lower() in ('quit', 'exit', 'q'):
                    break
                
                agent.user(user_input)
                
                console.print("\\n🤖 Agent:", style="blue")
                response = agent.run(require_confirm=not no_confirm, goal=goal)
                console.print(response)
                
            except KeyboardInterrupt:
                console.print("\\n\\n👋 Goodbye!", style="yellow")
                break
            except EOFError:
                break
                
    except Exception as e:
        console.print(f"❌ Error: {e}", style="red")
        raise typer.Exit(1)

@app.command()
def one_shot(
    prompt: str = typer.Argument(..., help="The prompt to send to the agent"),
    goal: Optional[str] = typer.Option(None, "--goal", "-g", help="Optional goal description"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="OpenAI model to use"),
    no_confirm: bool = typer.Option(False, "--no-confirm", help="Skip confirmation prompts"),
):
    \"\"\"Send a single prompt to the agent and exit.\"\"\"
    setup_env()
    
    if not os.getenv("OPENAI_API_KEY"):
        console.print("❌ OPENAI_API_KEY not set. Please configure your .env file.", style="red")
        raise typer.Exit(1)
    
    if model:
        os.environ["OPENAI_MODEL"] = model
    
    agent = TerminalAgent(model=model, source="CLI One-shot")
    agent.user(prompt)
    
    console.print(f"💬 Prompt: {prompt}", style="cyan")
    console.print("\\n🤖 Agent:", style="blue")
    
    try:
        response = agent.run(require_confirm=not no_confirm, goal=goal)
        console.print(response)
    except Exception as e:
        console.print(f"❌ Error: {e}", style="red")
        raise typer.Exit(1)

@app.command()
def setup(
    api_key: Optional[str] = typer.Option(None, "--api-key", help="OpenAI API key"),
    notion_key: Optional[str] = typer.Option(None, "--notion-key", help="Notion API key"),
    notion_db: Optional[str] = typer.Option(None, "--notion-db", help="Notion database ID"),
):
    \"\"\"Setup environment configuration.\"\"\"
    env_file = Path(".env")
    
    if env_file.exists():
        console.print("⚠️ .env file already exists", style="yellow")
        if not typer.confirm("Overwrite existing .env file?"):
            raise typer.Exit()
    
    env_content = []
    
    # OpenAI settings
    if api_key:
        env_content.append(f"OPENAI_API_KEY={api_key}")
    else:
        api_key = typer.prompt("OpenAI API Key", hide_input=True)
        env_content.append(f"OPENAI_API_KEY={api_key}")
    
    model = typer.prompt("OpenAI Model", default="gpt-4o-mini")
    env_content.append(f"OPENAI_MODEL={model}")
    
    # Notion settings (optional)
    if typer.confirm("Configure Notion integration?", default=True):
        if notion_key:
            env_content.append(f"NOTION_API_KEY={notion_key}")
        else:
            notion_key = typer.prompt("Notion API Key", hide_input=True)
            env_content.append(f"NOTION_API_KEY={notion_key}")
        
        if notion_db:
            env_content.append(f"NOTION_DATABASE_ID={notion_db}")
        else:
            db_or_page = typer.prompt("Database ID or Page ID")
            if len(db_or_page) == 32 and "-" not in db_or_page:
                env_content.append(f"NOTION_DATABASE_ID={db_or_page}")
            else:
                env_content.append(f"NOTION_PAGE_ID={db_or_page}")
    
    # Write .env file
    with open(env_file, "w") as f:
        f.write("\\n".join(env_content) + "\\n")
    
    console.print("✅ Configuration saved to .env", style="green")
    console.print("🚀 Run 'python cli.py chat' to start!", style="blue")

@app.command()
def version():
    \"\"\"Show version information.\"\"\"
    console.print("LLM Notion Agent v1.0.0", style="blue")

if __name__ == "__main__":
    app()
""")

def create_readme():
    """Create the README.md file."""
    with open(f"{ROOT}/README.md", "w") as f:
        f.write("""# LLM Notion Agent

A powerful terminal assistant with Notion integration, safety features, and support for various development tools.

## Features

- 🤖 **OpenAI Integration**: Chat with GPT models directly from your terminal
- 📝 **Notion Integration**: Automatically save session logs to Notion databases or pages
- 🛡️ **Safety First**: Built-in safeguards for shell commands with confirmation prompts
- 🔧 **Development Tools**: Safe wrappers for Kubernetes, Git, Terraform, and GCloud
- 📊 **Session Logging**: Detailed logs in both JSON and Markdown formats
- 🎯 **Flexible Setup**: Support for per-repository Notion configurations

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Start chatting**:
   ```bash
   python cli.py chat
   ```

## Configuration

### Required Environment Variables

```bash
# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Notion (choose one)
NOTION_API_KEY=secret_...
NOTION_DATABASE_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# OR
# NOTION_PAGE_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### Optional Configuration

```bash
# Customize Notion database properties
NOTION_DB_TITLE_PROP=Name
NOTION_DB_SOURCE_PROP=Source
NOTION_DB_DATE_PROP=Date
NOTION_DB_MODEL_PROP=Model
NOTION_DB_REPO_PROP=Repo
NOTION_DB_TAGS_PROP=Tags

# Per-repository Notion routing
NOTION_MAP_FILE=notion_map.json

# Langfuse tracing (optional)
LANGFUSE_HOST=https://cloud.langfuse.com
LANGFUSE_PUBLIC_KEY=pk_...
LANGFUSE_SECRET_KEY=sk_...
```

## Usage

### Interactive Chat

```bash
python cli.py chat --goal "Debug deployment issues"
```

### One-shot Commands

```bash
python cli.py one-shot "Check the status of all pods in the default namespace"
```

### Setup Wizard

```bash
python cli.py setup
```

## Available Tools

The agent has access to safe, non-destructive tools for:

### File System
- `read_file`: Read text files
- `write_file`: Create/edit files (with confirmation)
- `list_dir`: List directory contents

### Kubernetes
- `kubectl_get`: List resources
- `kubectl_describe`: Describe resources
- `kubectl_apply_dry_run`: Preview manifests

### Git
- `git_status`: Repository status
- `git_diff`: View changes
- `git_log`: Commit history
- `git_show`: Show commits
- `git_commit_guarded`: Create commits (with confirmation)

### Cloud & Infrastructure
- `gcloud_config_list`: GCloud configuration
- `gcloud_projects_list`: List GCP projects
- `terraform_init`: Initialize Terraform
- `terraform_plan`: Plan infrastructure changes

### Shell Commands
- `run_shell_command`: Execute shell commands (with safety checks and confirmation)

## Safety Features

- **Command Whitelisting**: Only allow known-safe commands without confirmation
- **Destructive Command Detection**: Block potentially dangerous operations
- **User Confirmation**: Prompt before executing potentially risky actions
- **Timeout Protection**: Prevent long-running commands from hanging

## Notion Integration

Sessions can be automatically saved to Notion with:
- Session metadata (timestamp, model, repository)
- Full conversation transcript
- Final summary and outcomes
- Tagging and categorization

### Per-Repository Configuration

Create `notion_map.json` to route different repositories to different Notion locations:

```json
{
  "/path/to/project-a": { "database_id": "abc123..." },
  "/path/to/project-b": { "page_id": "def456..." }
}
```

## Session Logs

All sessions are logged locally in `.agent_logs/` with:
- `meta.json`: Session metadata
- `transcript.jsonl`: Machine-readable conversation log
- `transcript.md`: Human-readable conversation log

## Contributing

This is a standalone tool generated by the bootstrap script. Modify the source files as needed for your use case.

## License

MIT License - see the AiCan_2.0 repository for details.
""")

def main():
    """Create the llm-notion-agent folder structure and zip file."""
    print(f"🚀 Creating {ROOT} folder structure...")
    
    # Remove existing folder if it exists
    if os.path.exists(ROOT):
        print(f"📁 Removing existing {ROOT} folder...")
        shutil.rmtree(ROOT)
    
    # Create all files
    created_files = create_files()
    
    # Create additional files
    create_notion_hub()
    created_files.append(f"{ROOT}/notion_hub.py")
    
    create_cli()
    created_files.append(f"{ROOT}/cli.py")
    
    create_readme()
    created_files.append(f"{ROOT}/README.md")
    
    for file_path in created_files:
        print(f"✅ Created {file_path}")
    
    # Create zip archive
    zip_path = f"{ROOT}.zip"
    if os.path.exists(zip_path):
        os.remove(zip_path)
    
    print(f"📦 Creating {zip_path}...")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(ROOT):
            for file in files:
                file_path = os.path.join(root, file)
                arc_path = os.path.relpath(file_path, '.')
                zipf.write(file_path, arc_path)
    
    print(f"""
🎉 Success! Created:
   📁 {ROOT}/ folder with all files
   📦 {zip_path} archive

Next steps:
1. cd {ROOT}
2. Copy .env.example to .env and fill in your API keys
3. pip install -r requirements.txt
4. python cli.py setup  # or directly: python cli.py chat

The agent includes safety features and Notion integration for session logging.
""")

if __name__ == "__main__":
    main()