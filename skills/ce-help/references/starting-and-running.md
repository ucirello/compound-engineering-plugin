# Starting out, cost, and adapting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

## Starting out

1. Follow `README.md#install` for RocketClaw on OpenCode V2.
2. Merge `"experimental": { "subagent_depth": 3 }` into your user-level `~/.config/opencode/opencode.json`. Use `opencode debug paths` or `opencode debug paths config` to find your actual global configuration directory and update the existing `opencode.json` or `opencode.jsonc` there. Preserve unrelated settings, sibling `experimental` fields, and any existing integer depth higher than `3`. Do not replace the whole file or create a competing JSON or JSONC file. The skills' nested delegation requires an effective depth of at least `3`: installing the plugin alone does not merge the package's bundled configuration into your project, and a higher-precedence configuration must not lower the depth below `3`.
3. Begin a new OpenCode session after installing or updating the plugin.
4. Run `/ce-setup` in the project. It reports optional tools and offers to create the repo config. A missing optional tool is not a failure, and only the workflows that use it need it.
5. Begin on real work: `/ce-brainstorm` for an idea, or `/ce-debug` for a bug.

## What runs cost

Name the expensive runs this user is actually making, and what reduces each one. Fetch `docs/guides/configuration.md` before naming a config key.

- Skills that dispatch several agents cost more: `ce-code-review`, `ce-doc-review`, `ce-plan`, `ce-ideate`, `ce-bakeoff`, and a full `lfg` run.
- A cross-model pass also bills the other model provider. Config can turn the automatic pass off.
- After `ce-commit-push-pr` hands off to `ce-babysit-pr`, an authorized watch runs until the PR is ready, blocked, out of budget, merged, or closed. Config can opt out. Routine factual description refreshes, clean workspace alignment to the exact verified PR head, and starting or re-arming an authorized watch need no new confirmation. Unrelated work or uncertain targets still require the workflow's safe stop. An optional rewrite outside authorized maintenance still requires approval unless explicitly requested, and declining it does not block an otherwise authorized watch. A description-only request produces a draft.
- `ce-optimize` and `ce-retune` run measured loops, so their cost grows with the number of runs.

## Adapting RocketClaw to a project

- `.rocketclaw/config.yaml` holds per-skill defaults, such as artifact format, the artifact folder, and cross-model review.
- Compound Packs are an experimental way to declare prescriptive rules, in a local folder or a shared repo, that planning grounds in and review checks work against. `ce-setup pack:<id>` scaffolds one.
- `ce-setup standards` drafts or refreshes the project's coding standards and review docs.
- A standing instruction in the project's agent instructions makes a skill run automatically at the right point. The "Make it automatic" sections of the `ce-plan`, `ce-work`, and `ce-noslop` guide pages give the wording, and `ce-setup` offers the one for `ce-compound`.
