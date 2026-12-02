# Troubleshooting RocketClaw

Resolve `docs/` and `README.md` in the RocketClaw package or source checkout as described in `SKILL.md`.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Verify which RocketClaw package OpenCode loads, following the [OpenCode V2 plugin guide](https://opencode.ai/v2/docs/plugins). Check user and project configuration for stale or duplicate plugin and skill sources. Restart the OpenCode server and start a fresh session in the target project after correcting the source. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | Use `/skill-name` and confirm that the command appears in the current OpenCode session. If it is missing, check that RocketClaw loaded in the target project. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A delegated step did not start | Check the run report, OpenCode delegation permissions and policies, and the effective `experimental.subagent_depth`. RocketClaw's nested workflows need depth `3` in user-level OpenCode config; a model override cannot grant permission or raise the depth. See `references/starting-and-running.md`. |
| A cross-model pass or oracle peer did not run | The run's report says why. `ce-setup` reports missing tools, and the `ce-pov` guide page lists what peers need. Config can also turn the automatic review pass off, so check `docs/guides/configuration.md`. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` sets the location for RocketClaw artifact folders. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
