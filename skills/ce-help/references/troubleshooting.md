# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Check the plugin source and version OpenCode V2 loads against `README.md#install`, then start a new session. Use `opencode debug paths` to locate configuration and check for an older plugin entry or duplicate skill source. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | Use `/skill-name` in OpenCode. If the command is absent, check that the plugin is active and the skill is registered for this project. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Check the run report and configuration. Distinguish delegation permission, model-selection permission, and nesting depth using the actual error. Where policy permits delegation at the request of the user or a loaded skill, explicit dispatch instructions in that skill qualify. If delegation is allowed but a model override is denied, an inherited model can run permitted reviews where suitable; it does not satisfy a required cross-model pass. An unavailable fixed route leaves cross-model coverage incomplete. For nesting errors, check the depth setup in `starting-and-running.md`. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
