import fs from "node:fs";
import path from "node:path";
import { Client } from "@notionhq/client";

const DB_TITLE = process.env.NOTION_DB_TITLE_PROP || "Name";
const DB_SOURCE = process.env.NOTION_DB_SOURCE_PROP || "Source";
const DB_DATE = process.env.NOTION_DB_DATE_PROP || "Date";
const DB_MODEL = process.env.NOTION_DB_MODEL_PROP || "Model";
const DB_REPO = process.env.NOTION_DB_REPO_PROP || "Repo";
const DB_TAGS = process.env.NOTION_DB_TAGS_PROP || "Tags";
const DB_TRACE_URL = process.env.NOTION_DB_TRACE_URL_PROP || "Trace URL";
const DB_TRACE_ID = process.env.NOTION_DB_TRACE_ID_PROP || "Trace ID";

const NOTION_API_KEY = process.env.NOTION_API_KEY;
const NOTION_DATABASE_ID = process.env.NOTION_DATABASE_ID;
const NOTION_PAGE_ID = process.env.NOTION_PAGE_ID;
const NOTION_MAP_FILE = process.env.NOTION_MAP_FILE;

function nowIso() {
  return new Date().toISOString();
}
function slug(d = new Date()) {
  return d.toISOString().replace(/[:.]/g, "-");
}

export class SessionLogger {
  baseDir: string;
  sessionDir: string | null = null;
  messages: Array<{ ts: string; role: string; content: string; extra?: any }> = [];
  events: Array<{ ts: string; type: string; data: any }> = [];
  meta: any = {};

  constructor(baseDir = ".agent_logs") {
    this.baseDir = baseDir;
    fs.mkdirSync(this.baseDir, { recursive: true });
  }

  start(title: string, source: string, model?: string, repo?: string | null, tags?: string[]) {
    const ts = new Date();
    this.sessionDir = path.join(this.baseDir, slug(ts));
    fs.mkdirSync(this.sessionDir, { recursive: true });
    this.meta = { started_at: ts.toISOString(), title, source, model, repo, tags: tags || [], version: 1 };
    fs.writeFileSync(path.join(this.sessionDir, "meta.json"), JSON.stringify(this.meta, null, 2), "utf-8");
  }

  log(role: string, content: string, extra?: any) {
    this.messages.push({ ts: nowIso(), role, content, extra });
  }

  event(type: string, data: any) {
    this.events.push({ ts: nowIso(), type, data });
  }

  finalize(finalText?: string) {
    if (!this.sessionDir) return;
    const jl = path.join(this.sessionDir, "transcript.jsonl");
    const md = path.join(this.sessionDir, "transcript.md");
    const out: string[] = [];
    for (const m of this.messages) out.push(JSON.stringify({ type: "message", ...m }));
    for (const e of this.events) out.push(JSON.stringify({ ...e, type: "event" }));
    if (finalText) out.push(JSON.stringify({ type: "final", ts: nowIso(), content: finalText }));
    fs.writeFileSync(jl, out.join("\n") + "\n", "utf-8");

    const lines: string[] = ["# Session transcript", ""];
    for (const k of ["started_at", "source", "model", "repo"]) {
      if (this.meta[k]) lines.push(`- ${k}: ${this.meta[k]}`);
    }
    if (this.meta.tags?.length) lines.push(`- tags: ${this.meta.tags.join(", ")}`);
    if (this.meta.title) lines.push(`- title: ${this.meta.title}`);
    lines.push("");
    for (const m of this.messages) {
      lines.push(`## ${m.role}`, "", m.content, "");
    }
    if (finalText) lines.push("## Final", "", finalText, "");
    fs.writeFileSync(md, lines.join("\n"), "utf-8");

    fs.writeFileSync(path.join(this.baseDir, "last.txt"), this.sessionDir, "utf-8");
  }

  lastSessionDir(): string | null {
    const fp = path.join(this.baseDir, "last.txt");
    if (fs.existsSync(fp)) return fs.readFileSync(fp, "utf-8").trim() || null;
    return null;
  }
}

