# Troubleshooting RocketClaw

Resolve `docs/` and `README.md` paths using the source instructions in `SKILL.md`.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Check that OpenCode V2 is loading the intended RocketClaw plugin version, then start a new session. Use the update instructions for that installation; marketplace refresh steps for Claude Code, Codex, and Grok Bot in `docs/install/upgrading.md` are compatibility guidance. |
| An old copy of a skill keeps running after an update | An earlier Bun install may be shadowing the plugin. Check which copy is loaded and use the cleanup instructions in `docs/install/upgrading.md` if they apply. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | OpenCode uses `/skill-name`. For compatibility questions, Codex uses `$skill-name`; on oh-my-pi, a manual-only skill needs `/skill:<name>`. For Devin, verify the installed plugin namespace. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Use the run's actual error or report to distinguish missing tools, denied delegation, a prohibited model override, and exhausted nesting. `ce-setup` reports missing tools, and the `ce-pov` guide page lists what peers need. For nesting, check the setup steps in `references/starting-and-running.md`. Config can also turn the automatic review pass off; see `docs/guides/configuration.md`. A same-model pass does not fulfill cross-model coverage. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
