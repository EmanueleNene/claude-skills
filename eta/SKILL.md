---
name: eta
description: "Report which ANSYS solver jobs run on this machine, how far each is, and when it and its sweep finish. Use when the user asks 'ETA?', 'when does the run/sweep finish', 'how long left', or 'which ANSYS jobs are running'. Or when another skill needs live job state. For the work in this chat, use work-status."
---

# ETA

Read-only. Never start, stop or restart a job, and never edit a run folder.

## Steps

1. **Run the script** from the repo root (or any worktree of it):

   ```text
   python <skill-dir>/scripts/eta.py --root <repo> [--hours 24] [--stall-min 10]
   ```

   It reads the live `ansys*` processes (`Get-CimInstance Win32_Process`, so `ansys_production_candidate.exe`
   and `ansys_bench_*.exe` count too) and every `.out` changed in the last `--hours`, under `work/`, `runs/`,
   `latex-tickets/` of each `git worktree list` entry. Widen `--hours` when the user asks about an older run.
   Done when the script printed its verdict line.

2. **Check the facts the script prints against what it means:**
   - Beam decks print `-> SUBSTEP n CONVERGED. ELPS <cp> / <wall> LOAD FACTOR = lf`. The **second** ELPS
     number is wall seconds (it matches the `.out` footer). ETA = wall * (1 - lf) / lf.
   - Plain ANSYS decks (SOLSH, SOLID186) print only `*** LOAD STEP / SUBSTEP / TIME =`. The script shows
     substep and TIME with ETA `n/a`. Do not invent a load factor for them.
   - Done = `ANSYS RUN COMPLETED` in the `.out`. `.out` idle > `--stall-min` = `STALLED` when an `ansys`
     process is still live, `killed/stopped` when none is.
   - Sweep = the sibling case folders of a running case: done / started / queued (no `.out`). Queue ETA =
     queued x mean wall time of done cases / cases seen running. Slot count comes only from what runs now;
     no file in the repo records parallel slots.
   - A live process with no matching recent `.out` is shown under "Live processes" with its command line:
     name its run folder from the `-dir`/`-o`/`-j` argument.
   Done when each row's state is explained by one of these rules.

3. **Answer** in plain words, verdict line first ("3 jobs running, all done by ~14:40"), then the script's
   progress-bar code block copied as printed (one bar per job = load factor, one per sweep = done/total
   cases; plain text, no colors), then its table (job | ticket | machine | state | substep | load factor |
   elapsed | ETA | finish), then sweep lines.
   Call out every `STALLED` row. For other machines say "not visible from here", never a guess. With no
   live job say "0 running" and list only the recent `killed/stopped` rows that the user may care about.

## Self-check

`python <skill-dir>/scripts/eta.py --self-test` asserts both `.out` formats parse and the ETA formula holds.
