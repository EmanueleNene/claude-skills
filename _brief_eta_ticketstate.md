# Brief: 2 new skills + 1 skill improvement (user-approved 2026-11-28)

Source: analysis of 2,570 user prompts in the Hygro3D_Emma_GIT transcripts
(main repo D:\Fibnet_3x3\Hygro3D_Emma_GIT and its worktrees _latex, _artem,
_solver, _refactor, ~/.herdr/worktrees/...). Write the skills in
C:\Users\emanu\.claude\skills\<name>\SKILL.md. Load `writing-great-skills`
first. Follow the user's global CLAUDE.md (plain reporting, tables, ASCII
sketches). Subagents in skills: model "haiku"; review agents: "sonnet".
Do not commit anything without the user's yes.

---------------------------------------------------------------------------
## 1. NEW skill `eta`  (~35 prompts: "ETA?", "what is running and ETA", "status?")

Goal: one quick, read-only answer: which ANSYS jobs run now, how far they
are, when they finish.

Facts found in the repo:
- Run folders: `work/ticket-<N>_<slug>/runs/<sweep>/<case>/` (also
  `work/ticket-*/runs/beam_vs_truth/...`). Each case writes `<case>.out`.
- Progress lines in `.out`:
  `-> SUBSTEP   102 CONVERGED. ELPS    1186.5 / 1880.2   LOAD FACTOR = 0.91400`
  ELPS = elapsed s. ETA per case = ELPS * (1 - LF) / LF.
- Live jobs: `ansys.exe` processes (Get-Process / tasklist); each job's cwd
  or the newest-modified `.out` files point to the run folder.
- Sweeps: count cases done / queued / running in the sweep folder (a done
  case has a finished .out; queued has no .out). Sweep ETA = queued cases x
  mean time of done cases / parallel slots.
- Machines: check `PROJECT-MANAGEMENT/workflow/run_settings/` for machine
  and parallel slots. Other machines: say "not visible from here", no guess.

Output: verdict line first ("3 jobs running, all done by ~14:40"), then
table: job | ticket | machine | substep | load factor | elapsed | ETA |
finish clock time. Flag stalled jobs (.out not modified > 10 min).
Read-only: never start, stop or restart a job.
Triggers: "eta", "ETA?", "how long", "when does it finish", "what is running".
Distinguish from existing `status` skill (status = the work in this chat;
eta = solver jobs on this machine). Put any parser in a small script
inside the skill folder with one assert-based self-check.

---------------------------------------------------------------------------
## 2. NEW skill `ticket-state`  (~40 prompts)

Examples of user prompts:
- "we need to continue the ticket 152, what was the goal of this branch?"
- "is ticket 186 over?", "which ticket we solved", "what were we doing"
- "is there any leftover ticket to close that we were working on?"
- "Is ticket 180 stale, or can we still use it?"

Input: ticket number N (optional: no N = list all open/leftover tickets).
Steps (read-only):
1. Local folder `work/ticket-<N>_*/` : README.md, HANDOFF.md, results.
2. GitHub issue state: see `docs/agents/issue-tracker.md` and
   `PROJECT-MANAGEMENT/workflow/github_workflow.md` (KTH remote, no-PR rule).
3. Branch + worktree: `git branch -a`, `git worktree list`,
   `herdr worktree` / `herdr workspace list` (which Herdr workspace holds it),
   commits ahead/behind main, merged or not.
4. Running/stale jobs in its runs/ folder (reuse `eta` logic or call it).
Output: verdict first (OPEN-active / OPEN-stale / DONE-not-closed / CLOSED),
then table: goal | done | left | branch | worktree | merged? | issue state |
next action. No-N mode: one row per ticket that is not CLOSED-and-merged.
Ticket rules: `PROJECT-MANAGEMENT/workflow/ticket_work.md`.
Must not close anything: point to `/close-ticket` as next action.

---------------------------------------------------------------------------
## 3. IMPROVE existing skill `clean-generated-artifacts`

Add a step for this project's stale simulations and worktrees.
User prompts: "clean after stale simulations", "clean the 185 pr worktree,
stale simulation and then close 189", "is there any leftover?",
"delete the superseded images, clean the folder".
Add to the inventory/classify phase:
- Stale run folders: `work/ticket-*/runs/**` of CLOSED tickets or of jobs
  killed mid-run (.out stopped, no final solution), large ANSYS scratch
  files (*.rst, *.esav, *.full, *.emat, *.db, *.page, *.lock) in run folders.
  Keep files cited by a ticket README, LaTeX or results tables.
- Stale worktrees of merged/closed tickets: list them; removal via Herdr
  only (`herdr worktree ...`), never `git worktree remove` by hand.
- Superseded figures (older PNGs replaced by a newer version).
HARD RULES to write into the skill:
- NEVER touch any `*.obj` file anywhere (irreplaceable ANSYS objects).
  No `git clean`. Exclude *.obj from every glob.
- Never delete root `ansys.exe`, `ansys_production_candidate.exe`,
  `ansys_prod_backup_*.exe`, `ansys_bench_*.exe`.
- Keep the existing manifest + explicit apply gate: list first, delete only
  after the user's yes.
Keep the change surgical: add the project-specific section, do not rewrite
the rest of the skill.

---------------------------------------------------------------------------
## Done when
- 2 new SKILL.md files + the edited clean-generated-artifacts SKILL.md.
- Each skill tried once, read-only, on D:\Fibnet_3x3\Hygro3D_Emma_GIT
  (eta on the current runs; ticket-state on ticket 186 and no-N mode;
  clean-generated-artifacts in inventory mode only, no apply).
- Report to the user: files changed, sample output of each skill.
