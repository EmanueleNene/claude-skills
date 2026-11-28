---
name: ticket-state
description: "Tell where a ticket (GitHub issue + work/ticket-N folder + branch) stands: goal, done, left, branch, worktree, merged, issue state, next action. Use when the user asks 'is ticket N over/stale?', 'we need to continue ticket N, what was its goal?', or 'which tickets are left to close?'. Read-only; closing belongs to close-ticket."
---

# Ticket state

Read-only. Never close, comment, merge, delete or switch branches. The next action for a finished ticket is
`/close-ticket N`. Repo rules: `PROJECT-MANAGEMENT/workflow/ticket_work.md`,
`PROJECT-MANAGEMENT/workflow/github_workflow.md`, `docs/agents/issue-tracker.md` (KTH host, no pull requests).

Input: ticket number N, or none (= every ticket that is not CLOSED-and-merged).

## Steps

1. **Facts.** From the main repo root:

   ```text
   python <skill-dir>/scripts/ticket_facts.py --root <repo> [N]
   ```

   One JSON line per ticket: issue state and title (one `gh issue list` call on the `origin` remote's host), folders
   `work/ticket-N[_-]*` and `latex-tickets/N_*`, every local and `origin/` branch naming N, merged into main
   (`git merge-base --is-ancestor`), commits ahead/behind, the worktree holding the branch
   (`git worktree list --porcelain`), `closes_on_main` (a `Closes #N` on main), days since last activity.
   If `gh` fails the script stops: report the issue state as unverified, never guess it.
   Done when the script printed a line for N (or the list).

2. **Story** (single-N mode, or each non-CLOSED row the user asks about). Read the ticket `README.md` and
   `HANDOFF.md` if present: Goal, Status, acceptance-criteria checkboxes, last dated section. Then
   `GH_HOST=gitr.sys.kth.se gh issue view N -R gitr.sys.kth.se/emadal/FibNet_Emanuele --comments` for the last
   comment. Compare the README's branch and worktree with the facts: a README that names a worktree now on
   another branch is a stale pointer; say so. Done when goal, done and left each have one sentence from
   these sources.

3. **Jobs.** For an open ticket, run the `eta` skill and keep the rows whose path holds `ticket-N`. Done
   when you can say "no job running" or name the running ones.

4. **Herdr.** With `HERDR_ENV=1`, `herdr worktree list` names the workspace (`open_workspace_id`) that holds
   the ticket's worktree. Without it, say "Herdr not checked".

5. **Answer**, verdict first, then the table.

## Verdicts

| verdict | meaning |
|---|---|
| OPEN-active | issue open, activity (files, commits, issue) in the last 7 days, or a job running |
| OPEN-stale | issue open, nothing for over 7 days |
| DONE-not-closed | issue open, the work is merged (`closes_on_main`, or README says done): next action `/close-ticket N` |
| CLOSED | issue closed and every branch merged |

The script prints `DONE-not-closed?`: confirm it from the README before you drop the `?`. It also prints
`CLOSED-unmerged-work`: a closed issue with a branch holding commits not in main. Name the branch and its
ahead count; the user decides (abandoned prototype, Artem PR, or lost work). A closed ticket whose merged
branch still exists gets next action "delete branch" (workflow step 9 deletes merged ticket branches), but
keep `baseline/*`, standing branches and branches checked out in a worktree.

## Output

```text
Ticket 186: CLOSED, with leftover work (artem-pr/186-debond-fixes, 16 commits not in main)

| goal | done | left | branch | worktree | merged? | issue | next action |
|------|------|------|--------|----------|---------|-------|-------------|
```

No-N mode: one row per ticket, sorted DONE-not-closed, CLOSED-unmerged-work, OPEN-active, OPEN-stale.
Keep goal/done/left to a few words from the issue title for rows you did not read in step 2. CLOSED tickets
are not rows: the script's last line `closed_and_merged_with_branches_left` becomes one sentence,
"N closed tickets still have merged branches to delete: #a, #b, ...".
