#!/usr/bin/env bash
set -euo pipefail

# Prereqs:
# - gh (GitHub CLI) authenticated to GitHub.com
# - git installed
# - You have permission to create repos under your user

OWNER="teano-uTTu-9788"
PY_REPO="llm-notion-agent"
TS_REPO="ts-llm-notion-agent"
VISIBILITY="--private" # change to --public if you prefer

command -v gh >/dev/null 2>&1 || { echo "gh is required. Install GitHub CLI."; exit 1; }
command -v git >/dev/null 2>&1 || { echo "git is required."; exit 1; }

create_or_confirm_repo () {
  local repo="$1"
  if gh repo view "$OWNER/$repo" >/dev/null 2>&1; then
    echo "Repo $OWNER/$repo already exists."
  else
    echo "Creating repo $OWNER/$repo"
    gh repo create "$OWNER/$repo" $VISIBILITY --disable-wiki --disable-issues -y
  fi
}

write_file () {
  local path="$1"
  mkdir -p "$(dirname "$path")"
  cat >"$path"
}

bootstrap_python_repo () {
  local dir="$1"
  mkdir -p "$dir"
  pushd "$dir" >/dev/null

  write_file "requirements.txt" <<'EOF'
openai>=1.30.0
notion-client>=2.2.1
langfuse>=2.37.0
python-dotenv>=1.0.1
tenacity>=8.4.1
EOF

  mkdir -p src
  write_file "src/session_logger.py" <<'EOF'
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class SessionLogger:
    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.meta: Dict[str, Any] = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "trace_id": None,
        }
        self.messages: List[Dict[str, Any]] = []

    def set_trace_id(self, trace_id: Optional[str]):
        self.meta["trace_id"] = trace_id

    def log_message(self, role: str, content: str):
        self.messages.append(
            {"role": role, "content": content, "ts": datetime.now(timezone.utc).isoformat()}
        )

    def finalize(self):
        meta_path = self.run_dir / "meta.json"
        messages_path = self.run_dir / "messages.jsonl"
        with meta_path.open("w", encoding="utf-8") as f:
            json.dump(self.meta, f, indent=2)
        with messages_path.open("w", encoding="utf-8") as f:
            for m in self.messages:
                f.write(json.dumps(m) + "\n")
        return {"meta_path": str(meta_path), "messages_path": str(messages_path)}
EOF

  write_file "src/notion_saver.py" <<'EOF'
import os
from typing import Any, Dict, List, Optional
from notion_client import Client
from datetime import datetime, timezone


def make_rich_text(text: str):
    return [{"type": "text", "text": {"content": text[:2000]}}]


def build_trace_url(trace_id: Optional[str]) -> Optional[str]:
    if not trace_id:
        return None
    prefix = os.getenv("LANGFUSE_TRACE_URL_PREFIX", "").rstrip("/")
    if not prefix:
        return None
    return f"{prefix}/{trace_id}"


