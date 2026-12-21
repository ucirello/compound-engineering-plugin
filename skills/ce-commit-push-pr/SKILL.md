---
name: ce-commit-push-pr
description: Commit, push, and open a PR. Use when asked to ship/open a PR, or for PR-description-only flows like writing, rewriting, or describing a PR body.
argument-hint: "[PR ref] [mode:pipeline] [archive:on|off] [babysit:off|continuous|checkpoint]"
---

# JJ Commit, Push, and PR

**Asking the user:** use the host's blocking question tool already in the current tool list (match by capability, not by a host-specific name). Presence in the current tool list is proof the tool exists; never call a user-facing question tool to discover whether it exists. If a matching tool is listed but unloaded, use the host's tool-discovery primitive to load that capability — do not search for another host's tool name. Fall back to asking in chat only when no such tool is in the list or a real question call errors, and never silently skip the question.

## Mode

- **Description-only** — the user wants *just* a description ("write/draft a PR description", "describe this PR", a pasted PR URL or number). Run Step 4 only and print the draft. Pass any pasted PR ref so Pre-A resolves the range.
- **Description update** — the user explicitly requests applying a change to an existing PR description, with no commit or push intent. Resolve PR presence by Context: an exit-0 `[]` is "no open PR" (report and stop), and non-zero is **unknown** (stop until resolved). With an open PR, compose on that exact URL and apply via Step 5. During already-authorized babysitting, refresh stale factual content with verified results of that run without reapproval; preserve unrelated user-authored material and existing issue links. That maintenance belongs to `ce-babysit-pr`, outside the optional rewrite flow.
- **Full workflow** — otherwise: Steps 1-5. Enter **Stack mode** instead when intent or preference wants a stack.

**`mode:pipeline` modifier**, set by orchestrated callers such as `lfg`. Run non-interactively: skip optional existing-PR rewrites, preserve existing bookmarks, and stop on an unresolvable base. Apply an explicitly requested description update; pipeline mode alone does not authorize one. Pipeline stack mode uses only the intent and scope on the invocation and passes posture into the handoff.

## Stack mode (opt-in)

**Opt-in only.** Enter it when intent or standing preference wants a multi-PR stack. An explicit stack request is **required intent** — do not re-read it as a single PR with a custom `--base`. **Do not** proactively suggest PR stacks. When the user did **not** ask for one, **refuse** nonsense stacks (one logical change, artificial slices) and stay single-PR.

In stack mode, load `references/stack-submit.md` **before Step 3** and follow only its probing, topology, and retrospective construction; that layer-by-layer commit flow replaces ordinary Step 3. **Do not submit there.** Step 5 handles submission through JJ and the GitHub stack API, residuals, and the handoff posture: `posture:stack-ready` by default, `posture:stack-land` only on explicit land intent, from the **bottom open non-draft** PR. Do not add `posture:` to this skill's argument-hint.

## Context

**Read `references/context.md` before Step 1.** It defines workspace-root execution, bookmark and fork resolution, exit codes and PR matching. A full workflow authorizes creating a feature bookmark for unbookmarked task work or task work on the default bookmark; stop if on the default with no task work. Check `@-` when `@` is empty.

Three rules govern the run.

**Run each JJ and `gh` probe separately** at the target absolute workspace root and preserve its exit status. Repository-scoped `gh` needs `GIT_DIR=$(jj git root)` from that workspace.

**Probe output is a snapshot.** Re-verify bookmark, remote, and PR state right before each consequential action: Step 3's push, Step 5's create or edit, and monitoring handoff.

**Only an exit-0 `[]` from a query against the base repo means "no open PR."** A non-zero exit is **unknown**, never "none". For forks, target the base with `-R` and pass only the bookmark name to `gh pr list --head`; `<owner>:<bookmark>` can silently return `[]`. Match exact head repository, bookmark and commit; stop on an ambiguous match. Keep the matched URL and body for the existing-PR apply path and any requested preview.

## Step 3: Commit and push

**Read `references/commit-and-push.md`** for commit/push mechanics and default-branch handling via `references/branch-creation.md`. If stack mode committed its layers, skip to Step 4; Step 5 submits them.

**Project publishing gate.** Before publishing commits, resolve every applicable pre-push or review-ready requirement from the project's active instructions and conventions already in context and any additional scoped instructions governing the committed paths. Only evidence valid for the exact commit state being sent satisfies them; otherwise stop before the external write and report what is missing or failing. If none, proceed. Reuse prior successful checks when their inputs and relevant environment are unchanged; a new commit ID alone does not invalidate them. Preserve each check’s actual exit status when capturing output, and finish evaluating the gate before issuing the publish call.

Name only owned paths in each JJ commit; honor `exclude:<paths>` and report what was left out.

## Step 4: Compose the PR title and body

**You MUST read `references/pr-description-writing.md`** in full — it defines the title and body content rules, including the rule to preserve an existing `Related:` / `Fixes` on rewrite. Then read **`references/compose.md`** for the evidence and teaching decisions. `pr_teaching_section` defaults **on**, `pr_teaching_archive` defaults **off**, and only an **active (non-commented)** key changes either.

Read both references on every run, even when this session already read them. Skipping `compose.md` skips the evidence decision.

If Step 1 found an existing PR, pass its URL when composing an explicitly requested update or an optional rewrite preview. A preview does not authorize applying it.

## Step 5: Apply and report

**Read `references/apply-and-handoff.md`** for apply, preview, archival, and handoff. Before `gh pr create`, re-check PR presence: a matching PR takes the existing-PR path, exit-0 `[]` creates, non-zero blocks. Pass the body via `--body-file <path>`, never stdin — `gh` exits 0 with an empty body.

**Completion is decided here.** An interactive full workflow or pipeline stack submit is **not done** until `ce-babysit-pr` owns follow-on for the published PR. Reporting the PR URL alone is not success. Load the callee to choose the monitoring mode. If running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back.

Only `babysit:off`, the standing `auto_babysit: false`, or a "Do not fire" case in `references/apply-and-handoff.md` skips it. Asking for the PR link, a report back, or no merge is not a skip. Aligning a clean workspace to the exact verified pushed head and starting or re-arming authorized monitoring need no extra approval. An optional rewrite needs its own approval; declining it leaves the body alone and does not delay handoff. No other watch substitutes for this handoff: not `ci-watcher`, not `gh pr checks --watch`, not a host's PR-watch tool on its own, not a hand-rolled poll, not "later". `ce-babysit-pr` decides how it gets woken. If `ce-babysit-pr` cannot be loaded or started, stop and report it blocked.
