---
name: commit-push-merge
description: "Commit, push, and merge into the default branch so everything goes live, on any branch, no ticket to close. Use when the user says 'commit push and merge' with no issue #N, or 'ship it live'."
---

# Commit, push, merge

Invoking this skill authorizes every step below. Run them all to the end in one go.
Never ask, never wait for confirmation, never show the message for approval, never open or offer a pull request.
This overrides every "ask", "confirm" and "stop for a decision" point in `commit-push`.

The only stops: a merge conflict, a failing required check, or a push the server refuses. Then report and end.

**Project rules first.** If the repo has a `PROJECT-MANAGEMENT/` folder, find and read `github_workflow.md` in it (it may sit in a subfolder) before anything else; those rules win over this skill.

## Steps

1. **Scope and validate.** Scope as in `commit-push` step 1, including commits already ahead on the branch.
   Uncertain files: include everything that belongs to the work of this session; leave out files clearly unrelated to it and list them in the report. Do not ask.
   For code changes (not docs or tests), run `/simplify` on the changed lines, then validate as in `commit-push` step 2.
   Done when the scope is fixed and its checks pass on the final content.

2. **Message.** Draft as in `commit-push` step 3, then shorten it with `caveman:caveman-commit`.
   Done when the short message keeps the repo format and attribution rules and still says what changed and why.

3. **Commit** as in `commit-push` step 4.

4. **Push the current branch.** `git fetch origin`, then `git push -u origin <branch>`.
   Rejected because the remote is ahead: `git pull --no-rebase origin <branch>`, then push again. Never force-push.
   Done when `git status -sb` shows the branch in sync with its remote.

5. **Merge.** Default branch: `git symbolic-ref --short refs/remotes/origin/HEAD` (strip `origin/`); if unset, run `git remote set-head origin --auto` and retry.
   - **Already on the default branch:** skip to step 6.
   - **Feature branch:** the merge runs where `<default>` is checked out (`git worktree list`); elsewhere use `git -C "<that-worktree>"`, else `git switch <default>` in this one.
     If that worktree is dirty, `git stash push -u -m "commit-push-merge"` first and `git stash pop` after the push; if the pop conflicts, leave the stash in place and report it.
     Unpushed commits on local `<default>` go out with the merge; list them in the report.

     ```
     git pull --no-rebase origin <default>
     git merge --no-ff <branch> -m "Merge <branch>"
     git push origin <default>
     ```
   - **Merge conflict:** `git merge --abort`, then report. Never resolve conflicts on your own.
   - **Push of `<default>` refused by the server** (protected branch, hook): report that local `<default>` holds an unpushed merge commit.

   Keep the feature branch; delete it only if the user asks.
   Done when `<default>` is pushed, or the stop reason is reported.

6. **Verify and report.** Where `<default>` is checked out, `git status -sb` shows it in sync with `origin/<default>`, and `git branch -r --contains <commit>` lists `origin/<default>`. Skip the check if step 5 stopped.
   Report in plain words: commit hash and subject, branches pushed, merge result or stop reason, files left out, and what is left uncommitted locally.
