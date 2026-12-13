"""API map (from FastAPI OpenAPI) + ER diagram (from SQLite) -> docs/PROJECT_MAP.md"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # add Flight/ to the import path
import glob
import sqlite3
from collections import defaultdict
from pathlib import Path

from backend.main import app  # change `app` if your FastAPI object has another name

spec = app.openapi()
groups = defaultdict(list)
for path, methods in spec["paths"].items():
    for method, op in methods.items():
        tag = (op.get("tags") or [path.strip("/").split("/")[0] or "root"])[0]
        needs_auth = "Yes" if op.get("security") or "bookings" in path or "admin" in path else "no"
        groups[tag].append(
            (
                method.upper(),
                path,
                op.get("operationId", "MISSING"),
                op.get("summary", ""),
                needs_auth,
            )
        )

out = ["# Project map", "", "## What the API can do", ""]
out += ["```mermaid", "flowchart LR", "  Client([Dashboard / Agent])"]
for i, (tag, ops) in enumerate(sorted(groups.items())):
    out.append(f'  Client --> G{i}["{tag} ({len(ops)} operations)"]')
out += ["```", ""]
for tag, ops in sorted(groups.items()):
    out += [
        f"### {tag}",
        "",
        "| Method | Path | operation_id | Summary | Auth? |",
        "|---|---|---|---|---|",
    ]
    out += [
        f"| {m} | `{p}` | `{o}` | {s} | {a} |" for m, p, o, s, a in sorted(ops, key=lambda x: x[1])
    ]
    out.append("")

dbs = glob.glob("backend/data/*.db") + glob.glob("backend/data/*.sqlite*")
if dbs:
    con = sqlite3.connect(dbs[0])
    tables = [
        r[0]
        for r in con.execute(
            "select name from sqlite_master where type='table' and name not like 'sqlite_%'"
        )
    ]
    out += [f"## Database (`{dbs[0]}`)", "", "```mermaid", "erDiagram"]
    for t in tables:
        out.append(f"  {t} {{")
        for _, name, typ, *_ in con.execute(f"pragma table_info({t})"):
            out.append(f"    {(typ or 'TEXT').split('(')[0] or 'TEXT'} {name}")
        out.append("  }")
    for t in tables:
        for fk in con.execute(f"pragma foreign_key_list({t})"):
            out.append(f'  {fk[2]} ||--o{{ {t} : "{fk[3]}"')
    out += ["```", ""]
else:
    out += ["## Database", "", "No .db file found in backend/data."]

Path("docs").mkdir(exist_ok=True)
Path("docs/PROJECT_MAP.md").write_text("\n".join(out), encoding="utf-8")
print("Wrote docs/PROJECT_MAP.md")
