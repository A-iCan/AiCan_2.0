import json
import os
import sys

import requests

NT = os.environ.get("NOTION_TOKEN")
API = "https://api.notion.com/v1"
HDR = {
    "Authorization": f"Bearer {NT}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}


def create_db(parent_page_id, title, props):
    print(f"Attempting to create DB '{title}'...")
    data = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "title": [{"type": "text", "text": {"content": title}}],
        "properties": props,
    }
    try:
        r = requests.post(f"{API}/databases", headers=HDR, json=data, timeout=60)
        r.raise_for_status()
        print(f"Successfully created DB '{title}'. ID: {r.json()['id']}")
        return r.json()["id"]
    except Exception as e:
        print(f"Failed to create DB {title}: {e}")
        if hasattr(e, "response") and e.response:
            print(e.response.text)
        return ""


def ensure_db(env_var, title, props):
    dbid = os.environ.get(env_var, "")
    if dbid:
        return dbid
    parent = os.environ.get("NOTION_PARENT_PAGE_ID", "")
    if not parent:
        print(
            f"Skipping DB creation for {title} (Set NOTION_PARENT_PAGE_ID to enable)."
        )
        return ""
    return create_db(parent, title, props)


def ensure_subs_db():
    props = {
        "Name": {"title": {}},
        "Status": {
            "select": {
                "options": [
                    {"name": "active", "color": "green"},
                    {"name": "unknown", "color": "default"},
                ]
            }
        },
        "Plan": {"rich_text": {}},
        "Notes": {"rich_text": {}},
    }
    return ensure_db("NOTION_DB_SUBS", "AiCan Subscriptions", props)


def ensure_research_db():
    props = {
        "Title": {"title": {}},
        "Type": {
            "select": {
                "options": [
                    {"name": "news"},
                    {"name": "market_scan"},
                    {"name": "ux_ideation"},
                    {"name": "code_schema"},
                    {"name": "general_research"},
                    {"name": "flight_search_analysis"},
                    {"name": "arrival_optimization"},
                ]
            }
        },
        "Primary Provider": {"rich_text": {}},
        "Available": {"rich_text": {}},
        "Notes": {"rich_text": {}},
    }
    return ensure_db("NOTION_DB_RESEARCH", "AiCan Research Findings", props)


def ensure_benchmarks_db():
    # Structure for tracking benchmarks noted in the prompt
    props = {
        "Model": {"title": {}},
        "Suite": {
            "select": {
                "options": [{"name": "MMLU"}, {"name": "GPQA"}, {"name": "Code"}]
            }
        },
        "Date": {"date": {}},
        "Score": {"number": {}},
        "Source": {"url": {}},
    }
    return ensure_db("NOTION_DB_BENCHMARKS", "AiCan Model Benchmarks", props)


def ensure_flight_tasks_db():
    # Flight-specific task tracking
    props = {
        "Task": {"title": {}},
        "Status": {
            "select": {
                "options": [
                    {"name": "pending", "color": "default"},
                    {"name": "in_progress", "color": "yellow"},
                    {"name": "completed", "color": "green"},
                ]
            }
        },
        "Priority": {
            "select": {
                "options": [
                    {"name": "P0", "color": "red"},
                    {"name": "P1", "color": "orange"},
                    {"name": "P2", "color": "default"},
                ]
            }
        },
        "Model": {"rich_text": {}},
        "Results": {"rich_text": {}},
    }
    return ensure_db("NOTION_DB_FLIGHT_TASKS", "AiCan Flight Search Tasks", props)


def get_db_schema(dbid):
    try:
        r = requests.get(f"{API}/databases/{dbid}", headers=HDR, timeout=30)
        r.raise_for_status()
        return r.json().get("properties", {})
    except Exception as e:
        print(f"Failed to retrieve schema for DB {dbid}: {e}")
        return {}


def write_page(dbid, title, props_extra=None, children_text=None):
    if not dbid:
        return

    # Dynamically determine the title property key
    schema = get_db_schema(dbid)
    title_key = next((k for k, v in schema.items() if v.get("type") == "title"), None)
    if not title_key:
        print(f"Could not find title property for DB {dbid}.")
        return

    props = {title_key: {"title": [{"text": {"content": title}}]}}
    if props_extra:
        # Ensure keys exist in the schema before adding them
        for key, value in props_extra.items():
            if key in schema:
                props[key] = value
            else:
                print(f"Warning: Property '{key}' not found in schema, skipping.")

    children = []
    if children_text:
        children = [
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": children_text}}]
                },
            }
        ]
    try:
        r = requests.post(
            f"{API}/pages",
            headers=HDR,
            json={
                "parent": {"database_id": dbid},
                "properties": props,
                "children": children,
            },
            timeout=60,
        )
        r.raise_for_status()
        print(f"Wrote page '{title}' to DB {dbid[:8]}...")
    except Exception as e:
        print(f"Failed to write page '{title}': {e}")
        if hasattr(e, "response") and e.response:
            print(e.response.text)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ensure_all":
        dbs = {
            "subs_db": ensure_subs_db(),
            "research_db": ensure_research_db(),
            "benchmarks_db": ensure_benchmarks_db(),
            "flight_tasks_db": ensure_flight_tasks_db(),
        }
        print(json.dumps(dbs, indent=2))
    elif cmd == "write_subs":
        db = ensure_subs_db()
        if not db:
            sys.exit(1)
        items = json.loads(sys.argv[2])
        for it in items:
            props = {
                "Status": {"select": {"name": it["status"]}},
                "Plan": {"rich_text": [{"text": {"content": it.get("plan", "")}}]},
            }
            write_page(db, it["name"], props, it.get("notes", ""))
    elif cmd == "write_research":
        db = ensure_research_db()
        if not db:
            sys.exit(1)
        payload = json.loads(open("artifacts/research_result.json").read())
        ttype = payload["task"]["type"]
        prov = ", ".join(payload["meta"]["providers"])
        avail = ", ".join([k for k, v in payload["meta"]["availability"].items() if v])
        notes = payload["findings"][0].get("summary", "")
        props = {
            "Type": {"select": {"name": ttype}},
            "Primary Provider": {"rich_text": [{"text": {"content": prov}}]},
            "Available": {"rich_text": [{"text": {"content": avail}}]},
        }
        write_page(db, payload["task"].get("query", "(no-query)"), props, notes)
    elif cmd == "write_flight_task":
        db = ensure_flight_tasks_db()
        if not db:
            sys.exit(1)
        task_data = json.loads(sys.argv[2])
        props = {
            "Status": {"select": {"name": task_data.get("status", "pending")}},
            "Priority": {"select": {"name": task_data.get("priority", "P2")}},
            "Model": {"rich_text": [{"text": {"content": task_data.get("model", "")}}]},
            "Results": {
                "rich_text": [{"text": {"content": task_data.get("results", "")}}]
            },
        }
        write_page(
            db,
            task_data.get("task", "Flight Search Task"),
            props,
            task_data.get("notes", ""),
        )
