# Starting out, cost, and adapting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

## Starting out

1. Follow `README.md#opencode` to add RocketClaw to the `plugins` array in OpenCode V2.
2. Before running RocketClaw workflows, merge `"experimental": { "subagent_depth": 3 }` into the **user-level** OpenCode config. Use `opencode debug paths` or `opencode debug paths config` to locate it. Edit the existing `opencode.json` or `opencode.jsonc` in place, preserving unrelated settings, other `experimental` fields, and any higher integer depth. If neither file exists, create just one in the user config directory. The plugin package's bundled configuration does not merge into consuming projects; check that higher-precedence config does not lower the effective depth below `3`.
3. Restart OpenCode after installing, updating, or changing configuration. RocketClaw registers its skills and slash commands directly.
4. Run `/ce-setup` in the project. It reports optional tools and offers to create the repo config. A missing optional tool is not a failure, and only the workflows that use it need it.
5. Begin on real work: `/ce-brainstorm` for an idea, or `/ce-debug` for a bug.

## What runs cost

Name the expensive runs this user is actually making, and what reduces each one. Fetch `docs/guides/configuration.md` before naming a config key.

- Skills that dispatch several agents cost more: `ce-code-review`, `ce-doc-review`, `ce-plan`, `ce-ideate`, `ce-bakeoff`, and a full `lfg` run.
- A cross-model pass also bills the other model provider. Config can turn the automatic pass off.
- After `ce-commit-push-pr` hands off to `ce-babysit-pr`, a standing watch runs until the PR is ready, blocked, out of budget, merged, or closed. Config can opt out of that handoff.
- `ce-optimize` and `ce-retune` run measured loops, so their cost grows with the number of runs.

## Adapting RocketClaw to a project

- `.rocketclaw/config.yaml` holds per-skill defaults, such as artifact format, the artifact folder, and cross-model review.
- Compound Packs are an experimental way to declare prescriptive rules, in a local folder or a shared repo, that planning grounds in and review checks work against. `ce-setup pack:<id>` scaffolds one.
- `ce-setup standards` drafts or refreshes the project's coding standards and review docs.
- A standing instruction in the project's agent instructions makes a skill run automatically at the right point. The "Make it automatic" sections of the `ce-plan`, `ce-work`, and `ce-noslop` guide pages give the wording, and `ce-setup` offers the one for `ce-compound`.
