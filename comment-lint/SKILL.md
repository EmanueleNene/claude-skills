---
name: comment-lint
description: "Lint the comments in a function, file, or diff: sort each comment as tautology, stale, excuse, or why, delete the tautology and stale ones, and report the rest. Use for /comment-lint, 'lint the comments', 'clean up comments in X', or 'which comments are useless' (a question gets a report, no edits). Broader readability work belongs to simplify."
---

# Comment Lint

Go through every comment in the target and keep only the ones that tell the reader something the code cannot.

**Project rules first.** Read `CLAUDE.md`, `AGENTS.md`, and `CONTRIBUTING.md` if present, and, if the repo has a `PROJECT-MANAGEMENT/` folder, `working_principles.md` and `naming_convention.md` in it (they may sit in subfolders). Their rules win over this skill.

## Target

- A named function, class, or file: lint that.
- Nothing named: lint comments on the lines changed in `git diff HEAD`, in untracked files (`git ls-files -o --exclude-standard`), and any comment right next to a changed line whose claim the change may have broken. Nothing there: say so and ask what to lint.
- Never lint the whole repo unless the user asks.

Real comments only: `#`, `//`, `/* */`, `!`, `%` and the like, never those characters inside strings or operators (`!=`, `x % y`, `"https://"`).

Never touch, even if they look like comments: docstrings, API doc comments (`/** */`, `///`, Go/Rust doc comments), license and SPDX headers, shebangs (`#!`), encoding lines (`coding:`), and anything a tool reads (`# noqa`, `# type: ignore`, `# pragma:`, `# fmt:`, `# doctest:`, `// eslint-`, `// @ts-`, `//go:`, `/* fallthrough */`, `!$omp`, `!DIR$`, `%#ok`, `# syntax=`, `% !TEX`).

## Categories

Read the code around each comment, then put it in one category:

| Category | Test | Example |
|---|---|---|
| **Tautology** | Delete it: does the reader lose anything? No. | `i += 1  # increment i` |
| **Stale** | It names code, values, or behavior that no longer exist or no longer match. | `# retries 3 times` above `retries=5` |
| **Excuse** | It admits a hack, limit, or TODO. | `# hack: hardcoded path`, `# TODO fix`, `# shortcut: ...` |
| **Why** | It gives a reason, a constraint, an outside fact, or a sample of outside input the code cannot show. | `# LaTeX also writes .out files` |

When you are unsure between Tautology and Why, pick Why. Deleting a useful reason costs more than keeping a redundant line.

Commented-out code is Stale (git keeps the history). A formula or sample inside a Why comment (`# exact form: u = sin(pi * x)`) is not commented-out code.

An Excuse whose claim is false everywhere the value goes is Stale: `# TODO fix overflow` on a Python int that never reaches NumPy, ctypes, or an outside solver.

## Actions

| Category | Action |
|---|---|
| Tautology | Delete. |
| Stale | Delete. If it also holds a reason that is still true, rewrite it to that reason only (not to a restatement of the code) and report `rewrote`. |
| Excuse starting `shortcut:` or `ponytail:` | Keep. `/ponytail-debt` tracks it. If it has no upgrade trigger, note `no-trigger` in the report. |
| Other Excuse (`hack`, `TODO`, `fix later`) | Keep, and in the report propose rewriting it as `shortcut: <limit>, <when to upgrade>` or opening a ticket with `create-ticket`. Do not open a ticket unless the user says yes. |
| Why | Keep as is. |

How to delete:

- Whole-line comment: delete the line. Leave blank lines alone: the file's spacing style (for example PEP 8's two blank lines before a top-level `def`) wins.
- Inline comment (`code  # note`, `code /* note */ more`): delete the comment and the space before it; keep the code, and keep a space where two tokens would merge.
- Multi-line `/* ... */`: delete the whole block or none of it. Never break a `\` line continuation.

Edit with the Edit tool, not a script: it keeps line endings and encoding. Note the file's line endings (CRLF or LF) first and check them after. If they changed, undo only your own edits (never `git checkout`: the file may hold the user's uncommitted work), then stop and report.

## Process

1. Find the target and list every comment with its `file:line`.
2. Sort each one, checking Stale claims with grep or by reading the code.
3. If the user only asked a question ("which comments are useless?"), skip to the report and mark actions as `proposed`. Otherwise apply the deletions and rewrites. Change nothing except comments.
4. Check your own edits (the Edit tool results, not the whole `git diff`, which may hold the user's work): only comments changed. Run the project's lint and tests if they exist and are fast. If a deleted commented-out line was the only mention of an import, report that import as unused.
5. Report:

```
file:line   category   action    comment (short)
ticket_facts.py:115  Why        kept      closed and merged: not a row
eta.py:103           Excuse     kept      shortcut: sibling folder counts as queued (no-trigger)
...
Deleted N, rewrote M, kept K. Lines removed: L.
Excuses to decide: <list, or "none">
```
