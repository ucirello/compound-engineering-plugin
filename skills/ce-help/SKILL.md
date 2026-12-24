---
name: ce-help
description: "Help and orientation for RocketClaw: place the user's work on the compounding loop and recommend the next command, without running it. Use when the user invokes ce-help to ask which skill fits, what comes next, how setup, configuration, cost, or upgrades work, or why a skill misbehaved."
argument-hint: "[your question about RocketClaw]"
disable-model-invocation: true
---

# RocketClaw help

Work out where the user is in RocketClaw, recommend the command that moves them forward, and say why it is the right one.

**Done:** the user can run or change the right thing, or decide whether a skill is worth using, without further help. Unless they asked for the work itself, no RocketClaw workflow has started on their behalf.

## Questions and requests

Recommend the command; leave running it to the user. Many RocketClaw skills delegate to OpenCode subagents, sometimes on other model providers, and that spend is the user's call. You may read files, run read-only JJ and PR checks, and fetch the public docs. Do not change any files while giving advice.

If a message that reaches this skill asks for work rather than advice, as in "fix the flaky login test" or a go-ahead on your recommendation, invoke the skill that fits through OpenCode and do the work. For a skill the map marks `(manual)`, give the user the command to type.

## Route the question

| The question is about | Go to |
|---|---|
| Which skill does a job, what a skill does, or whether it is worth using | `references/skill-map.md` |
| Where to start, what comes next, how skills connect, or whether to use `lfg` | `references/workflow.md`, plus the loop section below |
| Installing, getting started, cost, or adapting RocketClaw to a project | `references/starting-and-running.md` |
| Something that broke or surprised them | `references/troubleshooting.md`; for a possible RocketClaw bug that it does not cover, use the verified source repository's Issues page (see Sources). |

Most messages already show which row applies. When none does, use OpenCode's question tool if available, or ask in chat, to find out whether they want to start something new, continue work in progress, find a skill for one job, sort out a problem, or change RocketClaw's defaults.

## Place the work on the loop

RocketClaw's loop is `ce-brainstorm`, `ce-plan`, `ce-work`, `ce-simplify-code`, `ce-code-review`, then `ce-compound`. The last step is what makes it compound: the next round's brainstorm and plan read what it captured. Work can enter at whichever step matches what is already settled, and `ce-ideate` comes first when the user does not know what to work on. `lfg` is an optional way to hand off the remaining steps from any point, not a step of its own.

Read the evidence for where this work stands: the conversation, the JJ working-copy change and its bookmarks, any open PR, and recent plans in `<root>/plans/`. Discover the absolute workspace root with `jj root` from the absolute project directory, then run subsequent JJ commands from that workspace root, for example `(cd "$workspace_root" && jj status)`. For repository-scoped PR checks, run `gh` from that root with `GIT_DIR` set to the verified output of `jj git root`, for example `(cd "$workspace_root" && backend=$(jj git root) && GIT_DIR="$backend" gh pr view "$verified_pr")`. Resolve the PR from verified bookmark/remote evidence; if `@` is empty, inspect `@-` before concluding there is no associated PR.

Recommend the next step. Some skills run later steps themselves, so do not send someone to repeat one. When the state of the work decides the answer, say so plainly. When the choice comes down to how the user likes to work, such as running the next step or handing off to `lfg`, show the options and what each one means unless they have already signaled a preference.

Two project facts can change a recommendation, so bring them up only when they do. A repo with no `.rocketclaw/config.yaml` runs on RocketClaw's defaults, and `ce-setup` can offer to create the file; this matters for questions about setup, tools, or config. An empty or missing `<root>/solutions/` means there are no learnings to read back yet; this matters for questions about learnings.

<!-- ce-docs-root:start -->
**Resolve the RocketClaw artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `$workspace_root/.rocketclaw/config.yaml` only. Do not read it from `config.local.yaml`. When unset, `<root>` is `docs`.
- **Validate** a set value: a workspace-relative directory whose real, symlink-resolved path stays inside the workspace and is neither the workspace root nor inside `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value; never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: compose each path as `<root>/<subdir>` and never also read `docs`. Do not create an absent directory.
<!-- ce-docs-root:end -->

This skill resolves `<root>` only when an answer needs an artifact folder, and it creates nothing: a missing folder means no artifacts exist yet. An invalid `docs_root` stops only that lookup, so report it and answer the rest. The `docs/` paths under Sources are public pages, not artifact paths.

## Sources

The references in this skill hold routing and stable boundaries. For current behavior, prefer the installed RocketClaw skill's description and instructions. A skill absent from the current context may still be registered in OpenCode.

Do not answer from memory of RocketClaw. State how a skill behaves only from these references, its installed instructions or description, or a guide page you read during this run. Read the relevant installed instructions or fetch the page when the answer depends on details such as a flag, config key, default, or stage.

Resolve public links from the installed package's source or verified fork metadata when available. If the source cannot be resolved, use the known [RocketClaw fork](https://github.com/ucirello/compound%2Dengineering-plugin) and its [Issues page](https://github.com/ucirello/compound%2Dengineering-plugin/issues). For GitHub docs, append `/blob/<verified-ref>/<path>` to the repository URL; on the known fork use `main` when the installed ref is unknown. If the page will not load, try the corresponding `https://raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>` URL. Keep the verified owner and repository in both links.

| Path | Holds |
|---|---|
| `docs/guides/<skill-name>.md` | One page per skill: purpose, example invocations, and how it chains with other skills |
| `docs/guides/README.md` | The full catalog |
| `docs/guides/configuration.md` | Every `.rocketclaw/config.yaml` option |
| `docs/guides/packs.md` | Compound Packs |
| `README.md#opencode` | OpenCode V2 installation and the user-level delegation prerequisite |

These pages track `main` and may contain older host-specific instructions or describe newer behavior than the user's install. Prefer the native OpenCode V2 and JJ instructions in the installed skills and the OpenCode install section above. When a page cannot be fetched, answer from the available local sources and say what you could not verify.

## The recommendation

Write the reply through the `ce-noslop` skill. The rules below are what this skill adds on top.

Render each invocation as an OpenCode command, `/skill-name`.

Open with the recommendation and the reason it fits this situation. Follow with one ready-to-run command in a code block when there is a command to run, or one for each option when the choice is the user's preference, filled in with their details: their goal and how to tell it is done, not a list of steps, since the skill brings its own. On a command that builds or fixes something, use a placeholder for a done check they have not given. Other commands need no done check. End with the link to the page that backs it. Leave out findings about the checkout that do not change what they should do. Show the whole map only when they ask for it.
