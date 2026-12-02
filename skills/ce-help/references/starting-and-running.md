# Starting out, cost, and adapting RocketClaw

Resolve `docs/` and `README.md` in the RocketClaw package or source checkout as described in `SKILL.md`.

## Starting out

1. Follow the RocketClaw `README.md` and the [OpenCode V2 plugin guide](https://opencode.ai/v2/docs/plugins) for installation.
2. To enable nested delegation, set `experimental.subagent_depth` to `3` in user-level `~/.config/opencode/opencode.json` or `opencode.jsonc`. Merge the setting into the existing file. RocketClaw's bundled configuration does not set this value for consuming projects. OpenCode permissions and policies still govern delegation. See [OpenCode V2 configuration](https://opencode.ai/v2/docs/config#subagent-depth).
3. Start a fresh OpenCode session in the project after installation or an update; restart the running OpenCode server if it has not picked up plugin or configuration changes.
4. Run `/ce-setup` in the project. It reports optional tools and offers to create the repo config. A missing optional tool matters only for workflows that use it.
5. Begin on real work: `/ce-brainstorm` for an idea, or `/ce-debug` for a bug.

## What runs cost

Name the expensive runs this user is actually making, and what reduces each one. Fetch `docs/guides/configuration.md` before naming a config key.

- Skills that delegate to several OpenCode subagents cost more: `ce-code-review`, `ce-doc-review`, `ce-plan`, `ce-ideate`, `ce-bakeoff`, and a full `lfg` run.
- A cross-model pass also bills the other model provider. Config can turn the automatic pass off.
- After `ce-commit-push-pr` hands off to `ce-babysit-pr`, a standing watch runs until the PR is ready, blocked, out of budget, merged, or closed. Config can opt out of that handoff.
- `ce-optimize` and `ce-retune` run measured loops, so their cost grows with the number of runs.

## Adapting RocketClaw to a project

- `.rocketclaw/config.yaml` holds per-skill defaults, such as artifact format, the artifact folder, and cross-model review.
- Use RocketClaw's configuration for workflow model choices and cross-model review intent. OpenCode agent model overrides control the model a selected agent uses where the workflow permits an override; they do not enable delegation or increase its depth.
- Compound Packs are an experimental way to declare prescriptive rules, in a local folder or a shared repo, that planning grounds in and review checks work against. `ce-setup pack:<id>` scaffolds one.
- `ce-setup standards` drafts or refreshes the project's coding standards and review docs.
- A standing instruction in the project's agent instructions makes a skill run automatically at the right point. The "Make it automatic" sections of the `ce-plan`, `ce-work`, and `ce-noslop` guide pages give the wording, and `ce-setup` offers the one for `ce-compound`.
