# Managed-stack CLI recipes

Load this file when the active run uses a confirmed managed stack (`manager_status == "confirmed"`) and needs `gh stack` command recipes. Soft-depend on the CLI: if `gh stack` is missing or exits unavailable (e.g. code 9), surface a clear residual — do not invent managed membership from topology.

Always non-interactive. Run every command from the verified absolute JJ workspace root with `GIT_DIR=$(jj git root)` checked and exported as in `references/setup.md`. Use JSON/view probes and explicit branch names. Substitute `<tracking-remote>` with the verified stack bookmarks' actual tracking remote; never default to `origin` when the run resolved a different remote. A manager operation that touches the checkout requires verified colocation (`jj git colocation status`), a clean workspace, and evidence that the manager recognizes this worktree and target. Treat incompatibility as a stack residual. Re-probe with JJ after manager writes; verify bookmark OIDs and workspace state before resuming.

## After an owned push on the active layer (dependents exist)

```bash
gh stack rebase "<first-open-dependent-branch>" --upstack --no-trunk --remote <tracking-remote>
gh stack push --remote <tracking-remote>
```

Starting at the first dependent excludes the active target from the cascading rebase. Quote all branch and remote arguments. On conflict: `gh stack rebase --abort`, then surface a needs-human / stack-sync residual.

## Initialize the manager for a confirmed layer

Use JJ's exact-head alignment in `references/setup.md`. When remote confirmation found the stack but the local manager has not loaded it, a compatible manager may initialize it in the verified clean colocated workspace:

```bash
gh stack checkout <PR_NUMBER>
```

Use the PR number, which pulls the stack from GitHub. A branch name only resolves stacks already known locally. This is a manager setup operation, never a discovery probe; afterwards verify exact JJ head alignment, clean state, and the expected manager membership. If the manager cannot identify the intended workspace or safely initialize there, leave a residual.

## Discover order / next open layer

```bash
gh stack view --json
```

## Land one prefix (only under `posture:stack-land`)

Merge the **bottom-most open settled** PR — `gh stack merge <PR>` merges the full stack prefix through that PR atomically. Never merge an upstack active PR while downstack PRs remain open when single-prefix landing is intended.

```bash
gh stack merge <BOTTOM_MOST_OPEN_SETTLED_PR> --yes --squash
gh stack sync --remote <tracking-remote>
```

Run the sync only after the merge succeeded. A sync after a failed merge rebases and pushes every layer, which restarts their CI and review. If the merge says another process is editing the stack, retry it shortly: that lock is temporary, and all worktrees of one clone share it.

Re-probe the landed PR before advancing: on merge-queue bases the CLI may succeed after enqueue while the PR stays OPEN — keep watching or return a queued residual until `pr_state` is `MERGED`. Only then treat the just-merged PR as a **layer transition** (stop watcher, re-probe, continue next open non-draft needing work with posture restated) — not a run-level Terminal stop for this babysit invocation.

## Forbidden on managed stack members

```bash
gh pr merge …
```

Use `gh stack merge` only. Under `posture:target` and `posture:stack-ready`, print the exact merge command when reporting ready-as-next; do not execute it.