def save_session_to_notion(
    meta: Dict[str, Any],
    messages: List[Dict[str, Any]],
    *,
    title: str = "LLM Notion Agent Run",
):
    notion = Client(auth=os.environ["NOTION_API_KEY"])

    database_id = os.getenv("NOTION_DATABASE_ID")
    page_parent_id = os.getenv("NOTION_PAGE_ID")

    # Property names with sane defaults (override via env if your DB differs)
    PROP_TITLE = os.getenv("NOTION_DB_TITLE_PROP", "Name")
    PROP_SOURCE = os.getenv("NOTION_DB_SOURCE_PROP", "Source")
    PROP_DATE = os.getenv("NOTION_DB_DATE_PROP", "Date")
    PROP_MODEL = os.getenv("NOTION_DB_MODEL_PROP", "Model")
    PROP_REPO = os.getenv("NOTION_DB_REPO_PROP", "Repo")
    PROP_TAGS = os.getenv("NOTION_DB_TAGS_PROP", "Tags")
    PROP_TRACE_URL = os.getenv("NOTION_DB_TRACE_URL_PROP", "Trace URL")
    PROP_TRACE_ID = os.getenv("NOTION_DB_TRACE_ID_PROP", "Trace ID")

    trace_id = meta.get("trace_id")
    trace_url = build_trace_url(trace_id)

    model = meta.get("model") or "unknown"
    repo = meta.get("repo") or "A-iCan/AiCan_2.0"
    source = meta.get("source") or "llm-notion-agent"
    created_at = meta.get("created_at") or datetime.now(timezone.utc).isoformat()
    tags = meta.get("tags") or []

    properties: Dict[str, Any] = {
        PROP_TITLE: {"title": make_rich_text(title)},
        PROP_SOURCE: {"select": {"name": str(source)}},
        PROP_DATE: {"date": {"start": created_at}},
        PROP_MODEL: {"rich_text": make_rich_text(str(model))},
        PROP_REPO: {"rich_text": make_rich_text(str(repo))},
        PROP_TAGS: {"multi_select": [{"name": str(t)} for t in tags[:10]]},
    }
    if trace_url:
        properties[PROP_TRACE_URL] = {"url": trace_url}
    if trace_id:
        properties[PROP_TRACE_ID] = {"rich_text": make_rich_text(str(trace_id))}

    content_blocks = []
    if messages:
        samples = messages[-10:]
        children = []
        for m in samples:
            role = m.get("role", "unknown")
            text = str(m.get("content", ""))[:1900]
            children.append(
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": f"{role}: {text}"}}]},
                }
            )
        content_blocks.append(
            {
                "object": "block",
                "type": "toggle",
                "toggle": {
                    "rich_text": [{"type": "text", "text": {"content": "Recent Messages"}}],
                    "children": children,
                },
            }
        )

    if database_id:
        return notion.pages.create(
            parent={"database_id": database_id},
            properties=properties,
            children=content_blocks,
        )
    elif page_parent_id:
        return notion.pages.create(
            parent={"page_id": page_parent_id},
            properties=properties,
            children=content_blocks,
        )
    else:
        raise RuntimeError("Set NOTION_DATABASE_ID (recommended) or NOTION_PAGE_ID.")
EOF

  write_file "src/main.py" <<'EOF'
import os
import uuid
from pathlib import Path
from dotenv import load_dotenv
from session_logger import SessionLogger
from notion_saver import save_session_to_notion
from datetime import datetime, timezone

# OpenAI v1 client
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

# Langfuse Python SDK
try:
    from langfuse import Langfuse
except Exception:
    Langfuse = None


def start_trace() -> str | None:
    if Langfuse and os.getenv("LANGFUSE_SECRET_KEY") and os.getenv("LANGFUSE_PUBLIC_KEY"):
        lf = Langfuse(
            secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
            public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
            host=os.getenv("LANGFUSE_HOST", None),
        )
        trace = lf.trace(name="llm-notion-agent-session")
        return getattr(trace, "id", None)
    return str(uuid.uuid4())


def build_openai_response(prompt: str, model: str) -> str:
    if OpenAI is None:
        return "OpenAI client not installed."
    client = OpenAI()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return resp.choices[0].message.content


def main():
    load_dotenv()
    run_dir = Path(os.getenv("RUN_DIR", ".runs")) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    logger = SessionLogger(run_dir)

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    repo = os.getenv("REPO_SLUG", "teano-uTTu-9788/llm-notion-agent")
    tags = [t.strip() for t in os.getenv("TAGS", "python,notion,langfuse").split(",") if t.strip()]

    trace_id = start_trace()
    logger.set_trace_id(trace_id)
    logger.meta.update({"model": model, "repo": repo, "source": "llm-notion-agent", "tags": tags})

    user_prompt = os.getenv("PROMPT", "Summarize what this project does in one sentence.")
    logger.log_message("user", user_prompt)
    try:
        ai_reply = build_openai_response(user_prompt, model=model)
    except Exception as e:
        ai_reply = f"[OpenAI error] {e}"
    logger.log_message("assistant", ai_reply)

    logger.finalize()
    save_session_to_notion(logger.meta, logger.messages, title="LLM Notion Agent Session")
    print("Done. If configured, a Notion page was created with Trace URL and Trace ID.")


if __name__ == "__main__":
    main()
