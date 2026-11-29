# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Verify that OpenCode loaded RocketClaw from the intended source, then start a new session. Check the OpenCode V2 install instructions in `README.md`. For legacy marketplace installs, refresh the marketplace before updating so it does not read a stale snapshot. Consult the installed distribution's `docs/install/upgrading.md` for Claude Code, Codex, and Grok Bot, and its `README.md#more-install-options` for other legacy hosts. |
| An old copy of a skill keeps running after an update | Check whether an earlier install (including a legacy Bun install) is shadowing the plugin. For the legacy Bun cleanup command, check that distribution's `docs/install/upgrading.md`. Use the removal instructions for the verified installation source; do not delete an unidentified copy. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | OpenCode V2 uses `/skill-name`. On legacy hosts, Codex uses `$skill-name`; on oh-my-pi, a manual-only skill needs `/skill:<name>`; Devin uses `/<registered-plugin-namespace>:<skill>`. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Check the run's report for the actual reason: disabled route, missing native delegation tool, permission denial, unavailable required model or forbidden model override, or exhausted nesting depth. Check the effective OpenCode depth using the configuration discovery described in `starting-and-running.md`. `ce-setup` reports missing tools, the `ce-pov` guide page lists peer requirements, and `docs/guides/configuration.md` explains automatic review configuration. A same-model fallback does not satisfy a required cross-model pass. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
| `ce-compound` fell back to Lightweight because the session was long and Full delegation was unavailable | Once native delegation is available again, rerun `ce-compound` from the same session so the delegated Full pass can read that session's evidence. |
