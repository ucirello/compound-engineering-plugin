---
name: ce-commit-push-pr
description: Commit, push, and open a PR. Use when asked to ship/open a PR, or for PR-description-only flows like writing, rewriting, or describing a PR body.
argument-hint: "[PR ref] [mode:pipeline] [archive:on|off] [babysit:off|continuous|checkpoint]"
---

# JJ Commit, Push, and PR

**Asking the user:** use the host's blocking question tool already in the current tool list (match by capability, not by a host-specific name). Presence in the current tool list is proof the tool exists; never call a user-facing question tool to discover whether it exists. If a matching tool is listed but unloaded, use the host's tool-discovery primitive to load that capability — do not search for another host's tool name. Fall back to asking in chat only when no such tool is in the list or a real question call errors, and never silently skip the question.

## Mode

- **Description-only** — the user wants *just* a description ("write/draft a PR description", "describe this PR", a pasted PR URL or number). Run Step 4 only and print it. Pass any pasted PR ref so Pre-A resolves the range. No PR write or monitoring.
- **Description update** — explicitly apply a description update with no commit or push intent. Resolve PR presence as below. With a verified open PR, run Step 4 using its URL and apply per Step 5 without another confirmation. If the request leaves apply intent unclear, draft the proposal and require approval before editing.
- **Full workflow** — otherwise: Steps 1-5. Enter **Stack mode** instead when intent or preference wants a stack.

**`mode:pipeline` modifier**, set by orchestrated callers such as `lfg`. Run non-interactively: skip optional rewrites without explicit apply intent, keep existing unrelated work, stop when the base cannot be resolved, and apply a description update only when the invocation authorizes it. Pipeline stack mode passes the requested scope and derived posture to the handoff.

**Already-authorized babysitting** owns its factual maintenance. It refreshes only stale facts with verified results from that run, preserving unrelated user prose and existing issue links. Apply that maintenance without a new yes/no or preview approval. Do not route it through this skill's optional rewrite.

## Stack mode (opt-in)

**Opt-in only.** Enter it when intent or standing preference wants a multi-PR stack. An explicit stack request is **required intent** — do not re-read it as a single PR with a custom `--base`. **Do not** proactively suggest PR stacks. When the user did **not** ask for one, **refuse** nonsense stacks (one logical change, artificial slices) and stay single-PR.

In stack mode, load `references/stack-submit.md` **before Step 3** and follow its probing, topology and construction. Step 5 publishes the layers in order and hands off from the **bottom open non-draft** PR with `posture:stack-ready` by default or `posture:stack-land` only on explicit land intent and verified support.

## Context

**Read `references/context.md` before Step 1.** It resolves the absolute JJ workspace, bookmark, remote, and PR. A full workflow can create the needed feature bookmark without another ask when the base and ownership are clear. In JJ, an empty `@` can sit directly above the verified published tip `@-`; inspect both before deciding there is no PR or work to do.

Three rules govern the run.

**Run each JJ and `gh` probe from the absolute target workspace root** and retain its exit status. For repository-scoped `gh`, set `GIT_DIR=$(jj git root)` there.

**Probe output is a snapshot.** Re-verify branch, remote, and PR state right before each consequential action: Step 3's push, Step 5's create.

**Only an exit-0 `[]` from a query against the base repo means "no open PR."** A non-zero exit is **unknown**, never "none". On a fork checkout, target the base with `-R` and pass the branch name only, since `--head <owner>:<branch>` silently returns `[]`. With results, do **not** blindly take index 0: match head owner and branch, and stop on an ambiguous match. Note the URL and body from that entry — Step 5 uses the URL to pick the existing-PR path, Step 4 rewrites the existing body.

## Step 3: Commit and push

**Read `references/commit-and-push.md`** for commit/push mechanics and default-branch handling via `references/branch-creation.md`. Stack mode composes one body per layer using Step 4's rules; Step 5 submits them.

**Project publishing gate.** Before publishing commits, resolve every applicable pre-push or review-ready requirement from the project's active instructions and conventions already in context and any additional scoped instructions governing the committed paths. Only evidence valid for the exact commit state being sent satisfies them; otherwise stop before the external write and report what is missing or failing. If none, proceed. Reuse prior successful checks when their inputs and relevant environment are unchanged; a new commit ID alone does not invalidate them. Preserve each check’s actual exit status when capturing output, and finish evaluating the gate before issuing the publish call.

Commit only verified exact paths. Honor `exclude:<paths>`: leave and report them. Read `references/commit-message.md` before composing any commit, including stack layers and explainer archives.

## Step 4: Compose the PR title and body

**You MUST read `references/pr-description-writing.md`** in full — it defines the title and body content rules, including the rule to preserve existing issue links and `Related:` / `Fixes` on rewrite. Then read **`references/compose.md`** for evidence and teaching: `pr_teaching_section` defaults **on**, `pr_teaching_archive` defaults **off**, and only an **active (non-commented)** key changes either.

Read both references on every run, even when this session already read them. Skipping `compose.md` skips the evidence decision.

If Step 1 found an existing PR, pass its URL to Step 4 when a rewrite is wanted so PR mode fetches the existing body. Do not compose a default-base body for a stack.

## Step 5: Apply and report

**Read `references/apply-and-handoff.md`** for apply, preview, archival, and handoff. Before `gh pr create`, re-check PR presence: a matching PR takes the existing-PR path, exit-0 `[]` creates, non-zero blocks. Pass the body via `--body-file <path>`, never stdin — `gh` exits 0 with an empty body.

**Completion is decided here.** An interactive full workflow or pipeline stack submit is **not done** until `ce-babysit-pr` owns follow-on for the published PR. Reporting the PR URL alone is not success. Load the callee to choose the monitoring mode. If running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back.

Only `babysit:off`, the resolved `auto_babysit: false`, or a "Do not fire" case in `references/apply-and-handoff.md` skips it. Asking for the PR link, a report back, or no merge is not a skip. A declined optional rewrite also does not block authorized monitoring. `ce-babysit-pr` owns the wake source; if it cannot be loaded or started, report the handoff blocked.