EOF

  write_file ".env.example" <<'EOF'
# OpenAI
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

# Notion
NOTION_API_KEY=
# Prefer database, else set NOTION_PAGE_ID
NOTION_DATABASE_ID=
NOTION_PAGE_ID=

# Notion property names (override if your DB differs)
NOTION_DB_TITLE_PROP=Name
NOTION_DB_SOURCE_PROP=Source
NOTION_DB_DATE_PROP=Date
NOTION_DB_MODEL_PROP=Model
NOTION_DB_REPO_PROP=Repo
NOTION_DB_TAGS_PROP=Tags
NOTION_DB_TRACE_URL_PROP=Trace URL
NOTION_DB_TRACE_ID_PROP=Trace ID

# Langfuse
LANGFUSE_HOST=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
# Used to build the UI link to a trace: <prefix>/<traceId>
LANGFUSE_TRACE_URL_PREFIX=

# Metadata
REPO_SLUG=teano-uTTu-9788/llm-notion-agent
TAGS=python,notion,langfuse
PROMPT=Summarize what this project does in one sentence.
EOF

  mkdir -p .github/workflows
  write_file ".github/workflows/ci.yml" <<'EOF'
name: Python CI
on:
  push:
    branches: [ "main" ]
  pull_request:
    branches: [ "main" ]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: python -m pip install -r requirements.txt
      - run: python -m compileall -q src
EOF

  write_file "README.md" <<'EOF'
# llm-notion-agent (Python)

Minimal agent that:
- Creates a Langfuse trace and persists its trace_id into session meta.
- Calls OpenAI for a single prompt.
- Writes a Notion page (database preferred) with properties including a backlink to the Langfuse trace (Trace URL) and the raw Trace ID.

## Setup

1) Create a Notion database with properties (or change names via env):
- Name (title)
- Source (select)
- Date (date)
- Model (rich_text)
- Repo (rich_text)
- Tags (multi_select)
- Trace URL (url)
- Trace ID (rich_text)

2) Copy `.env.example` to `.env` and fill values.

