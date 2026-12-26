#!/usr/bin/env python3
"""Collect the measurable facts of one factory run and print them as Markdown tables.

Usage: collect.py --run <orca run id> [--repo owner/name] [--workspaces DIR] [--since ISO]
                  [--until ISO] [--max-workers N] [--planner TRANSCRIPT] [--out DIR] [--orca CLI]

Run it from the planner's checkout. It reads Orca's task records, Claude Code transcripts,
Antigravity's conversation store and logs, GitHub issues, dependencies and PRs, and the
blueprint's git log. It writes facts.json to --out and prints a summary. It prints counts,
times and command names only, never message text, because transcripts can hold pasted secrets.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict

UTC = dt.timezone.utc
HOME = os.path.expanduser("~")
CLAUDE_PROJECTS = os.path.join(HOME, ".claude", "projects")
ANTIGRAVITY = os.path.join(HOME, ".gemini", "antigravity-cli")
ACTIVE_GAP = 300
DOWNTIME_GAP = 600
TASK_ID = re.compile(r"task ID is: (task_[a-z0-9]+)")
TITLE = re.compile(r"^(?P<role>[TWR])#(?P<n>\d+)(?: \((?P<tag>[^)]+)\))?")
SECRET = re.compile(r"(sk|rk|pk)_(test|live)_\w+|whsec_\w+|gh[pousr]_\w+|AIza[\w-]+")
LOG_LINE = re.compile(r"^[IWE](\d\d)(\d\d) (\d\d:\d\d):\d\d")
PRIORITY = ["./check", "review-gate.sh", "playwright-cli", "playwright", "vitest", "jest", "npm",
            "npx", "pnpm", "yarn", "firebase", "stripe", "docker", "node", "python3", "python", "git", "gh",
            "orca-ide", "orca", "check", "curl", "rg", "grep", "sed", "cat", "ls"]
TWO_WORD = {"npm", "npx", "pnpm", "yarn", "git", "gh", "firebase", "stripe", "docker", "orca", "orca-ide"}
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec|e2e)/|[._-](test|spec)[.][^/]+$|(^|/)test_[^/]+$")
GENERATED = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|go\.sum|uv\.lock|Cargo\.lock)$")
COMMENT_KINDS = ["Tests ready", "Tests fixed", "Test stands", "Decided:", "Changed:", "Rebase needed",
                 "Review gate failed"]


def parse_time(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value / 1000, UTC)
    match = re.match(r"(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d:\d\d)(\.\d+)?(.*)", str(value).strip().replace("Z", "+00:00"))
    if not match:
        return None
    zone = match.group(4).strip() or "+00:00"
    return dt.datetime.fromisoformat(f"{match.group(1)}T{match.group(2)}{(match.group(3) or '')[:7]}{zone}").astimezone(UTC)


def iso(moment, clock=False):
    if not moment:
        return "-"
    return moment.astimezone(UTC).strftime("%H:%M" if clock else "%Y-%m-%d %H:%M")


def minutes(seconds):
    return round(seconds / 60, 1)


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:4])} failed: {result.stderr.strip()[:300]}")
    return result.stdout


def gh_list(path):
    pages = json.loads(run(["gh", "api", path, "--paginate", "--slurp"]))
    return [item for page in pages for item in (page if isinstance(page, list) else [page])]


def command_label(name, tool_input):
    if name != "Bash":
        return name
    command = SECRET.sub("<secret>", str(tool_input.get("command", "")))
    if re.search(r"\b(until|while|for)\b", command) and re.search(r"\bsleep\b", command):
        if re.search(r"\b(ss|lsof|netstat|fuser)\b", command):
            return "Bash: wait for a free port"
        if re.search(r"\b(curl|wget|nc)\b", command):
            return "Bash: wait for a server to answer"
        if re.search(r"\bpgrep\b|\bkill -0\b", command):
            return "Bash: wait for another process to end"
        if re.search(r"\b(grep|rg)\b", command):
            return "Bash: wait for a log line"
        return "Bash: wait loop"
    words = re.findall(r"[^\s;&|()<>\"'`]+", command)
    names = [w if w == "./check" else os.path.basename(w) if "/" in w else w for w in words]
    for wanted in PRIORITY:
        if wanted in names:
            index = names.index(wanted)
            if wanted in TWO_WORD:
                rest = [w for w in names[index + 1:] if not w.startswith("-")]
                if wanted.startswith("orca") and len(rest) > 1:
                    return f"Bash: {wanted} {rest[0]} {rest[1]}"
                return f"Bash: {wanted} {rest[0]}" if rest else f"Bash: {wanted}"
            return f"Bash: {wanted}"
    return f"Bash: {names[0]}" if names else "Bash"


def orca_tasks(orca, run_id):
    data = json.loads(run([orca, "orchestration", "task-list", "--run", run_id, "--json", "--full"]))
    tasks = []
    for task in data["result"]["tasks"]:
        title = task.get("task_title") or task.get("display_name") or ""
        match = TITLE.match(title)
        role = {"T": "test writer", "W": "worker", "R": "reviewer"}[match["role"]] if match else (
            "learner" if title.startswith("L ") else "message")
        tag = match["tag"] if match else None
        tasks.append({
            "id": task["id"], "title": SECRET.sub("<secret>", title)[:60], "role": role,
            "ticket": int(match["n"]) if match else None,
            "round": int(tag) if tag and tag.isdigit() else (1 if role == "reviewer" else None),
            "refix": bool(tag and not tag.isdigit()), "status": task.get("status"),
            "start": parse_time(task.get("created_at")), "end": parse_time(task.get("completed_at")),
        })
    return sorted(tasks, key=lambda t: t["start"] or dt.datetime.max.replace(tzinfo=UTC))


def read_transcript(path):
    record = {"file": path, "task_ids": [], "planner": False, "messages": {}, "events": [], "tools": [],
              "human": [], "wakes": [], "compactions": []}
    pending, last_assistant = {}, None
    with open(path, errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            moment = parse_time(row.get("timestamp"))
            if not moment:
                continue
            record["events"].append(moment)
            message = row.get("message") or {}
            content = message.get("content")
            if row.get("type") == "assistant":
                last_assistant = moment
                if message.get("id") and message.get("usage"):
                    first = record["messages"].get(message["id"], {}).get("time", moment)
                    record["messages"][message["id"]] = {"time": first, "model": message.get("model", "?"),
                                                         "usage": message["usage"]}
                for item in content if isinstance(content, list) else []:
                    if item.get("type") == "tool_use":
                        pending[item.get("id")] = (command_label(item.get("name"), item.get("input") or {}), moment)
            elif row.get("type") == "user":
                if isinstance(content, str):
                    for found in TASK_ID.finditer(content[:6000]):
                        if found.group(1) not in [t for t, _ in record["task_ids"]]:
                            record["task_ids"].append((found.group(1), moment))
                    if "/factory-plan" in content[:2000]:
                        record["planner"] = True
                    if content.startswith("You have") and "orchestration message" in content[:80]:
                        record["wakes"].append(moment)
                    elif content.startswith("This session is being continued"):
                        record["compactions"].append(moment)
                    elif not content.startswith("<") and not TASK_ID.search(content[:6000]) and last_assistant:
                        record["human"].append((moment, (moment - last_assistant).total_seconds()))
                for item in content if isinstance(content, list) else []:
                    if item.get("type") == "tool_result" and item.get("tool_use_id") in pending:
                        label, started = pending.pop(item["tool_use_id"])
                        text = json.dumps(item.get("content"))[:2000]
                        outcome = ("failed" if "gate failed" in text else "stale" if "stale:" in text
                                   else "passed" if "ok: ./check" in text else None)
                        record["tools"].append({"time": started, "label": label, "error": bool(item.get("is_error")),
                                                "seconds": (moment - started).total_seconds(), "gate": outcome})
    if record["task_ids"]:
        record["planner"] = False
    record["events"].sort()
    return record


def aggregate(record, start, end):
    messages = [m for m in record["messages"].values() if start <= m["time"] <= end]
    events = [e for e in record["events"] if start <= e <= end]
    tokens, models, peak = Counter(), Counter(), 0
    for m in messages:
        u = m["usage"]
        models[m["model"]] += 1
        tokens["input"] += u.get("input_tokens") or 0
        tokens["cache_write"] += u.get("cache_creation_input_tokens") or 0
        tokens["cache_read"] += u.get("cache_read_input_tokens") or 0
        tokens["output"] += u.get("output_tokens") or 0
        tokens["cache_write_1h"] += (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
        peak = max(peak, sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                     "cache_creation_input_tokens")))
    prompt = tokens["input"] + tokens["cache_write"] + tokens["cache_read"]
    tools = defaultdict(lambda: {"count": 0, "total_s": 0.0, "max_s": 0.0, "errors": 0})
    for call in record["tools"]:
        if start <= call["time"] <= end:
            stats = tools[call["label"]]
            stats["count"] += 1
            stats["total_s"] += call["seconds"]
            stats["max_s"] = max(stats["max_s"], call["seconds"])
            stats["errors"] += call["error"]
    human = [w for t, w in record["human"] if start <= t <= end]
    return {
        "calls": len(messages), "models": dict(models), "tokens": dict(tokens), "peak_context": peak,
        "cache_hit": round(tokens["cache_read"] / prompt, 3) if prompt else None,
        "active_s": sum(min((b - a).total_seconds(), ACTIVE_GAP) for a, b in zip(events, events[1:])),
        "tools": {k: {**v, "total_s": round(v["total_s"]), "max_s": round(v["max_s"])} for k, v in tools.items()},
        "tool_s": round(sum(v["total_s"] for v in tools.values())),
        "compactions": sum(1 for t in record["compactions"] if start <= t <= end),
        "orca_wakes": sum(1 for t in record["wakes"] if start <= t <= end),
        "human_messages": len(human), "human_wait_s": round(sum(human)),
        "gates": dict(Counter(c["gate"] for c in record["tools"] if c["gate"] and start <= c["time"] <= end)),
    }


def claude_records(roots, since, planner_file):
    files = set()
    for root in roots:
        for folder in glob.glob(os.path.join(CLAUDE_PROJECTS, re.sub(r"[^A-Za-z0-9]", "-", root) + "*")):
            files.update(glob.glob(os.path.join(folder, "**", "*.jsonl"), recursive=True))
    if planner_file:
        files.add(planner_file)
    records = []
    for path in sorted(files):
        if dt.datetime.fromtimestamp(os.path.getmtime(path), UTC) >= since:
            record = read_transcript(path)
            record["planner"] = record["planner"] or path == planner_file
            records.append(record)
    return records


def varint(data, i):
    value = shift = 0
    while True:
        byte = data[i]
        i += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, i


def proto_field(data, path):
    i = 0
    try:
        while i < len(data):
            key, i = varint(data, i)
            field, wire = key >> 3, key & 7
            if wire == 0:
                value, i = varint(data, i)
                if path == (field,):
                    return value
            elif wire == 2:
                size, i = varint(data, i)
                if path[0] == field and len(path) > 1:
                    found = proto_field(data[i:i + size], path[1:])
                    if found is not None:
                        return found
                i += size
            elif wire in (1, 5):
                i += 8 if wire == 1 else 4
            else:
                return None
    except IndexError:
        return None
    return None


def antigravity(workspaces, since, until):
    starts = {}
    history = os.path.join(ANTIGRAVITY, "history.jsonl")
    if os.path.exists(history):
        with open(history, errors="replace") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                moment = parse_time(row.get("timestamp"))
                conversation = row.get("conversationId")
                if (not moment or not conversation or not (since <= moment <= until) or conversation in starts
                        or not str(row.get("workspace", "")).startswith(workspaces)):
                    continue
                found = TASK_ID.search(str(row.get("display", ""))[:6000])
                starts[conversation] = {"start": moment, "task_id": found.group(1) if found else None}
    summaries = os.path.join(ANTIGRAVITY, "conversation_summaries.db")
    db = sqlite3.connect(f"file:{summaries}?mode=ro", uri=True) if os.path.exists(summaries) else None
    out = []
    for conversation, info in starts.items():
        row = db.execute("select step_count, last_modified_time, killed from conversation_summaries "
                         "where conversation_id = ?", (conversation,)).fetchone() if db else None
        calls, context = 0, []
        store = os.path.join(ANTIGRAVITY, "conversations", conversation + ".db")
        if os.path.exists(store):
            conv = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
            for (data,) in conv.execute("select data from gen_metadata order by idx"):
                calls += 1
                used = proto_field(bytes(data), (1, 9, 10, 1))
                if used:
                    context.append(used)
            conv.close()
        out.append({**info, "conversation": conversation, "steps": row[0] if row else None,
                    "last": parse_time(row[1]) if row else None, "killed": bool(row[2]) if row else None,
                    "model_calls": calls, "peak_context_unverified": max(context) if context else None})
    return out


def antigravity_logs(since, until):
    local = dt.datetime.now().astimezone().tzinfo
    minutes_seen, limits, seen = set(), [], set()
    paths = glob.glob(os.path.join(ANTIGRAVITY, "log", "*.log")) + [os.path.join(ANTIGRAVITY, "cli.log")]
    for path in paths:
        if not os.path.exists(path) or dt.datetime.fromtimestamp(os.path.getmtime(path), UTC) < since:
            continue
        with open(path, errors="replace") as handle:
            for line in handle:
                match = LOG_LINE.match(line)
                if not match:
                    continue
                stamp = dt.datetime.strptime(f"{since.year}{match[1]}{match[2]} {match[3]}", "%Y%m%d %H:%M")
                moment = stamp.replace(tzinfo=local).astimezone(UTC)
                if not (since <= moment <= until):
                    continue
                minutes_seen.add(moment)
                if ("RESOURCE_EXHAUSTED" in line or "usage limit" in line) and moment not in seen:
                    seen.add(moment)
                    reset = re.search(r"Resets in ([0-9hms]+)", line)
                    limits.append({"time": moment, "resets_in": reset.group(1) if reset else None,
                                   "kind": "third-party model limit" if "third-party" in line else "Gemini quota"})
    return sorted(minutes_seen), sorted(limits, key=lambda e: e["time"])


def github(repo, tickets):
    pulls = gh_list(f"repos/{repo}/pulls?state=all&per_page=100") if tickets else []
    out = {}
    for n in sorted(tickets):
        issue = json.loads(run(["gh", "api", f"repos/{repo}/issues/{n}"]))
        kinds, verdicts = Counter(), Counter()
        for comment in gh_list(f"repos/{repo}/issues/{n}/comments?per_page=100"):
            body = comment.get("body") or ""
            kinds.update(kind for kind in COMMENT_KINDS if body.startswith(kind))
            verdict = re.match(r"Review round \d+: (approved|changes requested)", body)
            if verdict:
                verdicts[verdict.group(1)] += 1
        try:
            blockers = sorted(b["number"] for b in gh_list(f"repos/{repo}/issues/{n}/dependencies/blocked_by"))
        except RuntimeError:
            blockers = sorted({int(x) for x in re.findall(r"(?i)blocked by[^\n]*?#(\d+)", issue.get("body") or "")})
        closing = re.compile(rf"(?i)\b(close[sd]?|fix(e[sd])?|resolve[sd]?) #{n}\b")
        pr = next((p for p in pulls if closing.search(p.get("body") or "")), None)
        lines = Counter()
        for changed in gh_list(f"repos/{repo}/pulls/{pr['number']}/files?per_page=100") if pr else []:
            name = changed["filename"]
            kind = ("generated" if GENERATED.search(name) else "test" if TEST_FILE.search(name)
                    else "docs" if name.endswith(".md") else "code")
            lines[kind] += changed.get("additions", 0)
        out[n] = {"title": SECRET.sub("<secret>", issue.get("title", ""))[:60],
                  "created": parse_time(issue["created_at"]), "closed": parse_time(issue.get("closed_at")),
                  "blocked_by": blockers, "comments": dict(kinds), "verdicts": dict(verdicts),
                  "lines_added": dict(lines),
                  "test_to_code": round(lines["test"] / lines["code"], 1) if lines["code"] else None,
                  "pr": {"number": pr["number"], "created": parse_time(pr["created_at"]),
                         "merged": parse_time(pr.get("merged_at"))} if pr else None}
    return out


def concurrency(agents, now, cap):
    if not agents:
        return {}, []
    first = min(a["start"] for a in agents)
    last = max(a["end"] or now for a in agents)
    series, moment = [], first
    while moment <= last:
        series.append(sum(1 for a in agents if a["start"] <= moment < (a["end"] or now)))
        moment += dt.timedelta(minutes=1)
    histogram = Counter(series)
    return {"first": first, "last": last, "minutes": len(series), "peak": max(series),
            "minutes_at_cap": sum(v for k, v in histogram.items() if k >= cap),
            "minutes_with_none": histogram.get(0, 0), "minutes_per_count": dict(sorted(histogram.items()))}, series


def gaps(activity, since, until):
    times = sorted(t for t in activity if since <= t <= until)
    return [{"from": a, "to": b, "minutes": minutes((b - a).total_seconds())}
            for a, b in zip(times, times[1:]) if (b - a).total_seconds() >= DOWNTIME_GAP]


def overlap_s(start, end, windows):
    return sum(max(0, (min(end, w["to"]) - max(start, w["from"])).total_seconds()) for w in windows)


def ticket_flow(agents, issues, conc, series, cap, now, down):
    by_ticket = defaultdict(list)
    for agent in agents:
        if agent["ticket"] is not None:
            by_ticket[agent["ticket"]].append(agent)
    flow = {}
    for n, items in by_ticket.items():
        items.sort(key=lambda a: a["start"])
        spent = Counter()
        for agent in items:
            spent[agent["role"]] += ((agent["end"] or now) - agent["start"]).total_seconds()
        steps = [a for a in items if a["role"] != "message"]
        handoff = sum(max(0, (b["start"] - a["end"]).total_seconds()) for a, b in zip(steps, steps[1:]) if a["end"])
        issue = issues.get(n, {})
        ready = max([issue.get("created") or items[0]["start"]] +
                    [issues[b]["closed"] for b in issue.get("blocked_by", []) if issues.get(b, {}).get("closed")])
        waited_for_slot, moment = 0, ready
        while moment < items[0]["start"]:
            index = int((moment - conc["first"]).total_seconds() // 60) if conc else -1
            waited_for_slot += 1 if 0 <= index < len(series) and series[index] >= cap else 0
            moment += dt.timedelta(minutes=1)
        end = issue.get("closed") or max(a["end"] or now for a in items)
        flow[n] = {"first_agent": items[0]["start"], "done": issue.get("closed"),
                   "span_min": minutes((end - items[0]["start"]).total_seconds()),
                   "span_minus_downtime_min": minutes((end - items[0]["start"]).total_seconds()
                                                      - overlap_s(items[0]["start"], end, down)),
                   "ready_to_first_agent_min": minutes(max(0, (items[0]["start"] - ready).total_seconds())),
                   "waited_for_free_slot_min": waited_for_slot,
                   "test_writer_min": minutes(spent["test writer"]), "worker_min": minutes(spent["worker"]),
                   "rework_min": minutes(spent["message"]), "reviewer_min": minutes(spent["reviewer"]),
                   "handoff_gaps_min": minutes(handoff),
                   "review_rounds": sum(1 for a in items if a["role"] == "reviewer"),
                   "test_writer_reruns": sum(1 for a in items if a["role"] == "test writer" and a["refix"])}
    return flow


def critical_path(flow, issues):
    memo = {}

    def longest(n, trail):
        if n in memo:
            return memo[n]
        if n in trail or n not in flow:
            return 0, []
        best = max((longest(b, trail | {n}) for b in issues.get(n, {}).get("blocked_by", [])),
                   default=(0, []), key=lambda x: x[0])
        memo[n] = (round(best[0] + flow[n]["span_minus_downtime_min"], 1), best[1] + [n])
        return memo[n]

    return max((longest(n, frozenset()) for n in flow), default=(0, []), key=lambda x: x[0])


def blueprint_commits(since, until):
    blueprint = os.path.join(HOME, "theblueprint")
    if not os.path.isdir(os.path.join(blueprint, ".git")):
        return []
    log = run(["git", "-C", blueprint, "log", f"--since={since.isoformat()}", f"--until={until.isoformat()}",
               "--format=%cI %s", "--", "skills", "templates"])
    return [line[:140] for line in log.splitlines()]


def wakeups(since, until):
    """Times the system clock jumped, which on a laptop marks waking from sleep."""
    try:
        log = run(["journalctl", "--since", since.astimezone().strftime("%Y-%m-%d %H:%M:%S"),
                   "--until", until.astimezone().strftime("%Y-%m-%d %H:%M:%S"), "--no-pager", "-o", "short-iso"])
    except (RuntimeError, FileNotFoundError):
        return []
    found = set()
    for line in log.splitlines():
        if "Clock change detected" in line or "Time has been changed" in line:
            found.add(parse_time(line.split()[0]).replace(second=0))
    return sorted(found)


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", required=True)
    parser.add_argument("--repo")
    parser.add_argument("--workspaces")
    parser.add_argument("--since")
    parser.add_argument("--until")
    parser.add_argument("--max-workers", type=int, default=6)
    parser.add_argument("--planner")
    parser.add_argument("--out")
    parser.add_argument("--orca", default=os.environ.get("ORCA_CLI_COMMAND", "orca"))
    args = parser.parse_args()

    now = dt.datetime.now(UTC)
    toplevel = run(["git", "rev-parse", "--show-toplevel"]).strip()
    workspaces = args.workspaces or os.path.dirname(toplevel)
    repo = args.repo or json.loads(run(["gh", "repo", "view", "--json", "nameWithOwner"]))["nameWithOwner"]
    tasks = orca_tasks(args.orca, args.run)
    if not tasks:
        sys.exit("No tasks in that Orca run.")
    first_task = tasks[0]["start"]
    until = parse_time(args.until) if args.until else now
    records = claude_records([workspaces, toplevel], first_task - dt.timedelta(hours=24), args.planner)
    planner = next((r for r in records if r["planner"] and any(first_task <= e <= until for e in r["events"])), None)
    since = parse_time(args.since) if args.since else first_task
    if not args.since and planner:
        before = [e for e in planner["events"] if e <= first_task]
        since = before[0] if before else first_task
        for a, b in zip(reversed(before[:-1]), reversed(before[1:])):
            if (b - a).total_seconds() > 7200:
                since = b
                break

    gemini = antigravity(workspaces, since, until)
    log_minutes, limits = antigravity_logs(since, until)
    owner = {}
    for record in records:
        for position, (task_id, _) in enumerate(record["task_ids"]):
            owner[task_id] = (record, position == 0)
    gemini_by_task = {g["task_id"]: g for g in gemini if g["task_id"]}
    primary_ticket = {}
    for task in tasks:
        if task["id"] in owner and owner[task["id"]][1] and task["ticket"] is not None:
            primary_ticket[owner[task["id"]][0]["file"]] = task["ticket"]

    agents = []
    for task in tasks:
        record = owner.get(task["id"], (None, None))[0]
        gem = gemini_by_task.get(task["id"])
        ticket = task["ticket"] if task["ticket"] is not None else (primary_ticket.get(record["file"]) if record else None)
        end = task["end"] or now
        agents.append({**task, "ticket": ticket, "engine": "claude" if record else "antigravity" if gem else "unknown",
                       "wall_min": minutes((end - task["start"]).total_seconds()),
                       "claude": aggregate(record, task["start"], end) if record else None, "antigravity": gem})

    activity = [e for r in records for e in r["events"]] + log_minutes
    activity += [a[k] for a in agents for k in ("start", "end") if a[k]]
    down = gaps(activity, since, until)
    resumes = wakeups(since, until)
    for gap in down:
        gap["ends_with_wakeup"] = any(abs((r - gap["to"]).total_seconds()) <= 300 for r in resumes)
    model_agents = [a for a in agents if a["role"] != "message"]
    conc, series = concurrency(model_agents, now, args.max_workers)
    tickets = {a["ticket"] for a in agents if a["ticket"] is not None}
    issues = github(repo, tickets)
    flow = ticket_flow(agents, issues, conc, series, args.max_workers, now, down)
    path_min, path = critical_path(flow, issues)
    wall = (until - since).total_seconds()
    down_s = sum(g["minutes"] for g in down) * 60
    planner_stats = aggregate(planner, since, until) if planner else None
    tool_totals = defaultdict(lambda: Counter())
    for record in records:
        for name, stats in aggregate(record, since, until)["tools"].items():
            for key, value in stats.items():
                tool_totals[name][key] = max(tool_totals[name][key], value) if key == "max_s" else tool_totals[name][key] + value

    facts = {"run": args.run, "repo": repo, "since": since, "until": until, "wall_min": minutes(wall),
             "no_activity_min": minutes(down_s), "no_activity": down, "wakeups": resumes, "max_workers": args.max_workers,
             "concurrency": conc, "agents": agents, "planner": planner_stats, "tickets": flow, "issues": issues,
             "critical_path": {"minutes": path_min, "tickets": path}, "limit_events": limits,
             "tool_totals": {k: dict(v) for k, v in tool_totals.items()},
             "blueprint_changes": blueprint_commits(since, until),
             "unmatched_tasks": [a["title"] for a in agents if a["engine"] == "unknown"]}
    out = args.out or os.path.join(os.environ.get("XDG_STATE_HOME", os.path.join(HOME, ".local", "state")),
                                   "theblueprint", "reports", args.run)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "facts.json"), "w") as handle:
        json.dump(facts, handle, indent=1, default=lambda o: o.isoformat() if isinstance(o, dt.datetime) else str(o))

    print(f"# Factory run {args.run} ({repo})\n")
    print(f"From {iso(since)} to {iso(until)} UTC: {minutes(wall)} min. No activity from any agent or "
          f"Antigravity for {minutes(down_s)} min (gaps of 10 min or more), leaving {minutes(wall - down_s)} min.\n")
    if conc:
        print(f"Model agents at once: peak {conc['peak']} of {args.max_workers}; {conc['minutes_at_cap']} min at the cap, "
              f"{conc['minutes_with_none']} min with none, over {conc['minutes']} min. Minutes per count: "
              f"{conc['minutes_per_count']}.\n")
    print(f"Critical path through blocked-by links, downtime removed: {path_min} min over tickets {path}.\n")
    print("## Agents\n")
    rows = []
    for a in agents:
        c, g = a["claude"] or {}, a["antigravity"] or {}
        tok = c.get("tokens", {})
        top = max(c.get("tools", {}).items(), key=lambda kv: kv[1]["total_s"], default=(None, None))
        rows.append([a["title"][:40], a["ticket"] or "-", a["engine"], iso(a["start"], True), a["wall_min"],
                     minutes(c["active_s"]) if c else "-", minutes(c["tool_s"]) if c else "-",
                     c.get("calls") or g.get("model_calls") or "-", tok.get("input", "-"), tok.get("cache_write", "-"),
                     tok.get("cache_read", "-"), tok.get("output", "-"), c.get("cache_hit") or "-",
                     c.get("peak_context") or g.get("peak_context_unverified") or "-",
                     f"{top[0]} {minutes(top[1]['total_s'])}m" if top[0] else "-"])
    print(table(["agent", "#", "engine", "start", "wall min", "active min", "tool min", "model calls", "input",
                 "cache write", "cache read", "output", "cache hit", "peak context", "slowest tool (total)"], rows))
    if planner_stats:
        p = planner_stats
        print(f"\n## Planner\n\n{p['calls']} model calls, {minutes(p['active_s'])} active min, cache hit {p['cache_hit']}, "
              f"peak context {p['peak_context']}, {p['compactions']} compactions, {p['orca_wakes']} Orca wake-ups, "
              f"{p['human_messages']} human messages, {minutes(p['human_wait_s'])} min between the planner's last "
              f"output and each human message, review gate {p['gates'] or 'not run'}. Tokens: {p['tokens']}.")
    print("\n## Tool time across all Claude agents and the planner\n")
    print(table(["tool", "calls", "total min", "longest s", "errors"],
                [[k, v["count"], minutes(v["total_s"]), v["max_s"], v["errors"]]
                 for k, v in sorted(tool_totals.items(), key=lambda kv: -kv[1]["total_s"])[:20]]))
    print("\n## Tickets (minutes)\n")
    print(table(["#", "first agent", "span", "span minus downtime", "ready to first agent", "waited for a slot",
                 "tests", "build", "rework", "review", "hand-off gaps", "review rounds", "test reruns", "closed"],
                [[n, iso(f["first_agent"], True), f["span_min"], f["span_minus_downtime_min"],
                  f["ready_to_first_agent_min"], f["waited_for_free_slot_min"], f["test_writer_min"], f["worker_min"],
                  f["rework_min"], f["reviewer_min"], f["handoff_gaps_min"], f["review_rounds"],
                  f["test_writer_reruns"], iso(f["done"], True) if f["done"] else "open"]
                 for n, f in sorted(flow.items())]))
    print("\n## GitHub per ticket\n")
    for n, issue in sorted(issues.items()):
        print(f"- #{n}: verdicts {issue['verdicts'] or 'none'}, comments {issue['comments'] or 'none'}, "
              f"blocked by {issue['blocked_by'] or 'nothing'}, PR {('#' + str(issue['pr']['number'])) if issue['pr'] else 'none'}, "
              f"lines added: code {issue['lines_added'].get('code', 0)}, tests {issue['lines_added'].get('test', 0)}"
              f" (test to code {issue['test_to_code'] if issue['test_to_code'] is not None else '-'}"
              f"{', over 2' if (issue['test_to_code'] or 0) > 2 else ''})")
    print("\n## Gaps with no activity\n")
    print("\n".join(f"- {iso(g['from'])} to {iso(g['to'], True)}: {g['minutes']} min"
                    f"{', ends as the machine wakes from sleep' if g['ends_with_wakeup'] else ''}" for g in down) or "- none")
    print("\n## Usage-limit errors in Antigravity's logs\n")
    print("\n".join(f"- {iso(e['time'])}: {e['kind']}, resets in {e['resets_in']}" for e in limits) or "- none")
    print("\n## Blueprint skill or template changes during the run\n")
    print("\n".join(f"- {c}" for c in facts["blueprint_changes"]) or "- none")
    if facts["unmatched_tasks"]:
        print(f"\nOrca tasks with no transcript found: {facts['unmatched_tasks']}")
    print("\nGemini token counts are not recorded in a documented form. Antigravity peak context is decoded "
          "from its store and unverified; its model calls are counted exactly.")
    print(f"\nFull data: {os.path.join(out, 'facts.json')}")


if __name__ == "__main__":
    main()
