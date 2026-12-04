# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Check that the OpenCode V2 plugin entry points to the intended RocketClaw release, then start a new session. Consult `README.md#install` for the RocketClaw entry and the [OpenCode plugin docs](https://opencode.ai/v2/docs/plugins) for how OpenCode loads it. |
| An old copy of a skill keeps running after an update | Check whether an older local skill copy shadows the plugin registration. For a legacy Bun installation, see `docs/install/upgrading.md` for the applicable cleanup command. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | OpenCode uses `/skill-name`. In compatible installations on other hosts, Codex uses `$skill-name`, oh-my-pi uses `/skill:<name>` for manual-only skills, and Devin uses `/<installed-plugin-namespace>:<skill>`. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Check the run's report for a disabled route, a missing tool, a delegation denial, a model-selection restriction, or exhausted nesting depth. `ce-setup` reports missing tools, and the `ce-pov` guide page lists what peers need. Config can turn the automatic review pass off, so check `docs/guides/configuration.md`. An inherited-model peer does not substitute for a required different-model pass. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
