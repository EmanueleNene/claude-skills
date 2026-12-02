---
name: prove-it
description: Prove the claims in a plan from recorded evidence. Use after a build, when the user asks to prove the work, or when review or merge verification needs current proof.
---

# Prove It

**Project rules first.** If the repo has a `PROJECT-MANAGEMENT/` folder, read its `README.md` (none: list the folder) and every file there on running, testing, or judging results before anything else; those rules win over this skill.

## 1. Get the table

Use the plan's validation ladder (`plan-change`) as the proof table. Without a plan, save a table with the same columns and show one row per claim before running the checks. Work on all rows unless the caller names specific rows. Changes to a pre-registered result or tolerance need the user's OK and a dated note in the row.

Done when the rows in scope each have a check, pre-registered expected result, and evidence path.

## 2. Check for reusable evidence

From the repo root, get the current state with `python <skill-dir>/scripts/code_state.py --exclude "<plan>" "<evidence path>" ...`. Use the same exclusions for every row, limited to the plan and all generated evidence paths. The label is `<HEAD>` or `<HEAD>+<tree>`. For a compiled row, add `--exe "<program>"` to capture its SHA-256. Verify inputs outside the snapshot, such as ignored data, toolchain versions, and dirty submodule contents, against the run record.

Reuse a recorded result if the saved evidence supports it under the current check and expected result, and the recorded code, inputs, and executable still match. When the Git state differs, a PASS can **carry** if the row lists all its Git dependencies (including build inputs, tests, and data) and `git --literal-pathspecs diff --quiet --ignore-submodules=none <old> <current> -- <dependency paths>` exits 0. For the diff, take the Git ID after `+` if present, or the commit ID otherwise, omitting the executable suffix. A detached checkout can verify a preserved executable at its saved path if its build inputs and toolchain still match. Keep the original Commit and mark `PASS (carried)`. A row whose previous evidence cannot be reused is **stale**.

Done when each row in scope has a reusable result or is queued for a run.

## 3. Run and record

Process queued rows in ladder order. During review or live verification, defer known long runs unless they fit the caller's stated validation budget. Follow matching runs already in progress when they fit the budget. Use `eta` to monitor ANSYS jobs. Rebuild stale executables before running affected checks.

At the evidence path, save the command, full output (including stderr), exit code, and run identity (Commit and any external inputs needed for step 2). Capture the identity before the check and verify it after. Preserve earlier records when replacing evidence. Put the measured result in **Got** and the run identity from `code_state.py` in **Commit**. Evaluate numeric tolerances with the check or a script. Use `review-results` for simulations, sweeps, and benchmarks. Record `PASS` when the evidence meets the expected result, `FAIL` when the check ran and missed it, or `BLOCKED: <reason>` when a current check could not finish or its evidence could not be tied to the run. Use `—` for unavailable Got and Commit values.

Done when every row in scope has a status and every PASS or FAIL links to its run evidence.

## 4. Report

Refresh the code state and check any rows affected by a change during the run using step 2. First line is `PROVEN <n>/<n> at <state>` when every row in scope has a current or carried PASS, or `NOT PROVEN: <k> FAIL, <m> BLOCKED at <state>` otherwise. Append the selected row numbers if the scope is partial. Save the updated table to its original file by default, or to the caller's report path for live verification. Show the table and the next action. After proving a build's full table, hand off to `quick-review`. Return failures to the caller with the evidence. After two failed fixes on one row, use `investigate` to test the premise before another fix.

Done when the verdict accounts for every row in scope against the reported state.
