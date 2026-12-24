# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Verify the RocketClaw `plugins` entry against `README.md#opencode` and restart OpenCode. Check that the plugin is active and the skill and its slash command are registered. |
| An old copy of a skill keeps running after an update | Check the active config sources with `opencode debug paths` and look for another installation or a manually copied skill with the same name. Verify the source before removing or disabling a duplicate. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | Use `/skill-name` in OpenCode. If the form is correct, check plugin activation and command registration. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A subagent, cross-model pass, or oracle peer did not run | Read the run's report. If delegation hit the depth limit, apply the user-level config merge in `references/starting-and-running.md` and check higher-precedence settings. If OpenCode denied delegation or model overrides, respect that restriction. If the tool is unavailable or a required model route could not be selected, report that specific blocker. The installed `ce-pov` instructions describe peer requirements, and project config can turn automatic review passes off. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every RocketClaw artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