3) Install and run:
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.main
```

## Environment

See `.env.example`. If you don't have Langfuse yet, the script will generate a UUID for trace_id so the Notion page still gets populated. Set `LANGFUSE_TRACE_URL_PREFIX` like:
```
https://cloud.langfuse.com/project/<project-id>/traces
```

## CI

A lightweight workflow compiles Python files to catch syntax errors.
EOF

  if [ ! -d .git ]; then
    git init
    git checkout -b main
  fi
  git add .
  git commit -m "init: python agent with Langfuse → Notion backlinks"
  git remote remove origin >/dev/null 2>&1 || true
  git remote add origin "https://github.com/$OWNER/$PY_REPO.git"
  git push -u origin main
  popd >/dev/null
}

bootstrap_ts_repo () {
  local dir="$1"
  mkdir -p "$dir"
  pushd "$dir" >/dev/null

  write_file "package.json" <<'EOF'
{
  "name": "ts-llm-notion-agent",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "build": "tsc -p tsconfig.json",
    "start": "node --enable-source-maps dist/index.js",
    "dev": "tsx src/index.ts",
    "typecheck": "tsc -p tsconfig.json --noEmit"
  },
  "dependencies": {
    "@notionhq/client": "^2.2.14",
    "dotenv": "^16.4.5",
    "langfuse": "^3.0.0",
    "openai": "^4.53.0"
  },
  "devDependencies": {
    "tsx": "^4.16.2",
    "typescript": "^5.5.4"
  }
}
EOF

  write_file "tsconfig.json" <<'EOF'
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ES2022",
    "moduleResolution": "Node",
    "outDir": "dist",
    "rootDir": "src",
    "strict": true,
    "esModuleInterop": true,
    "resolveJsonModule": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
EOF

  mkdir -p src
  write_file "src/tracing.ts" <<'EOF'
import { randomUUID } from "node:crypto";

export function buildTraceUrl(traceId?: string | null): string | undefined {
  const prefix = (process.env.LANGFUSE_TRACE_URL_PREFIX || "").replace(/\/$/, "");
  if (!traceId || !prefix) return undefined;
  return `${prefix}/${traceId}`;
}

export async function startTrace(): Promise<string> {
  const hasKeys = !!process.env.LANGFUSE_PUBLIC_KEY && !!process.env.LANGFUSE_SECRET_KEY;
  try {
    if (hasKeys) {
      const { Langfuse } = await import("langfuse");
      const lf = new Langfuse({
        baseUrl: process.env.LANGFUSE_HOST,
        publicKey: process.env.LANGFUSE_PUBLIC_KEY!,
        secretKey: process.env.LANGFUSE_SECRET_KEY!
      });
      const trace = lf.trace({ name: "ts-llm-notion-agent-session" });
      return (trace as any).id ?? randomUUID();
    }
  } catch {
  }
  return randomUUID();
}
EOF

  write_file "src/notion.ts" <<'EOF'
import { Client } from "@notionhq/client";

type Msg = { role: string; content: string; ts?: string };

function rt(text: string) {
  return [{ type: "text", text: { content: text.slice(0, 2000) } }];
}

export function buildTraceUrl(traceId?: string | null): string | undefined {
  const prefix = (process.env.LANGFUSE_TRACE_URL_PREFIX || "").replace(/\/$/, "");
  if (!traceId || !prefix) return undefined;
  return `${prefix}/${traceId}`;
}

export async function saveSessionToNotion(meta: Record<string, any>, messages: Msg[]) {
  const notion = new Client({ auth: process.env.NOTION_API_KEY });

  const databaseId = process.env.NOTION_DATABASE_ID;
  const pageParentId = process.env.NOTION_PAGE_ID;

  const PROP_TITLE = process.env.NOTION_DB_TITLE_PROP || "Name";
  const PROP_SOURCE = process.env.NOTION_DB_SOURCE_PROP || "Source";
  const PROP_DATE = process.env.NOTION_DB_DATE_PROP || "Date";
  const PROP_MODEL = process.env.NOTION_DB_MODEL_PROP || "Model";
  const PROP_REPO = process.env.NOTION_DB_REPO_PROP || "Repo";
  const PROP_TAGS = process.env.NOTION_DB_TAGS_PROP || "Tags";
  const PROP_TRACE_URL = process.env.NOTION_DB_TRACE_URL_PROP || "Trace URL";
  const PROP_TRACE_ID = process.env.NOTION_DB_TRACE_ID_PROP || "Trace ID";

  const traceId = meta.trace_id as string | undefined;
  const traceUrl = buildTraceUrl(traceId);
  const model = meta.model || "unknown";
  const repo = meta.repo || "teano-uTTu-9788/ts-llm-notion-agent";
  const source = meta.source || "ts-llm-notion-agent";
  const createdAt = meta.created_at || new Date().toISOString();
  const tags: string[] = Array.isArray(meta.tags) ? meta.tags : [];

  const properties: any = {
    [PROP_TITLE]: { title: rt("TS LLM Notion Agent Session") },
    [PROP_SOURCE]: { select: { name: String(source) } },
    [PROP_DATE]: { date: { start: createdAt } },
    [PROP_MODEL]: { rich_text: rt(String(model)) },
    [PROP_REPO]: { rich_text: rt(String(repo)) },
    [PROP_TAGS]: { multi_select: tags.slice(0, 10).map((t) => ({ name: String(t) })) }
  };
  if (traceUrl) properties[PROP_TRACE_URL] = { url: traceUrl };
  if (traceId) properties[PROP_TRACE_ID] = { rich_text: rt(String(traceId)) };

  const children: any[] = [];
  if (messages?.length) {
    const samples = messages.slice(-10);
    const kids = samples.map((m) => ({
      object: "block",
      type: "paragraph",
      paragraph: { rich_text: [{ type: "text", text: { content: `${m.role}: ${String(m.content).slice(0, 1900)}` } }] }
    }));
    children.push({
      object: "block",
      type: "toggle",
      toggle: { rich_text: [{ type: "text", text: { content: "Recent Messages" } }], children: kids }
    });
  }

  if (databaseId) {
    return notion.pages.create({ parent: { database_id: databaseId }, properties, children });
  }
  if (pageParentId) {
    return notion.pages.create({ parent: { page_id: pageParentId }, properties, children });
  }
  throw new Error("Set NOTION_DATABASE_ID (recommended) or NOTION_PAGE_ID.");
}
EOF

  write_file "src/index.ts" <<'EOF'
import "dotenv/config";
import OpenAI from "openai";
import { saveSessionToNotion } from "./notion.js";
import { startTrace } from "./tracing.js";

type Msg = { role: "user" | "assistant" | "system"; content: string; ts?: string };

async function run() {
  const messages: Msg[] = [];
  const meta: Record<string, any> = {
    created_at: new Date().toISOString(),
    model: process.env.OPENAI_MODEL || "gpt-4o-mini",
    repo: process.env.REPO_SLUG || "teano-uTTu-9788/ts-llm-notion-agent",
    source: "ts-llm-notion-agent",
    tags: (process.env.TAGS || "typescript,notion,langfuse").split(",").map((t) => t.trim())
  };

  const traceId = await startTrace();
  meta.trace_id = traceId;

  const prompt = process.env.PROMPT || "Summarize what this project does in one sentence.";
  messages.push({ role: "user", content: prompt });

  let assistantReply = "[No OpenAI key configured]";
  try {
    const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
    const resp = await client.chat.completions.create({
      model: meta.model,
      messages: [{ role: "user", content: prompt }],
      temperature: 0.2
    });
    assistantReply = resp.choices[0]?.message?.content || "";
  } catch (e: any) {
    assistantReply = "[OpenAI error] " + (e?.message || String(e));
  }
  messages.push({ role: "assistant", content: assistantReply });

  await saveSessionToNotion(meta, messages);
  console.log("Done. If configured, a Notion page was created with Trace URL and Trace ID.");
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
EOF

  write_file ".env.example" <<'EOF'
# OpenAI
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

# Notion
NOTION_API_KEY=
# Prefer database, else set NOTION_PAGE_ID
NOTION_DATABASE_ID=
NOTION_PAGE_ID=

# Notion property names
NOTION_DB_TITLE_PROP=Name
NOTION_DB_SOURCE_PROP=Source
NOTION_DB_DATE_PROP=Date
NOTION_DB_MODEL_PROP=Model
NOTION_DB_REPO_PROP=Repo
NOTION_DB_TAGS_PROP=Tags
NOTION_DB_TRACE_URL_PROP=Trace URL
NOTION_DB_TRACE_ID_PROP=Trace ID

# Langfuse
LANGFUSE_HOST=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
# Used to build UI link to a trace: <prefix>/<traceId>
LANGFUSE_TRACE_URL_PREFIX=

# Metadata
REPO_SLUG=teano-uTTu-9788/ts-llm-notion-agent
TAGS=typescript,notion,langfuse
PROMPT=Summarize what this project does in one sentence.
EOF

  mkdir -p .github/workflows
  write_file ".github/workflows/ci.yml" <<'EOF'
name: Node CI
on:
  push:
    branches: [ "main" ]
  pull_request:
    branches: [ "main" ]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
          cache: "npm"
      - run: npm ci || npm i
      - run: npm run typecheck
      - run: npm run build
EOF

  write_file "README.md" <<'EOF'
# ts-llm-notion-agent (TypeScript)

Minimal agent that:
- Creates a Langfuse trace ID and stores it in session meta.
- Calls OpenAI for a single prompt.
- Writes a Notion page with a backlink to the Langfuse trace (Trace URL) and the raw Trace ID.

## Setup

1) Notion database with properties:
- Name (title)
- Source (select)
- Date (date)
- Model (rich_text)
- Repo (rich_text)
- Tags (multi_select)
- Trace URL (url)
- Trace ID (rich_text)

2) Copy `.env.example` to `.env` and fill values.

3) Install and run:
```bash
npm i
npm run dev
```

## CI

A lightweight workflow checks types and builds.
EOF

  if [ ! -d .git ]; then
    git init
    git checkout -b main
  fi
  git add .
  git commit -m "init: TS agent with Langfuse → Notion backlinks"
  git remote remove origin >/dev/null 2>&1 || true
  git remote add origin "https://github.com/$OWNER/$TS_REPO.git"
  git push -u origin main
  popd >/dev/null
}

# Create repos (if needed)
create_or_confirm_repo "$PY_REPO"
create_or_confirm_repo "$TS_REPO"

# Prepare local folders
bootstrap_python_repo "$PY_REPO"
bootstrap_ts_repo "$TS_REPO"

# Generate helper to set secrets via gh
mkdir -p scripts
write_file "scripts/set_secrets.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

OWNER="teano-uTTu-9788"
repos=("llm-notion-agent" "ts-llm-notion-agent")

# Required env vars to be exported before running (unset ones are skipped):
# OPENAI_API_KEY
# NOTION_API_KEY
# NOTION_DATABASE_ID or NOTION_PAGE_ID
# LANGFUSE_HOST (optional)
# LANGFUSE_PUBLIC_KEY (optional)
# LANGFUSE_SECRET_KEY (optional)
# LANGFUSE_TRACE_URL_PREFIX (optional)

for repo in "${repos[@]}"; do
  echo "Setting secrets for $OWNER/$repo"
  if [[ -n "${OPENAI_API_KEY:-}" ]]; then gh secret set -R "$OWNER/$repo" OPENAI_API_KEY -b"${OPENAI_API_KEY}"; fi
  if [[ -n "${NOTION_API_KEY:-}" ]]; then gh secret set -R "$OWNER/$repo" NOTION_API_KEY -b"${NOTION_API_KEY}"; fi
  if [[ -n "${NOTION_DATABASE_ID:-}" ]]; then gh secret set -R "$OWNER/$repo" NOTION_DATABASE_ID -b"${NOTION_DATABASE_ID}"; fi
  if [[ -n "${NOTION_PAGE_ID:-}" ]]; then gh secret set -R "$OWNER/$repo" NOTION_PAGE_ID -b"${NOTION_PAGE_ID}"; fi
  if [[ -n "${LANGFUSE_HOST:-}" ]]; then gh secret set -R "$OWNER/$repo" LANGFUSE_HOST -b"${LANGFUSE_HOST}"; fi
  if [[ -n "${LANGFUSE_PUBLIC_KEY:-}" ]]; then gh secret set -R "$OWNER/$repo" LANGFUSE_PUBLIC_KEY -b"${LANGFUSE_PUBLIC_KEY}"; fi
  if [[ -n "${LANGFUSE_SECRET_KEY:-}" ]]; then gh secret set -R "$OWNER/$repo" LANGFUSE_SECRET_KEY -b"${LANGFUSE_SECRET_KEY}"; fi
  if [[ -n "${LANGFUSE_TRACE_URL_PREFIX:-}" ]]; then gh secret set -R "$OWNER/$repo" LANGFUSE_TRACE_URL_PREFIX -b"${LANGFUSE_TRACE_URL_PREFIX}"; fi
done

echo "Done setting secrets."
EOF
chmod +x scripts/set_secrets.sh

echo
echo "Bootstrap complete."
echo "- Repos: https://github.com/$OWNER/$PY_REPO and https://github.com/$OWNER/$TS_REPO"
echo "- A helper to set secrets was created at scripts/set_secrets.sh"
echo
echo "Next:"
echo "1) Export your secrets, then run: bash scripts/set_secrets.sh"
echo "   Example:"
echo "     export OPENAI_API_KEY=...; export NOTION_API_KEY=..."
echo "     export NOTION_DATABASE_ID=...  # or NOTION_PAGE_ID=..."
echo "     export LANGFUSE_PUBLIC_KEY=...; export LANGFUSE_SECRET_KEY=..."
echo "     export LANGFUSE_TRACE_URL_PREFIX='https://cloud.langfuse.com/project/<project-id>/traces'"
echo "     bash scripts/set_secrets.sh"
echo "2) Optionally, clone each repo elsewhere and run:"
echo "   - Python:  python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && cp .env.example .env && python -m src.main"
echo "   - TypeScript: npm i && cp .env.example .env && npm run dev"