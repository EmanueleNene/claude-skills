---
name: work-status
user-invocable: true
disable-model-invocation: false
description: "Give a brief snapshot of the immediate work: what we are doing now, what is running, blockers, and the next action; as orchestrator, a board of every Herdr agent: worktree, ticket, stage, and whether it is working or waits on the user. Use for /work-status or questions such as 'what is running?', 'where are we right now?', 'what are the worktrees doing?' or 'who needs me?'. Named work-status because /status is a built-in Claude Code command. For ANSYS job progress or ETA, use eta. For a full-chat or branch-level recap of progress and reasoning, use report-it instead. Not for standalone Git status queries or system-health investigations."
---

# Work status

Pause new task actions and report the immediate situation in chat. Two forms: the **board** (section B) when `HERDR_ENV=1` and either the user asks about the worktrees, the agents, or who needs them, or this session orchestrates other Herdr agents; otherwise the **snapshot** (section A). Focus on the current step and latest relevant result, rather than retelling the task history.

**Project rules first.** If the repo has a `PROJECT-MANAGEMENT/` folder, find and read `cognitive_reduction.md`, `table_conventions.md`, `metrics.md` in it (they may sit in subfolders) before anything else; those rules win over this skill.

## A. Snapshot

1. Read the recent conversation and available execution evidence. If a known job or subagent may still be active, use an available read-only status check scoped to that work. Do not launch agents, scan unrelated processes, wait for completion, or stop/restart jobs to prepare the update. If live state cannot be checked, label it as last known or unverified.
2. When the current task is linked to GitHub issues, check the relevant tickets using available read-only GitHub tools or CLI access. Limit the check to the immediate step's state, blockers, and latest relevant updates; cite issue numbers or links. If access is unavailable, say the ticket state is unverified. Do not modify tickets.
3. Answer in plain language using at most four short bullets, normally under 100 words:
   - **Now:** The current step and, if useful, its latest result.
   - **Running:** Confirmed active jobs or agents and what each is doing. Distinguish running, queued, completed, and failed work. Say 'No known active jobs' when appropriate; a plan is not a running job.
   - **Blocked:** What prevents the immediate step from moving forward, including any input needed from the user. Omit if none.
   - **Next:** The next concrete action or event we are waiting for.
4. Finish after the snapshot; do not automatically resume task actions or create a report file. If no active task is established, say so rather than inventing activity.

## B. Orchestrator board

Read-only: never prompt, send keys to, focus, start, or stop an agent (focusing marks a finished agent as seen).

1. **Agents.** Take one `herdr agent list` and use it throughout; it gives, per agent: `name` or `pane_id`, `agent` (claude, codex, agy), `agent_status`, `cwd`, `terminal_title_stripped`. Mark this session's own pane (`$HERDR_PANE_ID`) as `orchestrator`.
2. **Worktree and ticket.** Per agent: `git -C <cwd> branch --show-current` (empty: `detached`). Worktree = last folder of `cwd`. Ticket = the `work/ticket-N` path in the agent's last prompt when read in step 4 (several agents share a worktree, and a worktree's branch may belong to another ticket), else the number in the branch (`ticket-256-...`), else in the folder name, the title (`#221`) or the agent name (`w256`); mark a number found only in the title or the name with `?`, and write `-` when there is none.
3. **Stage.** One word from the title and, when read, the last output: `investigating`, `planning`, `implementing`, `testing`, `reviewing`, `merging`, or `finished`. Unclear: `?`.
4. **State.** From `agent_status`:
   - `working` -> **Working**.
   - `blocked` -> **Needs you**: Herdr saw an approval or question dialog.
   - `idle`, `done`, `unknown` -> read the end: `herdr agent read <name-or-pane> --source recent-unwrapped --lines 120`, and take the agent's last message above its input prompt; skip the footer, usage-limit warnings, update and feedback banners, and the input box, which fill the last 40 lines. A question, options, or approval request to the user -> **Needs you**; a run ended by `usage limit` or `quota reached` -> **Limit**, with the reset time in `Needs from you` (Herdr reports these as `done`); a finished report -> **Done**; nothing new -> **Idle**; `unknown` with no clear end -> **?**.

   Done when every agent has a state; an unreadable pane is `?` with the reason, and an agent gone since the list (`agent_not_found`) is dropped and counted as exited.
5. **Show** only this:
   - First line: `<N> agents: <Y> need you, <L> at limit, <W> working, <D> done, <I> idle`.
   - One table, `Needs you` rows first, then `Limit`, `Working`, `Done`, `Idle`, `?`; the orchestrator row last:

     | # | Worktree | Ticket | Agent | Stage | State | Needs from you |
     |---|----------|--------|-------|-------|-------|----------------|
     | 1 | `ticket-256-twist-yzscale` | #256 | w256 (codex) | reviewing | Needs you | pick fix A or B |
     | 2 | `Hygro3D_Emma_GIT_solver` | #213? | w213 (codex) | investigating | Working | - |

     `Needs from you` is at most 10 words: the decision or approval asked for, in the agent's terms.
   - Under the table, one line per `Needs you` row: `#<row> <agent name>: <the question as asked, at most 25 words>`.

   No preamble, no closing line. Finish after the board.
