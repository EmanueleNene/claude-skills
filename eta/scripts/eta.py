"""Read-only ETA report for ANSYS runs: live ansys* processes and recent .out files.

Usage:  python eta.py --root <repo> [--hours 24] [--stall-min 10]
        python eta.py --self-test
Never starts, stops or touches a job: it only reads files and the process list.
"""
import argparse
import datetime as dt
import json
import os
import re
import socket
import sys
import subprocess
import time
from pathlib import Path

# Beam deck line: "-> SUBSTEP 102 CONVERGED. ELPS 1186.5 / 1880.2  LOAD FACTOR = 0.91400"
# ELPS = CP seconds / wall seconds (checked against the .out footer).
BEAM = re.compile(r"->\s*SUBSTEP\s+(\d+)\s+CONVERGED\.\s+ELPS\s+([\d.]+)\s*/\s*([\d.]+)\s+LOAD FACTOR\s*=\s*([\d.Ee+-]+)")
# Plain ANSYS (SOLSH, SOLID186): "*** LOAD STEP 1 SUBSTEP 5 COMPLETED." and "*** TIME = 0.5E-01"
SUBSTEP = re.compile(r"\*\*\* LOAD STEP\s+(\d+)\s+SUBSTEP\s+(\d+)\s+COMPLETED\.")
TIME = re.compile(r"\*\*\* TIME =\s*([\d.Ee+-]+)")
DONE = "ANSYS RUN COMPLETED"
TICKET = re.compile(r"ticket-(\d+)")


def parse_out(text):
    """Last progress of one .out text -> dict(kind, substep, lf, wall, time, done)."""
    r = {"kind": "?", "substep": None, "lf": None, "wall": None, "time": None, "done": DONE in text}
    beam = BEAM.findall(text)
    if beam:
        n, _cp, wall, lf = beam[-1]
        r.update(kind="beam", substep=int(n), wall=float(wall), lf=float(lf))
        return r
    steps = SUBSTEP.findall(text)
    if steps:
        ls, n = steps[-1]
        times = TIME.findall(text)
        r.update(kind="ansys", substep=f"LS{ls}/{n}", time=float(times[-1]) if times else None)
    return r


def eta_seconds(wall, lf):
    """Remaining wall seconds from load factor progress, None when unknown."""
    if wall is None or not lf or lf <= 0 or lf >= 1:
        return 0.0 if lf and lf >= 1 else None
    return wall * (1 - lf) / lf  # shortcut: assumes constant speed per load factor; cutbacks make it optimistic


def worktrees(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"],
                             capture_output=True, text=True, check=True).stdout
        paths = [Path(l[9:]) for l in out.splitlines() if l.startswith("worktree ")]
        return paths or [root]
    except (OSError, subprocess.CalledProcessError):
        return [root]


