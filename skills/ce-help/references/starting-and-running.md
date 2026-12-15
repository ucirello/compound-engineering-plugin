# Starting out, cost, and adapting RocketClaw

See `SKILL.md` for how to locate the documentation for the installed release.

## Starting out

1. Follow the RocketClaw `README.md` to install the OpenCode plugin.
2. Use `opencode debug paths` (or `opencode debug paths config`) to locate the existing user-level `~/.config/opencode/opencode.json` or `opencode.jsonc`. Merge `experimental.subagent_depth` of at least `3` into that file, preserving unrelated settings, other `experimental` keys, and any higher integer already set. If neither file exists, create one; do not create competing files. Installing the plugin or relying on its bundled config alone does not set this in consuming projects. Ensure higher-precedence configuration does not lower the effective depth below `3`. Begin a new OpenCode session after installing, updating, or changing the setting.
3. Run `ce-setup` in the project. It reports optional tools and offers to create the repo config. A missing optional tool is not a failure, and only the workflows that use it need it.
4. Begin on real work: `ce-brainstorm` for an idea, or `ce-debug` for a bug.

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
