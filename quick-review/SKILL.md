---
name: quick-review
description: "Quick mid-work review of a diff on Codex (Astra, medium effort), falling back to Agy (Gemini Carbon medium), sparing Claude usage: bugs, simplify, yagni, as a short table plus a preview patch; edits only on approval, never commits. Use when the user wants a fast check or second look at work in progress, or before continuing on a risky edit."
---

# Quick Review

A fast look while the work is still moving. **Codex** (Astra, medium effort) does the review, with **Agy** (`gemini-4-carbon-medium`) as fallback, so it spends their quota, not Claude usage; the parent only relays, previews, and applies. Nothing touches the files until the user says go. For the full end-of-work gate and shipping, the user runs `/no-mistake`.

**Project rules first.** If the repo has a `PROJECT-MANAGEMENT/` folder, read its `README.md` (none: list the folder), `working_principles.md`, and every file there that bears on this diff before anything else; those rules win over this skill, and every reviewer prompt includes them.

## 1. Fix the target

User-given paths or range, else uncommitted work (`git diff HEAD` plus untracked files), else the last commit.

Done when the target is a concrete file/line list. Empty target (no diff and no untracked files): stop and say so.

## 2. Review with Codex, else Agy

Check `command -v codex` and `command -v agy`, and take a **fingerprint** of the working tree:

```bash
{ git status --porcelain; git diff HEAD; git ls-files -o --exclude-standard -z | xargs -0 -r git hash-object; } 2>/dev/null | git hash-object --stdin
```

Run from the repo root. **Codex** first, on the Astra slug from the local catalog (none: drop `-m` and Codex uses its default), effort forced to medium for this run only:

```bash
ASTRA=$(grep -io '"slug": *"[^"]*astra[^"]*"' ~/.codex/models_cache.json | head -1 | cut -d'"' -f4)
OUT=$(mktemp)
timeout 20m codex exec ${ASTRA:+-m "$ASTRA"} -c model_reasoning_effort=medium -s read-only --ephemeral -o "$OUT" "<prompt>" </dev/null && cat "$OUT"
```

Without `codex`, or when it fails (nonzero exit, empty output), run **Agy** with the same prompt (the timeout turns a stalled run into a failure):

```bash
agy -p "<prompt>" --model gemini-4-carbon-medium --print-timeout 20m </dev/null
```

Without either, or when both fail, a `haiku` subagent (`model: haiku`) runs the same prompt. Name the engine that ran, and why any fallback happened, in the preview.

The prompt carries:

- How to see the diff (the git command for the step 1 target), the target file list, and that untracked files are read in full.
- Read-only: edit nothing, propose only.
- Three lenses: **Correct** (wrong, unsafe, or untested; flag `BUG`), **Simplify** (a name, branch, or expression a reader decodes slower than needed), **YAGNI** (a line, option, or abstraction nothing uses; deletion beats extraction).
- Findings that trace to the target only; behavior changes only for `BUG`s.
- Output: one line per finding `file:start-end (symbol) | lens | problem with its failure path (input or state -> wrong result) | fix | check that proves it`, `BUG`s first, then one unified diff of all proposed edits with each hunk tagged by its finding number.

Keep Agy's `--mode plan` and `--dangerously-skip-permissions` off the command: plan mode writes a plan file instead of answering. Retake the fingerprint after each engine returns or fails, before launching the next; if it changed, stop and show the user `git status` and `git diff HEAD` (do not revert: the tree holds uncommitted user work).

Done when the findings and diff are back and the fingerprint is unchanged.

## 3. Preview

Two readers: the user has ADHD and scans the table; an agent applying a row later works from its detail block and hunk alone. Row numbers tie them together. Show only this:

1. **First line:** `<N> findings, <B> bugs - reply "go", "go 1,3", or "skip"` (on 0 findings, output `0 findings, 0 bugs`, add the engine line if a fallback ran, and stop without waiting for `go`).
2. **One table**, `BUG`s first. Number every finding once, `1..N`, in table order; the table keeps those numbers. At most 5 rows per lens; past that, one row `+N more <lens> (#a-#b)` naming the hidden numbers, which still get detail blocks and hunks below:

   | # | Where | Lens | Problem | Fix |
   |---|-------|------|---------|-----|
   | 1 | `src/auth.ts:42` | BUG | null token crashes login | guard `token` |

   `Where` is a clickable `file:line`. `Problem` and `Fix` are at most 8 words each.
3. **Detail for agents**, under a `---` rule: per finding (including `+N more` items), `#<row> <lens> - <file>:<start>-<end> (<symbol>)`, then `Problem:` with the failure path (input or state -> wrong result) and `Check:` with the command or test that proves the fix. The fix itself is the row's hunk below.
4. **The preview**: one `diff` block, each hunk preceded by a `# <row>` comment line so the user can pick rows. Drop hunks outside the target. Check each tracked-file hunk individually (with its file header, reviewer tags and `# <row>` lines stripped) via `git apply --check`; read untracked-file hunks against the file. Mark any hunk that does not fit.

Name the fallback engine and reason in one line under the table if Codex did not run. No preamble, no closing line.

Done when the user has the table and the preview. Stop and wait.

## 4. Apply on go

Apply only what the user accepts (all, a subset, or none), as direct edits to the current file contents. Run the smallest validation command (tests, build) if one exists, and report it.

Done when the accepted edits are in and validation is reported. Commit and push are the user's next call.
