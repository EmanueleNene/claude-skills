"""Which code a proof-table row ran on: the value for its Commit cell.

Usage:  python code_state.py [--exclude <path> ...] [--exe <program>]
        python code_state.py --self-test
Prints HEAD's object ID when the working code matches HEAD, else <HEAD>+<tree>.
The tree contains tracked and unignored new files as Git would stage them.
--exclude uses literal files or directories and takes their contents from HEAD.
--exe appends the program's SHA-256. Uses a temporary index and stores Git objects.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def git(*args, env=None):
    result = subprocess.run(
        ["git", *args], check=True, capture_output=True, encoding="utf-8", env=env,
    )
    return result.stdout.rstrip("\r\n")


def code_state(exclude=(), exe=None):
    head = git("rev-parse", "HEAD")
    root = git("rev-parse", "--show-toplevel")
    excluded = []
    for path in exclude:
        try:
            relative = os.path.relpath(path, root)
        except ValueError:  # Paths on a different Windows drive are outside the tree.
            continue
        if relative == os.pardir or relative.startswith(os.pardir + os.sep):
            continue
        if relative == os.curdir:
            raise ValueError("--exclude cannot name the repository root")
        excluded.append(relative.replace(os.sep, "/"))

    with tempfile.TemporaryDirectory() as tmp:
        index = os.path.join(tmp, "index")
        env = {**os.environ, "GIT_INDEX_FILE": index}
        real_index = Path(git("rev-parse", "--git-path", "index"))
        if real_index.exists():
            shutil.copy2(real_index, index)
        else:
            git("read-tree", head, env=env)
        if excluded:
            # An add exclusion alone leaves already staged evidence in the copied index.
            git("reset", "-q", head, "--", *(":(top,literal)" + p for p in excluded), env=env)
        git("add", "-A", "--", ":/", *(":(top,literal,exclude)" + p for p in excluded), env=env)
        tree = git("write-tree", env=env)
    state = head if tree == git("rev-parse", f"{head}^{{tree}}") else f"{head}+{tree}"
    if exe:
        digest = hashlib.sha256()
        with open(exe, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                digest.update(chunk)
        state += ", exe " + digest.hexdigest()
    return state


def self_test():
    old = os.getcwd()
    # Git hooks can export paths into the calling repository, including GIT_INDEX_FILE.
    inherited = {
        name: os.environ.pop(name)
        for name in git("rev-parse", "--local-env-vars").splitlines()
        if name in os.environ
    }
    with tempfile.TemporaryDirectory() as repo:
        os.chdir(repo)
        try:
            git("init", "-q", "--template=")
            code = Path("code.f")
            plan = Path("docs with spaces") / "plan [1].md"
            plan.parent.mkdir()
            code.write_bytes(b"x = 1\n")
            plan.write_bytes(b"| row |\n")
            git("add", "-A")
            tree = git("write-tree")
            head = git("-c", "user.name=t", "-c", "user.email=t@t", "commit-tree", tree, "-m", "base")
            git("update-ref", "HEAD", head)
            excluded_paths = [str(plan), "runs"]
            assert code_state() == head, "clean tree"

            plan.unlink()
            Path("runs").mkdir()
            Path("runs/out.txt").write_bytes(b"3.1e-9\n")
            git("add", "-A")
            plan.write_bytes(b"| row | PASS |\n")
            index = Path(git("rev-parse", "--git-path", "index"))
            staged = index.read_bytes()
            assert code_state(excluded_paths) == head, "filling the table changes nothing"
            assert code_state() != head, "an unexcluded plan edit counts"
            assert index.read_bytes() == staged, "real index untouched"

            os.chdir(plan.parent)
            other_plan = Path("plan 1.md")
            other_plan.write_bytes(b"other file\n")
            literal_state = code_state([plan.name, "../runs"])
            assert git("diff", "--name-only", head, literal_state.split("+")[1]) == "docs with spaces/plan 1.md"
            other_plan.unlink()
            assert code_state([str(Path.cwd() / plan.name), "../runs"]) == head
            os.chdir(repo)

            code.write_bytes(b"x = 22\n")
            edited_state = code_state(excluded_paths)
            Path("new.f").write_bytes(b"y = 1\n")
            added_state = code_state(excluded_paths)
            assert edited_state.startswith(head + "+") and added_state.startswith(head + "+")
            edited_tree = edited_state.split("+")[1]
            added_tree = added_state.split("+")[1]
            assert git("diff", "--name-only", edited_tree, added_tree) == "new.f", "snapshots diff"

            Path("prog.exe").write_bytes(b"\0")
            executable_state = code_state(excluded_paths + ["prog.exe"], exe="prog.exe")
            assert executable_state == added_state + ", exe " + hashlib.sha256(b"\0").hexdigest()
        finally:
            os.chdir(old)
            os.environ.update(inherited)
    print("self-test ok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--exclude", nargs="*", default=[], help="plan and evidence paths, relative to the current directory")
    parser.add_argument("--exe", help="program the row ran")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(code_state(args.exclude, args.exe))
