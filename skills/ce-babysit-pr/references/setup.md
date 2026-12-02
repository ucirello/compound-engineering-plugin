# Step 1 detail: forge check, PR resolution, chain classification, checkout, watch mode

## Prerequisites

The loop requires `jj`, `gh`, Python 3 and a JJ workspace with filesystem access. Resolve its absolute root with `jj workspace root`, and run all JJ commands from that root. See [JJ bookmarks](https://docs.jj-vcs.dev/latest/bookmarks/) for tracking and push semantics.

If a delegated skill needs nested agents, OpenCode's user configuration must allow the required depth. Follow `ce-setup` to merge `experimental.subagent_depth` of at least `3` into the existing user-level `opencode.json(c)`; the installed package's configuration does not set it for consuming projects.

Every `gh` command in this skill and its references runs from that same root. Resolve and validate the backing directory before relying on it:

```bash
WORKSPACE_ROOT="<absolute target JJ workspace root>"
(
  cd "$WORKSPACE_ROOT" || exit 1
  unset GIT_DIR GIT_WORK_TREE
  GIT_DIR=$(jj git root) || exit 1
  test -n "$GIT_DIR" && test -d "$GIT_DIR" || exit 1
  export GIT_DIR
  gh repo view
)
```

Repeat the scope setup for separate shell calls, use `--repo <host>/<owner>/<repo>` for PR and Actions commands with an explicit target, and use `--hostname <host>` and a full `repos/<owner>/<repo>/...` path for API commands. Pass the exact workspace root to helpers and subagents. Manager commands that depend on a working tree must positively recognize this JJ workspace and the intended target before they can mutate.

## Step 1: Confirm GitHub, resolve the PR, pick an execution mode

**GitHub only.** A successful scoped `gh repo view` is the positive signal, including GitHub Enterprise when configured. If it fails, inspect URLs with `jj git remote list`. On another forge, or if `gh` cannot resolve the repository, stop with the exact blocker.

Resolve the target PR from the argument or inspect `@` with `jj log -r @ --no-graph -T 'commit_id ++ " " ++ empty ++ " " ++ conflict ++ " " ++ local_bookmarks ++ " " ++ remote_bookmarks ++ "\n"'`. An empty `@` can be an ordinary working-copy change directly above the PR head. In that case inspect `@-` too with the same template and resolve its bookmarks and tracking remote via `jj bookmark list --all-remotes` and `jj git remote list`. For each plausible bookmark, verify the repository/owner and exact head ref on GitHub. Resolve the open PR using the explicit base repository selector and its reported head repository, `headRefName` and `headRefOid`; a bare current-branch `gh pr view` cannot reliably infer a JJ target. Continue if the parent's PR is eligible. Report no target only after both checks; if plausible targets cannot be disambiguated, stop without guessing.

Resolve draft state with the PR. For an automatic calling-skill handoff without an explicit user watch-mode token, make this a plain read `gh pr view <N> --repo <host>/<owner>/<repo> --json isDraft` before any bootstrap. A draft target reports its state and stops here so it cannot supersede an existing authorized draft watch. On user-invoked runs the first snapshot's emitted `pr_is_draft` serves as the ongoing signal. Honor standing monitoring opt-outs before starting or re-arming a watcher.

**Check that auto-merge can arm before watching CI.** When the PR expects auto-merge — a check on it arms auto-merge, or the user or calling skill said auto-merge should land it — read the base repository's setting with `gh api repos/<base-owner>/<base-repo> --hostname <host> --jq .allow_auto_merge`. If it is `false`, no CI outcome can merge this PR: report that the repository setting Settings > General > Pull Requests > "Allow auto-merge" is off, and stop before any bootstrap or watcher. In `mode:pipeline` that report is the structured return `{ status: "needs-human" }` from `references/pipeline.md`, with one residual whose `decision_context` names the setting. Changing the setting is the user's call, not this skill's. Once it is on, an auto-merge check that already failed stays red until its job is re-run; Step 5 of the tick handles that.

**Automatically classify the target's PR chain; never rely on the user to announce a stack.** The first snapshot and every later poll probe the read-only local manager with `gh stack view --json`, accepting it only when its branch list contains the target PR. If that cannot prove membership, the helper uses a read-only GraphQL fallback. A successful null stack means `pr_chain.manager_status == "absent"`. The specific stack-field schema-unavailable response also means `"absent"` only when a separate read-only lookup resolves the repository's default branch; auth, transport, rate-limit, malformed, other GraphQL, or failed default-branch probes mean `"probe-error"`. When no manager is confirmed, ordinary open-PR base/head relationships distinguish an independent PR from a manual dependency chain. Discovery never runs `gh stack checkout`, imports a stack, switches branches, or changes remote state.

**Only when the fresh snapshot has `manager_status == "confirmed"` may stack-wide continuation activate; no other classification authorizes it.** A manual dependency chain never activates stack-wide continuation: keep it target-local even when its base/head topology resembles the manager's ordered branches. `probe-error` also stays target-local and mutation-conservative until a later snapshot positively confirms the manager. Discovery still runs for every babysit — posture does not disable confirmed-manager detection or Step 7 upstack maintenance.

For a confirmed managed stack, inspect the manager's ordered entries once before choosing the active layer; this is a read-only look at the order, not multi-PR monitoring. Resolve **posture** per the table in `references/stack.md` before any review/CI work. If posture is still `target` and the requested middle PR has an unsettled downstack layer, offer once to begin at the lowest unsettled non-draft layer and proceed upward (`stack-ready`), with target-only as the alternative; do not silently redirect review/CI work to another PR. If posture is already `stack-ready` or `stack-land` and the requested PR has an unsettled downstack layer, begin at the lowest unsettled non-draft layer without asking (downstack-to-upstack). If all downstack layers are settled, begin on the requested PR. When the requested PR already looks ready or later settles under `target`, offer once to continue to the immediate open non-draft upstack layer if it needs work (accepting selects `stack-ready` for the rest of the run). That one-time offer expands the babysit scope on an already confirmed managed stack — it is **not** a proactive suggestion to create or adopt PR stacks. An explicit request to babysit the managed stack counts as `stack-ready` acceptance, so do not ask redundantly. In `mode:pipeline`, which cannot ask, continue beyond the requested PR only when the invocation already supplied `posture:stack-ready`, `posture:stack-land`, or equivalent stack-wide scope; otherwise return the next candidate as a residual.

Once `stack-ready` or `stack-land` is in effect, follow the exact-head alignment and `--continue-invocation` transition in `references/stack.md`. Preserve the recorded invocation ID, start time, budget, dead time, and posture at each layer; honor draft, human-decision and monitoring boundaries.

**Old-PR intake comes before the checkout gate.** On a fresh invocation, run `references/intake.md` here. Its assessment only reads, so a PR you cannot push to still gets a verdict; a Rework or Close verdict stops (or returns, in `mode:pipeline`) before any snapshot or watcher. A user request to take the PR over goes to `references/takeover.md` instead of the gate below.

## Align to the exact PR head

Before delegated mutations, read the PR's `headRepository`, `headRepositoryOwner`, `headRefName`, `headRefOid`, and `maintainerCanModify` using the scoped base repository. Match the head repository URL to a verified JJ remote and separately establish direct-push authority for the exact head ref (including fork restrictions and branch rules). A permission denial or unknown push authority is a safe stop; offer takeover when head access is the blocker.

Use `jj status` and inspect `@` and `@-` before changing the checkout. A clean workspace here has no unrelated tracked changes, conflicts, in-flight work, or ignored files that the target checkout would overwrite. Preserve existing local bookmarks and unrelated work. Stop on an ambiguous remote/bookmark, dirty or conflicted state, or evidence of a stale/racing head.

Fetch only the verified head bookmark (`jj git fetch --remote "exact:<remote>" --branch "exact:<head-ref>"`) and verify its full OID still equals the live PR head. Verify the local head bookmark and its matching tracking relationship with `jj bookmark list --all-remotes`; if unambiguous and absent locally, `jj bookmark track "<head-ref>@<remote>"` can establish tracking for that exact pair. Never overwrite a conflicting or divergent local bookmark. A clean `@` empty directly above the verified head is already aligned; otherwise align an eligible clean workspace with `jj new <verified-head-oid>` when needed. Check the new `@` is empty, conflict-free and has that exact sole parent. Revalidate the remote head before delegation. Pass the explicit `{workspace root, head repository, bookmark, remote, head OID}` to every publishing delegate; neither an equal commit ID alone nor a same-named bookmark on another remote identifies the push target. This verification and alignment need no new approval within an authorized watch.

For managed stacks use the same JJ alignment for each layer; see `references/stack-commands.md` for the separate manager-side compatibility check. If the manager cannot safely operate from the verified JJ workspace, retain the managed status and surface the blocked operation; never invent membership or bypass the manager to land a layer.

Then decide **how the watch sustains itself** — a skill can't be re-invoked by magic once its turn ends, so *you* set up the loop. **The default is a self-sustaining, in-session watch: you do not do one tick and hand back a resume command.** Read `references/watch-loop.md` once here for the mechanics; later steps cite its sections rather than re-reading it. Then:

**User-runnable resume syntax.** Print `/ce-babysit-pr <url>` and append the same `posture:stack-ready` or `posture:stack-land` token when the posture differs from `target`. Use one inline invocation.

- **Self-sustaining in-session watch (default).** Keep monitoring until a stop condition is met. By default, run `pr-snapshot watch`, the deterministic change detector, and wait for its `BABYSIT_WAKE` output using the harness's tools. When host instructions dictate how PR waits work, the host's mechanism replaces the detector (`references/watch-loop.md`, **Choosing the wake source**). The detector polls without agent tokens; each wake returns control to this agent for one tick of judgment and sub-skill calls. The detector exits on each wake, so re-arm it after the tick. Never collapse those judgments into a shell script. `references/watch-loop.md` defines scheduling and wake handling.
- **Checkpoint.** Use checkpoint mode only when the user requests it or nothing can wake this agent. Run exactly one tick, persist, report, and print the resume invocation. Say monitoring is paused. Never fake a loop with a foreground `sleep`, or end the turn promising to continue with no wake source armed.
- **Pipeline** (`mode:pipeline`, set by an orchestrator like `lfg`) — run **bounded synchronous ticks in-line**: the orchestrator is the scheduler, so loop ticks yourself (snapshot → act → re-snapshot) until the **pipeline stop** (Step 3), then return. Fully non-interactive. See `references/pipeline.md` for what differs — a different stop condition, residuals returned in the structured result, and a structured return — and read `references/watch-loop.md` for its bound.

**Durability.** The in-session watch is session-bound; re-invoke from the same workspace to recover the persisted state. If an already authorized unattended watch must outlive the session, use an available host scheduler with an explicit absolute workspace root and the exact PR and posture. Persist consequential decisions; a headless run reconstructs from disk without this conversation. Honor an explicit mode or monitoring opt-out; otherwise state the supported mode and proceed without reapproval.
