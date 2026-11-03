---
name: sdd-status-board
description: Use when the user wants to see the progress of a superpowers subagent-driven-development (or executing-plans) run at a glance, a live task status board, or the SDD ledger (.superpowers/sdd/*/progress.md) shown in a Herdr pane beside the session.
---

# SDD status board

## Overview

`board.py` (next to this file) reads superpowers SDD ledgers and redraws a task board every few seconds: a progress bar per plan, each `### Task N:` from the plan with its state, and the total count of `Ruling:` lines across the plans shown. It only reads files; nothing is written or committed. Lines are about 60 columns; long task titles are cut with "…" to fit the pane.

State per task, from the ledger's `Task N: ...` lines:

| Ledger line | Shown as |
| - | - |
| `complete ...` | ✔ done |
| `dispatched ...` / `implementer ...` | ● building |
| `review → needs fixes ...` | ● fixing |
| `fix round R/5 dispatched ...` | ● fixing (fix round R) |
| `fix round R/5 (...)` | ● review (fix round R) |
| `parked ...` | ■ parked |
| no line yet | ○ todo |

The plan file comes from the ledger's first line (`# SDD ledger — plan: <path>`), resolved from the repo root.

## Open it in a Herdr pane

Requires `HERDR_ENV=1` (see the `herdr` skill). Pick the split direction first: `right` for a wide calling pane, `down` for a narrow or tall one (check with `herdr pane layout --pane "$HERDR_PANE_ID"`), unless the user named one. Split without taking focus, then run the board in the new pane:

```bash
DIR=right   # or down
P=$(herdr pane split --current --direction "$DIR" --cwd "$PWD" --no-focus \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["result"]["pane"]["pane_id"])')
herdr pane run "$P" "python3 ~/.claude/skills/sdd-status-board/board.py ~/work/api-worktree ~/work/web-worktree"
```

PATH is a ledger file, a plan workspace (`.superpowers/sdd/<plan>`), or a repo root/worktree (all ledgers under it); several plans (e.g. two repos run in parallel, as above) go on one board. No PATH means the current directory. To restart it in a pane that already runs it: `herdr pane send-keys "$P" ctrl+c`, then `herdr pane run` again.

Check it once without a pane: `python3 ~/.claude/skills/sdd-status-board/board.py --once <PATH>`. Change the refresh with `--interval SECONDS`.

## Common mistakes

- Passing the plan file instead of the ledger or repo root: the board reads ledgers and finds plans from them.
- A worktree whose `.superpowers/` was deleted (e.g. by `git clean -fdx`): no ledger, so the board says so.
- Ledger lines written in another shape (`Task 3 done`): only `Task <N>: <state> ...` is recognized, as the SDD skill writes them.
