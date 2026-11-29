---
name: ce-setup
description: "Check RocketClaw's tools and repo config and fix what it finds, scaffold a Compound Pack with `pack:<id>`, or draft and refresh coding standards and review docs from pull request history. Use when setting up or diagnosing RocketClaw, or when creating or updating CODING_STANDARDS.md or REVIEW.md, including on a schedule."
argument-hint: "[pack:<id> | standards] [mode:non-interactive]"
---

# RocketClaw Setup

## OpenCode V2 installation prerequisite

RocketClaw requires an effective integer delegation depth of at least `3` for deep agentic workflows. In your **existing global OpenCode configuration**, normally `~/.config/opencode/opencode.json` or `~/.config/opencode/opencode.jsonc`, merge:

```json
{
  "experimental": { "subagent_depth": 3 }
}
```

Use `opencode debug paths` or `opencode debug paths config` to locate the global configuration directory if needed. Update the existing `opencode.json` or `opencode.jsonc` there in its original format; do not replace it or create a competing file. Keep unrelated settings, sibling `experimental` fields, and any existing integer depth above `3`. If there is no global config, create one file there. Verify the effective configuration in the consuming project and ensure higher-precedence configuration does not lower the depth below `3` (see [OpenCode V2 configuration](https://opencode.ai/v2/docs/config)). Installing the plugin or shipping its package-local `opencode.json` does not merge settings into consuming projects.

Setup reports this prerequisite and any unmet setting; it does not edit OpenCode's global or project configuration. For a read-only check, request `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-project-path>'` through the authenticated OpenCode CLI. This lists configuration sources; identify the applicable `info.experimental.subagent_depth` values and determine which wins by V2 precedence. Report an unknown depth if source discovery or precedence cannot be verified. Delegation permission, model-selection permission, and remaining nesting capacity are separate, even when the effective setting meets the minimum.

## Non-interactive runs

Run non-interactively when the arguments contain `mode:non-interactive`, or when the request makes unattended intent unmistakable, such as a scheduled or CI job, or a caller asking for a run "headless", "unattended", or "without questions". "Automatically" alone is not that signal: it says when setup runs, not whether anyone can answer. When the signal is absent or unclear, run interactively. Strip the token before reading the rest of the arguments. A non-interactive run asks nothing and follows `references/non-interactive.md`, which replaces every offer, question, and approval in this file and its references.

## Interaction Method

In an interactive run, ask each question below with the host's blocking question tool, and never silently skip or auto-configure. Read `references/communication.md` from this skill's directory before your first offer. It says how to reach that tool and what each offer, question, and preview must tell the user.

## Pack Scaffold

When the invocation names a Compound Pack to add, create, or scaffold (the `pack:<id>` argument, or the same request in words), read `references/pack-scaffold.md` from this skill's directory and follow it in place of Phases 1-2: it writes the pack and its config entry only after the user approves, runs the health check itself, and reports into Phase 3 (Summary).

## Review Docs

When the invocation asks to draft, refresh, or update coding standards or review docs (the `standards` argument, or the same request in words), read `references/project-docs.md` and follow it in place of Phases 1-2, drafting the whole set of files even when the request names one. Report into Phase 3.

## Artifact Root Resolution

Every RocketClaw skill that reads or writes an artifact tree (`solutions`, `plans`, and others) resolves its root by this rule. Step 2 reports the resolved root.

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` is the absolute `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

## Phase 1: Diagnose

### Step 1: Determine Plugin Version

Detect the installed RocketClaw plugin version by reading the plugin metadata or manifest when OpenCode exposes it. If the version cannot be determined, skip this step.

If a version is found, pass it to the check script via `--version`. Otherwise omit the flag.

### Step 2: Run the Health Check

Before running the script, display:

```text
Checking your environment...
```

Run the bundled check script with the OpenCode shell tool, using the diagnosed workspace's absolute root as the working directory when in a JJ workspace. Set `SKILL_DIR` to the absolute directory you loaded this `ce-setup` SKILL.md from:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
if [ -f "$SKILL_DIR/scripts/check-health" ]; then bash "$SKILL_DIR/scripts/check-health" --version VERSION; else echo "Bundled health script not found at $SKILL_DIR/scripts/check-health; run the inline checks from ce-setup instead."; fi
```

Use the same command without `--version VERSION` if Step 1 could not determine a version.

If the script is unavailable, run the inline equivalent listed in `references/repo-fixes.md`.

Display the diagnostic output to the user. The health report includes the resolved artifact root and which config layer supplied it (per Artifact Root Resolution above); show that line so the operator can confirm where artifacts will be written. Missing `config.yaml` is a reported absence, not a project issue.

When a diagnosed setting requests a peer or worker model, read the configured model and tier intent from `.rocketclaw/config.yaml` and `.rocketclaw/config.local.yaml` under their documented precedence. Use `opencode.models` to check what OpenCode can serve, and native subagents for any separately authorized delegation; use the shell for local diagnostics and artifacts. Do not start a peer as a health probe, invoke another harness, pass a forbidden model override, or work around denied delegation or exhausted depth. Independently report unsupported required routes and any unmet permissions or unknown capacity. Use an inherited-model reviewer only where that satisfies the actual coverage requirement; same-model reviewers cannot demonstrate cross-model independence.

### Step 3: Decide Whether Fixes Are Needed

Repo-local fixes the health report names apply only to the checkout that report diagnosed. If Phase 2 will write to a different writable checkout, diagnose that checkout first. Session-level findings such as plugin version and optional tools still come from this session's Phase 1.

After the health report, decide Phase 2 from writable-checkout availability:

- If this session has a writable JJ workspace, run Phase 2 locally, including when `project_issues` is 0. Phase 2 always refreshes the example and always offers to create `config.yaml` when that file is missing.
- If this session has no writable checkout, but the user named a repository and the harness exposes a remote repo-work surface with a writable checkout, run Phase 2 on that surface instead and report the remote repo-local fixes in Phase 3.
- Otherwise skip Phase 2 and go to Phase 3, saying repo-local writes were skipped because no writable checkout is available.

If the report names a legacy Compound Codex tool map, offer to remove it following `references/legacy-codex-tool-map.md` from this skill's directory, whether or not Phase 2 runs. The optional ACP compatibility cache is only for separate ACP tooling; see `references/acpx-cache-warm.md` when explicitly requested.

Phase 2 remediates every project issue the report names, each in its own step of `references/repo-fixes.md`. That includes an out-of-date `config.yaml`, retired config keys, a `ce-work` implementation engine the report marks unavailable or invalid, and malformed dormant `work_engine_preferences` or `work_engine_effort`.

## Phase 2: Fix Repo-Local Issues

Read `references/repo-fixes.md` from this skill's directory before making any repo-local change. It remediates every project issue the report names and carries Steps 4-10: removing the obsolete plugin local-config file, refreshing the example config, refreshing out-of-date config files with their settings kept, offering to create `config.yaml`, repairing invalid `work_engine_preferences` and `docs_root`, the `.gitignore` offers, the agent-instructions offers (a knowledge-store mention, the compounding directive, and the chat-register directive for `ce-noslop`), and the offer to draft the project's review docs.

Every change to a user-owned file is offered and applied only if the user approves.

## Phase 3: Summary

**User-runnable invocation rendering.** In OpenCode setup summaries, render `/ce-setup` and `/ce-help` as inline code.

Write the summary that `references/summary.md` describes. End it with these two lines, with the rendered invocations filled in:

```text
Run `<rendered invocation>` anytime to re-check.
Run `<rendered ce-help invocation>` to ask which skill fits or what comes next.
```
