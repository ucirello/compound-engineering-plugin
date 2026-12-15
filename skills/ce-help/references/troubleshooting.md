# Troubleshooting RocketClaw

`docs/` and `README.md` paths refer to the installed release's documentation. See the Sources section of `SKILL.md`.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | Verify the OpenCode V2 plugin configuration and the installed release using `README.md#install`, then start a new session. For a legacy marketplace install, refreshing the marketplace before updating avoids the stale snapshot; see `docs/install/upgrading.md` for Claude Code, Codex, and Grok Bot. |
| An old copy of a skill keeps running after an update | An earlier Bun install may be shadowing the plugin. `docs/install/upgrading.md` has the cleanup command. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | Use `/skill-name` on OpenCode and verify that the plugin loaded in the new session. For an explicit compatibility question: Codex uses `$skill-name`; on oh-my-pi, a manual-only skill needs `/skill:<name>`; for Devin, verify the installed plugin's namespace. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Check the run's report and actual dispatch error. Distinguish delegation permission (an explicit skill request suffices if the host allows user- or skill-requested delegation), a missing native subagent tool, model-selection permission, and exhausted nesting depth. Verify discovered configuration and precedence as described below. If overrides require a user model request, allowed reviewers may inherit the model when the workflow permits, but same-model reviewers cannot satisfy a required different-model pass. Report unmet coverage; do not retry a denial or switch harnesses. `ce-setup` reports missing tools, `ce-pov` lists peer requirements, and config can disable the automatic pass. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |

For depth diagnostics, inspect OpenCode's discovered configuration sources for the affected absolute workspace location (`opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'`). Check the user and higher-precedence project documents for `experimental.subagent_depth` of at least `3`; the response lists sources, not an effective-config value. A run can still reach the nesting limit even with the prerequisite met. See `starting-and-running.md` for the setup.
