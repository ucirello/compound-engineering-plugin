# Troubleshooting RocketClaw

See `SKILL.md` for how to locate the documentation for the installed release.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Check the RocketClaw plugin entry in the active OpenCode configuration against the release's `README.md`, then start a new session. |
| An old copy of a skill keeps running after an update | Check for an older plugin entry or a separately installed copy of the skill shadowing the current release. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | Use `/skill-name` in OpenCode, for example `/ce-help`. If the command is still missing, check that RocketClaw loaded in this session. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Check the run's report for the actual reason, such as model availability, permissions, or insufficient delegation depth. OpenCode's effective `experimental.subagent_depth` must be at least `3`; see `starting-and-running.md` for setup. Config can also turn the automatic review pass off, so check `docs/guides/configuration.md`. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
