#!/usr/bin/env python3
"""Live status board for superpowers subagent-driven-development ledgers.

Usage: board.py [PATH ...] [--interval SECONDS] [--once]

PATH is a ledger file (.superpowers/sdd/<plan>/progress.md), a plan workspace
directory (.superpowers/sdd/<plan>), or a repo root / worktree (every
.superpowers/sdd/*/progress.md under it). With no PATH, the current directory.
"""
import argparse
import glob
import os
import re
import sys
import time

G, Y, B, C, R, D, BOLD, X = (
    "\033[32m", "\033[33m", "\033[34m", "\033[36m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"
)
ICON = {
    "done": f"{G}✔ done     {X}",
    "building": f"{B}● building {X}",
    "fixing": f"{Y}● fixing   {X}",
    "review": f"{C}● review   {X}",
    "parked": f"{R}■ parked   {X}",
    "todo": f"{D}○ todo     {X}",
}


def ledgers(paths):
    found = []
    for path in paths or ["."]:
        path = os.path.abspath(os.path.expanduser(path))
        if os.path.isfile(path):
            found.append(path)
        elif os.path.isfile(os.path.join(path, "progress.md")):
            found.append(os.path.join(path, "progress.md"))
        else:
            found += sorted(glob.glob(os.path.join(path, ".superpowers", "sdd", "*", "progress.md")))
    return list(dict.fromkeys(found))


def plan_of(ledger):
    """The plan file named on the ledger's first line, resolved from the repo root."""
    with open(ledger) as f:
        first = f.readline()
    m = re.search(r"plan:\s*(\S+)", first)
    if not m:
        return None
    plan = m.group(1)
    if os.path.isabs(plan):
        return plan
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(ledger))))
    return os.path.join(root, plan)


def tasks(plan):
    if not plan or not os.path.exists(plan):
        return []
    out = []
    with open(plan) as f:
        for line in f:
            m = re.match(r"#{2,4} Task (\w+):\s*(.+)", line)
            if m:
                out.append((m.group(1), m.group(2).strip()))
    return out


def status(lines, task):
    state, note = "todo", ""
    pat = re.compile(rf"^Task {re.escape(task)}: (.*)")
    for line in lines:
        m = pat.match(line.strip())
        if not m:
            continue
        rest = m.group(1)
        if rest.startswith("complete"):
            state, note = "done", ""
        elif rest.startswith("dispatched") or rest.startswith("implementer"):
            state, note = "building", ""
        elif rest.startswith("review"):
            state, note = "fixing", "review found issues"
        elif rest.startswith("parked"):
            state, note = "parked", ""
        elif (r := re.search(r"fix round (\d+)", rest)):
            state = "fixing" if "dispatched" in rest else "review"
            note = f"fix round {r.group(1)}"
    return state, note


def render(paths):
    cols = os.get_terminal_size().columns if sys.stdout.isatty() else 100
    out = [f"{BOLD}SDD status{X}   {D}{time.strftime('%H:%M:%S')}{X}", ""]
    found = ledgers(paths)
    if not found:
        out.append(f"{D}no ledgers under {', '.join(paths or ['.'])}{X}")
    rulings = 0
    for ledger in found:
        with open(ledger) as f:
            lines = f.read().splitlines()
        rulings += sum(1 for line in lines if "Ruling:" in line)
        plan = plan_of(ledger)
        ts = tasks(plan)
        name = os.path.basename(os.path.dirname(ledger))
        sts = [status(lines, n) for n, _ in ts]
        done = sum(1 for s, _ in sts if s == "done")
        width = 20
        fill = int(width * done / max(len(ts), 1))
        out.append(f"{BOLD}{name}{X}  {G}{'█' * fill}{D}{'░' * (width - fill)}{X}  {done}/{len(ts)}")
        if not ts:
            out.append(f"  {D}plan not found: {plan}{X}")
        for (n, title), (s, note) in zip(ts, sts):
            room = max(cols - 30, 20)
            title = title if len(title) <= room else title[: room - 1] + "…"
            extra = f" {D}{note}{X}" if note and s != "done" else ""
            out.append(f"  {ICON[s]} {n:>3}  {title}{extra}")
        out.append("")
    out.append(f"{D}rulings made: {rulings}{X}")
    sys.stdout.write("\033[H\033[2J" + "\n".join(out) + "\n")
    sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--interval", type=float, default=5)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    while True:
        try:
            render(args.paths)
        except OSError as e:  # a ledger mid-write or removed; redraw next tick
            sys.stdout.write(f"\n{R}{e}{X}\n")
        if args.once:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
