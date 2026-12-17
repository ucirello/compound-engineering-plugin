# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Verify the OpenCode plugin source and any pinned revision against `README.md#install` and the OpenCode plugins guide, then start a new session. |
| An old copy of a skill keeps running after an update | Check for a duplicate local skill, earlier install, or competing plugin entry before using the package's documented cleanup steps. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | Use `/skill-name` in OpenCode. If it is still missing, verify RocketClaw is loaded in the current session. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Use the run's reported cause: delegation permission, a model override restriction, a missing tool or model, and exhausted nesting depth are separate issues. A loaded skill's explicit reviewer request is sufficient when the host allows user-or-skill permission. An inherited model may cover an independent review, but cannot substitute for a required different-model pass. For depth, see `references/starting-and-running.md`. Config can also turn the automatic review pass off; check `docs/guides/configuration.md`. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every RocketClaw artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |

When the run reports a depth limit, inspect the configuration sources and their precedence in the affected OpenCode project. Use `opencode api get '/api/config?location%5Bdirectory%5D=…'` with the URL-encoded absolute workspace root in place of `…`. The response lists source documents; inspect their depth settings for a higher-precedence value below `3`.
