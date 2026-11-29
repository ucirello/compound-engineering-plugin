# Troubleshooting RocketClaw

`docs/` and `README.md` paths are public pages. `SKILL.md` gives their URLs.

| What the user sees | What to tell them |
|---|---|
| A skill is missing, or behaves the old way after an update | In OpenCode V2, check that the configured RocketClaw source and version are the intended ones, then restart OpenCode. Use `README.md#opencode` for the installation entry. For legacy Claude Code, Codex, and Grok Bot installs, `docs/install/upgrading.md` covers refreshing the marketplace before updating and starting a new session; other legacy host instructions are in `README.md#more-install-options`. |
| An old copy of a skill keeps running after an update | Check for another local copy or plugin registration. An earlier Bun install may be shadowing the plugin; `docs/install/upgrading.md` has the legacy Bun cleanup command. |
| The agent will not start a skill it recommended | The skill is manual-only, so the user has to type it. `references/skill-map.md` marks these. |
| The slash command is not recognized | OpenCode uses `/skill-name`; check that the RocketClaw plugin loaded. For legacy installs, Codex uses `$skill-name`, oh-my-pi uses `/skill:<name>` for manual-only skills, and Devin prefixes the skill with the installed plugin namespace. |
| A skill says a tool is missing | `ce-setup` reports which tools are missing and how to install them. Install only what the workflow needs. |
| A cross-model pass or oracle peer did not run | Use the run's report and actual dispatch error to distinguish a delegation denial, a model override restriction, exhausted nesting depth, a missing tool, or a disabled route. If delegation is allowed but a model override is not, a suitable inherited-model reviewer may still run; it cannot satisfy a required cross-model pass or a different fixed route. Report unmet coverage as incomplete. `ce-setup` reports missing tools, and the `ce-pov` guide page lists what peers need. Config can also turn the automatic review pass off, so check `docs/guides/configuration.md`. |
| A nested OpenCode subagent could not start because of a depth limit | Follow `references/starting-and-running.md` to locate the global configuration and check higher-precedence sources for a depth of at least `3`. A depth setting does not grant permission to delegate or override models, and even a correctly configured session can run out of nesting capacity. |
| Plans or learnings are not where the user expected | `docs_root` in `.rocketclaw/config.yaml` moves every RocketClaw artifact folder. Format options can also change ideation, brainstorm, and plan files from `.md` to `.html`. |
| `ce-compound` wrote nothing | It captures only what the final code, tests, standards, and docs do not already show, so skipping a routine fix is correct. If a lesson was missed, run it again and say what the lesson was. |
| Learnings are captured only when the user asks | A standing instruction fixes this. `ce-setup` offers one when the repo tracks its learnings. |
| New plans ignore past learnings | Check that `<root>/solutions/` holds learnings and that `ce-plan` ran in this repo. A `ce-compound` refresh handles learnings that have gone stale. |
| A hands-off run stopped before merging | That is expected. Merging normally stays with the user. The `lfg` guide page covers where a run ends. |
| The agent's last reply made no sense | `wtf` explains it plainly. |
| A session is out of context, or the work has to move to another agent | `ce-handoff` writes a handoff, and a new session can resume from it. |
