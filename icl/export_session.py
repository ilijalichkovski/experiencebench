"""Export an OpenCode session (the ICL agent trajectory) to a readable Markdown transcript.

OpenCode 1.4.3 stores sessions in a SQLite DB (~/.local/share/opencode/opencode.db): `message` rows
(role + model) and `part` rows (text / tool / reasoning / step-*). This dumps one session, segmented
by task (a user part containing "--- TASK ---"), with full assistant text + per-tool input/output.

Usage:
  python icl/export_session.py                       # list ICL sessions (dir LIKE %icl%)
  python icl/export_session.py <session_id> [out.md]  # export one session
"""
from __future__ import annotations
import json, os, sqlite3, sys
from collections import defaultdict

DB = os.path.expanduser("~/.local/share/opencode/opencode.db")


def _list() -> None:
    c = sqlite3.connect(DB)
    rows = c.execute(
        "SELECT id, datetime(time_created/1000,'unixepoch') t, directory, substr(title,1,40), "
        "(SELECT count(*) FROM message m WHERE m.session_id=s.id) "
        "FROM session s WHERE directory LIKE '%icl%' ORDER BY time_created").fetchall()
    for r in rows:
        print(f"{r[0]}  {r[1]}  msgs={r[4]:<3}  {r[2]}  | {r[3]}")
    if not rows:
        print("no icl-workspace sessions found; pass a session id explicitly")


def _export(sid: str, out: str) -> None:
    c = sqlite3.connect(DB)
    msgs = c.execute("SELECT id,data FROM message WHERE session_id=? ORDER BY time_created", (sid,)).fetchall()
    parts = c.execute("SELECT message_id,data FROM part WHERE session_id=? ORDER BY time_created", (sid,)).fetchall()
    pm = defaultdict(list)
    for mid, d in parts:
        pm[mid].append(json.loads(d))
    L, task_n = [], 0
    for mid, md in msgs:
        m = json.loads(md); role = m.get("role")
        for p in pm.get(mid, []):
            t = p.get("type")
            if t == "text":
                txt = (p.get("text") or "").strip()
                if not txt:
                    continue
                if "--- TASK ---" in txt:
                    task_n += 1
                    L.append(f"\n\n{'='*80}\n# TASK {task_n}\n{'='*80}\n\n**[user prompt]**\n\n{txt}\n")
                else:
                    L.append(f"\n**[{role}]** {txt}\n")
            elif t == "tool":
                st = p.get("state", {}) if isinstance(p.get("state"), dict) else {}
                inp = st.get("input", {}); out_s = st.get("output", "")
                L.append(f"\n- 🔧 **{p.get('tool')}**(`{json.dumps(inp)[:200]}`)\n"
                         f"  ```\n  {str(out_s)[:800]}\n  ```")
    open(out, "w").write("".join(L))
    print(f"wrote {out}  ({task_n} tasks, {len(msgs)} messages, {len(parts)} parts)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        _list()
    else:
        _export(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f"/tmp/{sys.argv[1]}.md")