def ansys_processes():
    """Live ansys*.exe processes on this machine (name, pid, start, command line)."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'ansys%'\" | "
          "Select-Object Name,ProcessId,CommandLine,"
          "@{n='Start';e={$_.CreationDate.ToString('s')}} | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None  # unknown, not zero
    if not out:
        return []
    data = json.loads(out)
    return data if isinstance(data, list) else [data]


def recent_outs(roots, cutoff):
    for root in roots:
        for top in ("work", "runs", "latex-tickets"):
            base = root / top
            if not base.is_dir():
                continue
            for dirpath, _dirs, files in os.walk(base):
                for f in files:
                    if f.endswith(".out"):
                        p = Path(dirpath, f)
                        try:
                            if p.stat().st_mtime >= cutoff:
                                yield p
                        except OSError:
                            pass


def sweep_counts(case_dir):
    """Count sibling cases of one sweep: done / not-done (with .out) / queued (no .out)."""
    done = started = queued = 0
    walls = []
    for case in case_dir.parent.iterdir():
        if not case.is_dir():
            continue
        outs = list(case.glob("*.out"))
        if not outs:
            queued += 1  # shortcut: any sibling folder without .out counts as queued (an archive folder too); check by eye
            continue
        r = parse_out(outs[0].read_text(errors="replace"))
        if r["done"]:
            done += 1
            if r["wall"]:
                walls.append(r["wall"])
        else:
            started += 1
    return done, started, queued, (sum(walls) / len(walls) if walls else None)


def clock(seconds, now):
    return (now + dt.timedelta(seconds=seconds)).strftime("%H:%M") if seconds is not None else "n/a"


def hms(seconds):
    if seconds is None:
        return "n/a"
    s = int(seconds)
    return f"{s // 3600}h{s % 3600 // 60:02d}m" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


def bar_line(kind, label, frac, middle, finish, flag="", cells=20):
    """One plain-text progress line: 'job  name  ██████░░…  30%  ETA 41 min  15:11  STALLED?'.
    frac None = unknown progress (empty bar, '?%'); cells round down, so a full bar means done."""
    label = label if len(label) <= 40 else label[:19] + "…" + label[-20:]
    filled = 0 if frac is None else min(cells, int(max(frac, 0) * cells + 1e-9))
    bar = "█" * filled + "░" * (cells - filled)
    pct = "?%" if frac is None else f"{int(frac * 100 + 1e-9)}%"
    bar += f" {pct:>4}" if middle is None else f"  {middle}"
    return "  ".join(x for x in (f"{kind:<6}{label:<40}", bar, finish, flag) if x)


def eta_text(seconds):
    if seconds is None:
        return "ETA n/a"
    return f"ETA {round(seconds / 60)} min" if seconds < 3600 else f"ETA {hms(seconds)}"


def report(root, hours, stall_min):
    now = dt.datetime.now()
    procs = ansys_processes()
    roots = worktrees(root)
    host = socket.gethostname()
    rows, sweeps = [], {}
    for p in recent_outs(roots, time.time() - hours * 3600):
        text = p.read_text(errors="replace")
        r = parse_out(text)
        if r["done"] or "ANSYS" not in text:  # LaTeX/hyperref also writes .out files
            continue
        age_min = (time.time() - p.stat().st_mtime) / 60
        if age_min <= stall_min:
            state = "running"
        else:
            state = "idle, process list unknown" if procs is None else ("STALLED" if procs else "killed/stopped")
        eta = eta_seconds(r["wall"], r["lf"]) if state == "running" else None
        m = TICKET.search(str(p))
        rows.append((p, m.group(1) if m else "-", state, r, eta, age_min))
        if state == "running":
            sweeps.setdefault(p.parent.parent, p.parent)

    n_proc = "unknown" if procs is None else len(procs)
    running = [x for x in rows if x[2] == "running"]
    finish = max((x[4] for x in running if x[4] is not None), default=None)
    verdict = f"{len(running)} job(s) running, {n_proc} ansys process(es) live on {host}"
    if running:
        verdict += f", last known finish ~{clock(finish, now)}" if finish is not None else ", ETA unknown"
    print(verdict + ".\n")

    sweep_info = []
    for sweep, case in sweeps.items():
        done, started, queued, mean = sweep_counts(case)
        mine = [x for x in running if x[0].parent.parent == sweep]
        slots = max(len(mine), 1)
        eta = queued * mean / slots if mean is not None and queued else (0 if not queued else None)
        last = max((x[4] for x in mine if x[4] is not None), default=None)
        finish_s = None if eta is None or last is None else last + eta
        sweep_info.append((sweep, done, started, queued, slots, eta, finish_s))

    if rows or sweep_info:
        flags = {"running": "", "STALLED": "STALLED?", "killed/stopped": "killed?"}
        print("```")
        for p, t, state, r, eta, age in rows:
            print(bar_line("job", p.parent.name, r["lf"], None,
                           f"{eta_text(eta)}  {clock(eta, now)}" if eta is not None else "",
                           flags.get(state, state)))
        for sweep, done, started, queued, slots, eta, finish_s in sweep_info:
            total = done + started + queued
            m = TICKET.search(str(sweep))
            label = f"{'ticket-' + m.group(1) if m else sweep.name} ({total})"
            print(bar_line("sweep", label, done / total if total else None, f"{done}/{total} cases",
                           clock(finish_s, now) if finish_s is not None else "finish n/a"))
        print("```\n")

    if rows:
        print("| job | ticket | machine | state | substep | load factor | elapsed | ETA | finish |")
        print("|---|---|---|---|---|---|---|---|---|")
        for p, t, state, r, eta, age in rows:
            lf = f"{r['lf']:.3f}" if r["lf"] is not None else (f"TIME {r['time']:g}" if r["time"] is not None else "n/a")
            el = hms(r["wall"]) if r["wall"] else f"out idle {age:.0f} min"
            print(f"| {p.parent.name} | {t} | {host} | {state} | {r['substep']} | {lf} | {el} | {hms(eta)} | {clock(eta, now) if eta is not None else 'n/a'} |")
    for sweep, done, started, queued, slots, eta, _ in sweep_info:
        print(f"\nSweep {sweep.name}: {done} done, {started} started, {queued} queued; "
              f"queue ETA {hms(eta)} after the running cases ({slots} slot(s) seen running).")
    if procs:
        print("\nLive processes:")
        for pr in procs:
            print(f"- {pr.get('Name')} pid {pr.get('ProcessId')} since {pr.get('Start')}: {pr.get('CommandLine')}")
    print("\nOther machines: not visible from here.")


def self_test():
    beam = ("  -> SUBSTEP     9 CONVERGED. ELPS      16.0 / 7.4      LOAD FACTOR = 0.90000\n"
            "  -> SUBSTEP   102 CONVERGED. ELPS    1186.5 / 1880.2   LOAD FACTOR = 0.50000\n")
    r = parse_out(beam)
    assert (r["kind"], r["substep"], r["wall"], r["lf"], r["done"]) == ("beam", 102, 1880.2, 0.5, False), r
    assert abs(eta_seconds(r["wall"], r["lf"]) - 1880.2) < 1e-9
    solsh = (" *** LOAD STEP     1   SUBSTEP     1  COMPLETED.    CUM ITER =     10\n"
             " *** TIME =  0.500000E-01     TIME INC =  0.500000E-01\n"
             " *** LOAD STEP     2   SUBSTEP    7  COMPLETED.    CUM ITER =     40\n"
             " *** TIME =  0.350000     TIME INC =  0.1\n"
             " |                            ANSYS RUN COMPLETED                            |\n")
    r = parse_out(solsh)
    assert (r["kind"], r["substep"], r["time"], r["done"], r["lf"]) == ("ansys", "LS2/7", 0.35, True, None), r
    assert eta_seconds(None, None) is None and eta_seconds(10.0, 1.0) == 0.0
    line = bar_line("job", "beam_sy5_2x2_n20", 0.914, None, "ETA 2 min  14:32")
    assert "█" * 18 + "░" * 2 + "  91%  ETA 2 min  14:32" in line and line.startswith("job   beam_sy5_2x2_n20 "), line
    assert bar_line("sweep", "t", 0.5, "1/2 cases", "").startswith("sweep t ")
    assert "█" * 6 + "░" * 14 in bar_line("job", "x", 0.30, None, "", "STALLED?")
    assert "█" * 8 + "░" * 12 + "  5/12 cases" in bar_line("sweep", "ticket-169 (12)", 5 / 12, "5/12 cases", "16:05")
    assert "░" * 20 + "   ?%" in bar_line("job", "x", None, None, "")
    assert "█" * 20 in bar_line("job", "x", 1.0, None, "") and "█" * 19 + "░" in bar_line("job", "x", 0.999, None, "")
    assert len(bar_line("job", "n" * 90, 0.5, None, "").split("  ")[0]) <= 45
    print("self-test ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--hours", type=float, default=24, help="only .out files modified in this window")
    ap.add_argument("--stall-min", type=float, default=10)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # █ ░ on a cp1252 Windows console
    if a.self_test:
        self_test()
    else:
        report(Path(a.root).resolve(), a.hours, a.stall_min)
