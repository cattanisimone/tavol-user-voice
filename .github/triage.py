"""Public repository only. Never run, log or echo issue content."""
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

REPO = "cattanisimone/tavol-user-voice"
AREA = {
    "Connections and credentials": "area: connections",
    "Explorer and favorites": "area: explorer",
    "SQL editor and execution": "area: editor",
    "Results, filters and export": "area: results",
    "Spaces, tabs and files": "area: workspace",
    "Appearance and accessibility": "area: interface",
    "Install and updates": "area: installation",
    "Other": "area: other",
}
ENGINE = {name: "engine: " + name.lower() for name in ("Redshift", "PostgreSQL", "MySQL", "SQLite", "Other")}
STATUS = {
    "status: new": ("DCE7F8", "Waiting for a first review"),
    "status: needs info": ("FFE3A5", "Waiting for an example or clarification"),
    "status: under review": ("C9E6FF", "Investigating the need or reproducing the problem"),
    "status: planned": ("DCCFFF", "Accepted for future work without a promised date"),
    "status: in progress": ("1565C0", "Work has started"),
    "status: shipped": ("167447", "Available in a build identified in the thread"),
    "status: declined": ("E8DADB", "Not planned, with an explanation in the thread"),
    "status: closed": ("E1E5EA", "Answered, duplicate, withdrawn or otherwise resolved"),
}
FINAL = {"status: shipped", "status: declined", "status: closed"}
LABELS = {
    "idea": ("6338AB", "A new capability or improvement"),
    "feedback": ("0B7165", "An experience, friction point or observation"),
    "bug": ("BF2844", "Something did not work as expected"),
    "duplicate": ("CFD3D7", "See the linked original and add your vote there"),
    **STATUS,
    **{label: ("D4F1EA", title) for title, label in AREA.items()},
    **{label: ("FAE4CA", title + " database engine") for title, label in ENGINE.items()},
}


def api(path, method="GET", data=None):
    req = Request("https://api.github.com/repos/" + REPO + path, method=method,
                  data=json.dumps(data).encode() if data is not None else None,
                  headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                           "Accept": "application/vnd.github+json", "Content-Type": "application/json"})
    with urlopen(req, timeout=20) as res:
        return json.loads(res.read() or "null")


def setup():
    existing = {row["name"]: row for row in api("/labels?per_page=100")}
    for label, (color, description) in LABELS.items():
        fields = {"color": color, "description": description}
        if label not in existing:
            api("/labels", "POST", {"name": label, **fields})
        elif any(existing[label].get(k) != v for k, v in fields.items()):
            api("/labels/" + quote(label, safe=""), "PATCH", fields)


def form_labels(body):
    # Only route to a fixed, non-privileged area/engine on first submission.
    labels = set()
    parts = (body or "").replace("\r", "").split("\n### ")
    for key, mapping in (("Area", AREA), ("Database engine", ENGINE)):
        for part in reversed(parts):
            heading, _, answer = part.partition("\n")
            if heading == key:
                if answer.strip() in mapping:
                    labels.add(mapping[answer.strip()])
                break
    return labels


def triage(event):
    path = "/issues/" + str(int(event["issue"]["number"]))
    issue = api(path)
    current = {row["name"] for row in issue["labels"]}
    statuses = current.intersection(STATUS)
    action = event["action"]
    chosen = event.get("label", {}).get("name") if action == "labeled" else None
    closed = issue["state"] == "closed"
    if action == "reopened" and not closed:
        target = "status: under review"
    elif chosen in statuses and (not closed or chosen in FINAL):
        target = chosen
    elif closed:
        target = next((s for s in STATUS if s in statuses and s in FINAL), "status: closed")
    else:
        target = next((s for s in STATUS if s in statuses), "status: new")

    wanted = {target}
    if action == "opened":
        wanted.update(form_labels(issue.get("body")))
    if wanted - current:
        api(path + "/labels", "POST", {"labels": sorted(wanted - current)})
    for old in statuses - {target}:
        api(path + "/labels/" + quote(old, safe=""), "DELETE")


def summary():
    # Keep the dashboard out of git history and restrict workflow writes to Issues.
    counts = dict.fromkeys(LABELS, 0)
    lanes = {label: [] for label in STATUS}
    total = votes = 0
    page = 1
    while True:
        rows = api(f"/issues?state=open&per_page=100&page={page}")
        for issue in rows:
            if "pull_request" in issue:
                continue
            total += 1
            support = int(issue.get("reactions", {}).get("+1", 0))
            votes += support
            for status in lanes.keys() & {label["name"] for label in issue["labels"]}:
                lanes[status].append((support, int(issue["number"])))
            for label in issue["labels"]:
                if label["name"] in counts:
                    counts[label["name"]] += 1
        if len(rows) < 100:
            break
        page += 1
    root = "https://github.com/" + REPO
    def queue(name, title):
        q = quote(f'is:issue is:open label:"{name}" sort:reactions-+1-desc', safe="")
        return f"[{title}]({root}/issues?q={q})"

    def card(support, number):
        return f"[#{number}]({root}/issues/{number}) · {support} 👍"

    lines = ["# Tavol · Feedback", f"**{total} open** · {votes} 👍 on opening posts · [Dashboard]({root}/blob/main/DASHBOARD.md)",
             "", "## Open work", "", "Up to five threads per status, ordered by votes. Select a heading to see all.", ""]
    active = [name for name in STATUS if name not in FINAL]
    lines.append("| " + " | ".join(queue(name, name[8:].capitalize() + f" ({counts[name]})") for name in active) + " |")
    lines.append("|" + " --- |" * len(active))
    for lane in lanes.values():
        lane.sort(key=lambda row: (-row[0], row[1]))
    for i in range(min(5, max(1, max(len(lanes[name]) for name in active)))):
        lines.append("| " + " | ".join(card(*lanes[name][i]) if i < len(lanes[name]) else "—" for name in active) + " |")

    lines.extend(["", "## Recently updated closed threads", ""])
    recent = api("/issues?state=closed&sort=updated&direction=desc&per_page=30")
    for name in STATUS:
        if name in FINAL:
            q = quote(f'is:issue is:closed label:"{name}" sort:updated-desc', safe="")
            cards = [card(int(row.get("reactions", {}).get("+1", 0)), int(row["number"]))
                     for row in recent if "pull_request" not in row and name in {l["name"] for l in row["labels"]}]
            lines.append(f"- [{name[8:].capitalize()}]({root}/issues?q={q})" + (" " + "  /  ".join(cards[:5]) if cards else ""))

    lines.extend(["", "## Open reports", "", "| Queue | Issues |", "| --- | ---: |"])
    for name, count in counts.items():
        if name in {"idea", "feedback", "bug"} or (count and name not in active):
            lines.append(f"| {queue(name, name)} | {count} |")
    Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    if os.environ["GITHUB_REPOSITORY"] != REPO:
        raise SystemExit("Unexpected repository")
    if os.environ["GITHUB_EVENT_NAME"] == "issues":
        triage(json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()))
    else:
        setup()
    summary()
