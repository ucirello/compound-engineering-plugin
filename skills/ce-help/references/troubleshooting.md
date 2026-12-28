# Troubleshooting RocketClaw

`SKILL.md` explains how to find the source pages for `docs/` and `README.md` paths.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Check that the intended RocketClaw source is enabled in OpenCode's effective configuration (`opencode debug paths` or `opencode debug paths config`), follow the [OpenCode V2 plugin guide](https://opencode.ai/v2/docs/plugins) for how that source is loaded, and start a new session. For compatibility questions involving Claude Code, Codex, or Grok Bot marketplace installs, `docs/install/upgrading.md` documents refreshing the marketplace before updating. |
| An old copy of a skill keeps running after an update | An earlier Bun install may be shadowing the plugin. `docs/install/upgrading.md` has the cleanup command. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | OpenCode uses `/skill-name`; check that RocketClaw loaded if the command is absent. In compatibility cases, Codex uses `$skill-name`, oh-my-pi manual-only skills use `/skill:<name>`, and Devin uses the installed plugin's namespace. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Check the run's reported error and the configured route, including whether automatic cross-model review is enabled. Distinguish a missing tool, denied delegation, a rejected model override, an unavailable model, and exhausted nesting depth. If depth is the issue, check the effective setting against `references/starting-and-running.md`; a permitted reviewer using the inherited model does not satisfy a required different-model pass. `ce-setup` can check tools, and the relevant review guide explains the pass's requirements. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
