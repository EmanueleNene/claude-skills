# Brief: proof workflow (user-approved 2026-12-01, stages 4-8 wired 2026-12-02)

The user's workflow: plan -> build -> run -> before review -> commit -> review -> live -> learn.
Skills stack ("superimposed", user) and each names the next. `delivery-pipeline` stays a separate track.

| Stage | Skill | Proof link |
|---|---|---|
| plan | `plan-change` | validation ladder = proof table; expected results pre-registered |
| build | direct, or `python-to-fortran` | oracle -> golden cases -> port -> parity gate |
| run | `prove-it` | fills Got / Commit / Status from evidence |
| before review | `quick-review` | fixes can make evidence stale |
| commit | `commit-push` | publishes the selected content with validation evidence |
| review | `no-mistake` | `prove-it` checks the baseline and fixes within the review budget |
| live | `close-ticket` | proof table in the issue comment, then `prove-it` on the pushed default commit in a detached worktree |
| learn | retro | see below |

For commit then review, run `/commit-push`, then `/no-mistake` on `<default>..HEAD`. Its fixes land in a second commit.
When invoked before commit, `no-mistake` reviews first and hands green work to `commit-push` and then `close-ticket` if authorized.

Self-audit (the user's "before review"): `prove-it` checks evidence inside `no-mistake`, its Lean reviewer handles simplification,
and `python-to-fortran` step 6 marks temporary oracle artifacts. Run `comment-lint` by hand.

Learn: retro is user-only (`disable-model-invocation`). The user types `/mattpocock-skills:retro`, or the agent
reads the newest `~/.claude/plugins/cache/claude-plugins-official/mattpocock-skills/*/skills/engineering/retro/SKILL.md`
(`sort -V | tail -1`) and follows it. Proposals only, applied with the user's OK; never edit `synced/`.

Not wired: `commit-push-merge` (live with no ticket) has no proof step. Codex keeps its own older
`close-ticket` copy in `~/.agents/skills` and has no link to `prove-it` or `python-to-fortran`.
