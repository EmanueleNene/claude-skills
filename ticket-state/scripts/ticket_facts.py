"""Read-only facts per ticket: local folder, GitHub issue, branches, merge state, worktree, last activity.

Usage:  python ticket_facts.py --root <repo> [N]      (no N = every ticket not CLOSED-and-merged)
        python ticket_facts.py --self-test
Prints one JSON object per ticket. Never writes to git, GitHub or the disk.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

STALE_DAYS = 7
# shortcut: branch prefixes this repo uses before "/<N>-"; add one when a new prefix appears
PREFIXES = "feat|fix|validation|prototype|chore|closeout|baseline|latex|artem-pr"


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()


def numbers_in(name):
    """Ticket numbers named in a branch or folder: 'ticket-186_x' and 'artem-pr/186-y' -> {186}."""
    return {int(n) for n in re.findall(rf"(?:^|ticket-|(?:^|/)(?:{PREFIXES})/)(\d+)(?=[_-]|$)", name)}


def origin_repo(root):
    """'https://gitr.sys.kth.se/emadal/FibNet_Emanuele.git' -> ('gitr.sys.kth.se', 'gitr.sys.kth.se/emadal/FibNet_Emanuele')."""
    m = re.search(r"(?:https?://|@)([^/:]+)[/:]([^/]+/[^/]+?)(?:\.git)?$", git(root, "remote", "get-url", "origin"))
    if not m:
        sys.exit("no origin remote: cannot tell which issue tracker to read")
    return m.group(1), f"{m.group(1)}/{m.group(2)}"


def issues(root):
    host, repo = origin_repo(root)
    env = dict(os.environ, GH_HOST=host)
    out = subprocess.run(["gh", "issue", "list", "-R", repo, "--state", "all", "--limit", "2000",
                          "--json", "number,title,state,closedAt,updatedAt"],
                         capture_output=True, text=True, env=env)
    if out.returncode:
        sys.exit(f"gh failed: {out.stderr.strip()}")  # no guessing issue state
    return {i["number"]: i for i in json.loads(out.stdout)}


def folders(root):
    found = {}
    for base, pat in (("work", r"ticket-(\d+)[_-]"), ("latex-tickets", r"(\d+)_")):
        d = root / base
        if d.is_dir():
            for f in d.iterdir():
                m = re.match(pat, f.name)
                if f.is_dir() and m:
                    found.setdefault(int(m.group(1)), []).append(f)
    return found


def last_change(folder):
    newest = 0.0
    for dirpath, _d, files in os.walk(folder):
        for f in files:
            try:
                newest = max(newest, os.stat(os.path.join(dirpath, f)).st_mtime)
            except OSError:
                pass
    return newest


def facts(root, main, wanted):
    iss, fold = issues(root), folders(root)
    wt = {}
    path = None
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = line[9:]
        elif line.startswith("branch refs/heads/"):
            wt[line[18:]] = path
    refs = git(root, "for-each-ref", "--format=%(refname:short) %(committerdate:unix)",
               "refs/heads", "refs/remotes/origin").splitlines()
    branches = {}
    for line in refs:
        name, stamp = line.rsplit(" ", 1)
        for n in numbers_in(name):
            branches.setdefault(n, []).append((name, int(stamp)))

    closes = {int(n) for n in re.findall(r"(?i)\bclose[sd]? #(\d+)\b", git(root, "log", main, "--format=%B"))}
    nums = {wanted} if wanted else ({n for n, i in iss.items() if i["state"] == "OPEN"} | set(fold) | set(branches))
    leftover = []
    for n in sorted(nums):
        brs = []
        for name, stamp in branches.get(n, []):
            merged = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", name, main]).returncode == 0
            behind, ahead = git(root, "rev-list", "--left-right", "--count", f"{main}...{name}").split()
            brs.append({"branch": name, "merged": merged, "ahead": int(ahead), "behind": int(behind),
                        "worktree": wt.get(name.removeprefix("origin/")), "last_commit_days": round((time.time() - stamp) / 86400, 1)})
        i = iss.get(n)
        dirs = fold.get(n, [])
        updated = time.mktime(time.strptime(i["updatedAt"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone if i else 0
        newest = max([last_change(d) for d in dirs] + [s for _, s in branches.get(n, [])] + [updated])
        idle = round((time.time() - newest) / 86400, 1) if newest else None
        state = i["state"] if i else "NO-ISSUE"
        all_merged = all(b["merged"] for b in brs)
        if state == "CLOSED":
            verdict = "CLOSED" if all_merged else "CLOSED-unmerged-work"
        elif n in closes and all(b["ahead"] == 0 for b in brs):
            verdict = "DONE-not-closed?"  # main has "Closes #N" but issue open: confirm from README
        else:
            verdict = "OPEN-active" if idle is not None and idle <= STALE_DAYS else "OPEN-stale"
        if not wanted and verdict == "CLOSED":
            if brs:
                leftover.append(n)
            continue  # closed and merged: not a row in the list
        yield {"ticket": n, "verdict": verdict, "issue": state, "title": i["title"] if i else None,
               "closed": i.get("closedAt") if i else None, "folders": [str(d) for d in dirs],
               "closes_on_main": n in closes, "branches": brs, "idle_days": idle}
    if leftover:
        yield {"closed_and_merged_with_branches_left": leftover}


def self_test():
    assert numbers_in("ticket-186_port-artem-debonding") == {186}
    assert numbers_in("origin/artem-pr/186-debond-fixes") == {186}
    assert numbers_in("fix/96-solid186-clamp") == {96}
    assert numbers_in("validation/99-elastic-multicontact-solid186") == {99}
    assert numbers_in("ticket-134-stacked-fibers") == {134}
    assert numbers_in("latex-journal") == set()
    assert numbers_in("paper/2-multiscale-model") == set()
    assert numbers_in("origin/latex/ticket-157_x") == {157}
    print("self-test ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ticket", nargs="?", type=int)
    ap.add_argument("--root", default=".")
    ap.add_argument("--main", default="main")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
    else:
        for row in facts(Path(a.root).resolve(), a.main, a.ticket):
            print(json.dumps(row))
