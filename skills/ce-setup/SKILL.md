---
name: ce-setup
description: "Check RocketClaw's OpenCode setup, tools, and workspace config, scaffold a pack with `pack:<id>`, or draft and refresh coding standards and review docs from pull request history."
argument-hint: "[pack:<id> | standards] [mode:non-interactive]"
---

# RocketClaw Setup

## OpenCode V2 prerequisite

The skills' deeper delegation workflows require `experimental.subagent_depth` of at least `3`. Merge the following setting into your user-level `~/.config/opencode/opencode.json`:

```json
{
  "experimental": { "subagent_depth": 3 }
}
```

If your global configuration directory differs, locate it with `opencode debug paths` or `opencode debug paths config` and update the existing `opencode.json` or `opencode.jsonc` there. Preserve unrelated settings, other keys under `experimental`, and any existing integer depth above `3`. Do not replace the whole file or create a competing JSON/JSONC file. Installing the plugin does not merge its package-local `opencode.json` into consuming projects. Check the [OpenCode config precedence](https://opencode.ai/v2/docs/config) and ensure no higher-precedence source lowers the effective depth below `3`. Surface this prerequisite in setup; user-level changes require approval, and unattended runs only report them.

## Non-interactive runs

Run non-interactively when the arguments contain `mode:non-interactive`, or when the request makes unattended intent unmistakable, such as a scheduled or CI job, or a caller asking for a run "headless", "unattended", or "without questions". "Automatically" alone is not that signal: it says when setup runs, not whether anyone can answer. When the signal is absent or unclear, run interactively. Strip the token before reading the rest of the arguments. A non-interactive run asks nothing and follows `references/non-interactive.md`, which replaces every offer, question, and approval in this file and its references.

## Interaction Method

In an interactive run, ask each question with OpenCode's blocking question tool when available, and never silently skip or auto-configure. Read `references/communication.md` from this skill's directory before your first offer.

## Pack Scaffold

When the invocation names a Compound Pack to add, create, or scaffold (the `pack:<id>` argument, or the same request in words), read `references/pack-scaffold.md` from this skill's directory and follow it in place of Phases 1-2: it writes the pack and its config entry only after the user approves, runs the health check itself, and reports into Phase 3 (Summary).

## Review Docs

When the invocation asks to draft, refresh, or update coding standards or review docs (the `standards` argument, or the same request in words), read `references/project-docs.md` and follow it in place of Phases 1-2, drafting the whole set of files even when the request names one. Report into Phase 3.

## Artifact Root Resolution

RocketClaw skills that read or write an artifact tree (`solutions`, `plans`, and others) resolve its root by this rule. Step 2 reports the resolved root.

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

## Phase 1: Diagnose

### Step 1: Determine Plugin Version

Detect the installed RocketClaw plugin version from its OpenCode plugin metadata or manifest. If the version cannot be determined, skip this step.

If a version is found, pass it to the check script via `--version`. Otherwise omit the flag.

Check the delegation prerequisite above even when the target workspace is read-only. Set `workspace_root` to the verified absolute target path from `jj workspace root`, then query that specific directory:

```bash
(
  cd "$workspace_root" &&
  encoded_directory="$(python3 -c 'import sys; from urllib.parse import quote; print(quote(sys.argv[1], safe=""))' "$workspace_root")" &&
  opencode api get "/api/config?location%5Bdirectory%5D=$encoded_directory"
)
```

Validate that the response is a top-level array of source objects. Match their `type` and `path` against the applicable user-level config and the expected project config for the target workspace, including any applicable higher-precedence sources. Inspect each applicable document's `info.experimental.subagent_depth` in config precedence order. Check that the user-level setting is an integer of at least `3` and that no higher-precedence setting lowers it below `3`. This endpoint lists discovered sources; it does not return effective depth. If the target or its applicable sources, values, or precedence cannot be verified, report the depth as unverified.

The workspace YAML files store model intent. Use `opencode.models` to match configured providers, models and variants to what the session can serve. Workflows delegate through native subagents subject to actual delegation, model-selection and nesting permissions. Setup checks configuration without starting model runs or changing permissions.

### Step 2: Run the Health Check

Before running the script, display:

```text
RocketClaw -- checking your environment...
```

Run the bundled check script. Set `SKILL_DIR` to the absolute directory you loaded this `ce-setup` SKILL.md from — the Bash tool's CWD is the user's project, not the skill dir, so a bare `scripts/` path will not resolve:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>"
workspace_root="$(jj workspace root)"
if [ -f "$SKILL_DIR/scripts/check-health" ]; then
  if [ -n "$workspace_root" ]; then
    (cd "$workspace_root" && bash "$SKILL_DIR/scripts/check-health" --version VERSION)
  else
    bash "$SKILL_DIR/scripts/check-health" --version VERSION
  fi
else
  echo "Bundled health script not found at $SKILL_DIR/scripts/check-health; run the inline checks from ce-setup instead."
fi
```

Use the same command without `--version VERSION` if Step 1 could not determine a version.

If the script is unavailable, run the inline equivalent listed in `references/repo-fixes.md`.

Display the diagnostic output to the user, including the resolved artifact root and its config source. Missing `config.yaml` is a reported absence, not a project issue.

### Step 3: Decide Whether Fixes Are Needed

Repo-local fixes the health report names apply only to the checkout that report diagnosed. If Phase 2 will write to a different writable checkout, diagnose that checkout first. Session-level findings such as plugin version and optional tools still come from this session's Phase 1.

After the health report, decide Phase 2 from writable-checkout availability:

- If this OpenCode session can work in the target writable JJ workspace, run Phase 2 there, including when `project_issues` is 0. Phase 2 always checks the example and offers to create `config.yaml` when it is missing.
- Otherwise skip Phase 2 and say repo-local writes were skipped because no writable JJ workspace is available.

Phase 2 remediates every project issue the report names, each in its own step of `references/repo-fixes.md`. That includes an out-of-date `config.yaml`, retired config keys, a `ce-work` implementation engine the report marks unavailable or invalid, and malformed dormant `work_engine_preferences` or `work_engine_effort`.

## Phase 2: Fix Repo-Local Issues

Read `references/repo-fixes.md` before making repo-local changes. It covers the obsolete `rocketclaw.local.md`, config refresh with settings preserved, config creation, invalid work-engine settings and `docs_root`, ignore rules, agent instructions, and drafting review docs.

Every change to a user-owned file is offered and applied only if the user approves.

## Phase 3: Summary

Write the summary that `references/summary.md` describes. Include these two closing lines:

```text
Run `/ce-setup` anytime to re-check.
Run `/ce-help` to ask which skill fits or what comes next.
```
