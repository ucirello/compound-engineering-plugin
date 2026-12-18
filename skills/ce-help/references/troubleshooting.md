# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | In OpenCode V2, check the configured `plugins` entry and whether it pins an older release; see `README.md#opencode`. After an update, restart OpenCode and start a new session. For legacy marketplace installs, refresh the marketplace before updating; `docs/install/upgrading.md` has the commands for Claude Code, Codex, and Grok Bot. |
| An old copy of a skill keeps running after an update | An earlier Bun install may be shadowing the plugin. `docs/install/upgrading.md` has the cleanup command. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | OpenCode uses `/skill-name`. Codex uses `$skill-name`. On oh-my-pi, a manual-only skill needs `/skill:<name>`. Devin uses `/<installed-plugin-namespace>:<skill>`. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Use the run's reported error to distinguish delegation permission, model override permission or route availability, nesting depth, and a missing tool. Explicit reviewer dispatch in a loaded skill suffices when the host permits user- or skill-requested delegation. Suitable inherited-model reviewers can still run when overrides are forbidden; they do not replace a required different-model pass, which remains incomplete. See `references/starting-and-running.md` for OpenCode's depth setting, the `ce-pov` guide for peer requirements, and `docs/guides/configuration.md` for the switch that can disable automatic review. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