function routeParent(repoRoot?: string | null): { databaseId?: string; pageId?: string } {
  if (repoRoot && NOTION_MAP_FILE && fs.existsSync(NOTION_MAP_FILE)) {
    try {
      const mapping = JSON.parse(fs.readFileSync(NOTION_MAP_FILE, "utf-8"));
      const entry = mapping[repoRoot];
      if (entry) return { databaseId: entry.database_id, pageId: entry.page_id };
    } catch {}
  }
  if (NOTION_DATABASE_ID) return { databaseId: NOTION_DATABASE_ID };
  return { pageId: NOTION_PAGE_ID };
}

function dbProps(title: string, source: string, model?: string, repo?: string | null, tags?: string[], traceUrl?: string | null, traceId?: string | null) {
  const props: any = {
    [DB_TITLE]: { title: [{ text: { content: title } }] },
    [DB_SOURCE]: { select: { name: source } },
    [DB_DATE]: { date: { start: nowIso() } }
  };
  if (model) props[DB_MODEL] = { rich_text: [{ text: { content: model } }] };
  if (repo) props[DB_REPO] = { rich_text: [{ text: { content: repo } }] };
  if (tags?.length) props[DB_TAGS] = { multi_select: tags.map((t) => ({ name: t })) };
  if (traceUrl) props[DB_TRACE_URL] = { url: traceUrl };
  if (traceId) props[DB_TRACE_ID] = { rich_text: [{ text: { content: traceId } }] };
  return props;
}

function chunk(text: string, maxLen = 1800): string[] {
  const chunks: string[] = [];
  let buf = "";
  for (const line of text.split(/\r?\n/)) {
    const add = line + "\n";
    if (buf.length + add.length > maxLen) {
      chunks.push(buf);
      buf = "";
    }
    buf += add;
  }
  if (buf) chunks.push(buf);
  return chunks;
}

export async function saveTextToNotion(opts: {
  text: string;
  source: string;
  title?: string;
  repoRoot?: string | null;
  model?: string;
  tags?: string[];
  traceUrl?: string | null;
  traceId?: string | null;
}) {
  if (!NOTION_API_KEY) return { ok: false, error: "NOTION_API_KEY not set" };
  const notion = new Client({ auth: NOTION_API_KEY });
  const { databaseId, pageId } = routeParent(opts.repoRoot);
  if (!databaseId && !pageId) return { ok: false, error: "No Notion parent configured" };

  const title = opts.title || `${opts.source} — ${nowIso()}`;
  const chunks = chunk(opts.text);

  if (databaseId) {
    const page = await notion.pages.create({
      parent: { database_id: databaseId },
      properties: dbProps(title, opts.source, opts.model, opts.repoRoot || undefined, opts.tags, opts.traceUrl || undefined, opts.traceId || undefined)
    });
    await notion.blocks.children.append({
      block_id: page.id,
      children: [
        {
          object: "block",
          type: "callout",
          callout: { icon: { emoji: "💬" }, rich_text: [{ type: "text", text: { content: `Imported from ${opts.source}` } }] }
        }
      ]
    });
    for (let i = 0; i < chunks.length; i += 50) {
      await notion.blocks.children.append({
        block_id: page.id,
        children: chunks.slice(i, i + 50).map((c) => ({
          object: "block",
          type: "paragraph",
          paragraph: { rich_text: [{ type: "text", text: { content: c } }] }
        }))
      });
    }
    return { ok: true, page_id: page.id, title };
  } else {
    const page = await notion.pages.create({
      parent: { page_id: pageId! },
      properties: { title: { title: [{ text: { content: title } }] } },
      children: [
        {
          object: "block",
          type: "callout",
          callout: { icon: { emoji: "💬" }, rich_text: [{ type: "text", text: { content: `Imported from ${opts.source}` } }] }
        }
      ]
    });
    for (let i = 0; i < chunks.length; i += 50) {
      await notion.blocks.children.append({
        block_id: page.id,
        children: chunks.slice(i, i + 50).map((c) => ({
          object: "block",
          type: "paragraph",
          paragraph: { rich_text: [{ type: "text", text: { content: c } }] }
        }))
      });
    }
    return { ok: true, page_id: page.id, title };
  }
}
