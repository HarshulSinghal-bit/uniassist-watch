#!/usr/bin/env python3
"""Watch uni-assist for Winter 2027/28 Master's listings and push changes to ntfy.

Runs on GitHub Actions every 12 hours. No Claude usage.
It sends a phone notification only when something changes:
  - one of your programmes appears in the Winter 2027/28 catalogue, or
  - its status flips to "open for application".
State is kept in state.json (committed back by the workflow).
"""
import json
import os
import re
import sys
import urllib.request

INDEX_URL = "https://mya-backend.uni-assist.de/services/semesterangebot/searchindex"
SEMESTER = "Winter Semester 2027/2028"
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

# (label, university regex, programme regex). "." = any programme (used for VPD-style entries).
TARGETS = [
    ("TUM (VPD: Heilbronn / Informatics / DEA)", r"Technische Universität München", r"."),
    ("TU Berlin – Computer Science / VPD", r"Technische Universität Berlin", r"Informatik|Computer Science|VPD|Vorprüfung|all subjects"),
    ("TU Dresden – M.Sc. Computer Science", r"Technische Universität Dresden", r"^Computer Science$"),
    ("HPI / Univ. Potsdam – Computer Science", r"Universität Potsdam", r"Computer Science|Vorprüfung für ausgewählte Master"),
    ("Paderborn – M.Sc. Computer Science", r"Universität Paderborn", r"^Computer Science$"),
    ("OVGU Magdeburg – Data & Knowledge Engineering", r"Otto-von-Guericke", r"Data & Knowledge Engineering"),
    ("Leibniz Univ. Hannover – Computer Science", r"Leibniz Universität Hannover", r"."),  # any entry (Hannover uses a VPD-style listing)
    ("Kiel (CAU) – M.Sc. Computer Science", r"Christian-Albrechts-Universität zu Kiel", r"^Computer Science$"),
    ("FU Berlin – M.Sc. Data Science", r"Freie Universität Berlin", r"Data Science"),
    ("Würzburg – M.Sc. Artificial Intelligence / VPD", r"Julius-Maximilians-Universität Würzburg", r"Artificial Intelligence|Künstliche Intelligenz|VPD|Vorprüfung|all subjects"),
]


def fetch_index():
    req = urllib.request.Request(
        INDEX_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (uni-assist watcher; personal use)",
            "Accept": "application/json",
            "Origin": "https://my.uni-assist.de",
            "Referer": "https://my.uni-assist.de/",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def decode_rows(data):
    names = data["names"]
    schema = data["rowSchema"]
    rows = []
    for raw in data["rows"]:
        row = {}
        for key, val in zip(schema, raw):
            if key.endswith("Name") and isinstance(val, int):
                val = names[val]
            row[key] = val
        rows.append(row)
    return rows


def is_master(row):
    text = f"{row.get('abschlussgruppeName', '')} {row.get('abschlussName', '')}"
    return bool(re.search(r"Master|VPD|Vorprüfung", text + " " + str(row.get("studienfachName", "")), re.I))


def match_targets(rows):
    found = {}
    for label, uni_re, prog_re in TARGETS:
        hits = [
            r for r in rows
            if r.get("semesterName") == SEMESTER
            and re.search(uni_re, str(r.get("hochschuleName", "")))
            and re.search(prog_re, str(r.get("studienfachName", "")))
            and (prog_re == r"." or is_master(r))
        ]
        found[label] = [
            {
                "programme": f"{h.get('studienfachName')} ({h.get('abschlussName')})",
                "open": bool(h.get("bewerbungsfreigabe")),
            }
            for h in hits
        ]
    return found


def notify(title, body, priority="default"):
    print(f"[notify] {title}\n{body}")
    if not NTFY_TOPIC:
        print("NTFY_TOPIC not set; skipping push.")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=body.encode("utf-8"),
        headers={
            "Title": title.encode("utf-8"),
            "Priority": priority,
            "Tags": "mortar_board",
            "Click": "https://my.uni-assist.de/",
        },
        method="POST",
    )
    urllib.request.urlopen(req, timeout=30).read()


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def summarise(found):
    lines = []
    for label, items in found.items():
        if not items:
            lines.append(f"• {label}: not listed yet")
        else:
            status = ", ".join(
                f"{i['programme']} – {'OPEN' if i['open'] else 'listed, not open'}" for i in items
            )
            lines.append(f"• {label}: {status}")
    return "\n".join(lines)


def main():
    state = load_state()
    first_run = not state.get("found")

    try:
        data = fetch_index()
        rows = decode_rows(data)
    except Exception as e:  # network block, format change, etc.
        if not state.get("error"):
            notify("uni-assist watcher: check failed", f"Could not read the catalogue: {e}", "low")
        state["error"] = str(e)
        save_state(state)
        return 0

    found = match_targets(rows)
    old = state.get("found", {})
    changes = []
    for label, items in found.items():
        before = {i["programme"]: i["open"] for i in old.get(label, [])}
        for i in items:
            if i["programme"] not in before:
                changes.append(f"NEW: {label} → {i['programme']}" + (" (OPEN)" if i["open"] else " (listed, not open yet)"))
            elif i["open"] and not before[i["programme"]]:
                changes.append(f"NOW OPEN: {label} → {i['programme']}")

    if first_run:
        notify("uni-assist watcher is running", "Checking every 12 h for Winter 2027/28.\n" + summarise(found), "low")
    elif changes:
        notify("uni-assist: Winter 2027/28 update", "\n".join(changes), "high")
    else:
        print("No changes.\n" + summarise(found))

    state["found"] = found
    state.pop("error", None)
    save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
