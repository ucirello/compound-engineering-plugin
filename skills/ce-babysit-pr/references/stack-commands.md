# Managed-stack CLI recipes

Load this file when the active run uses a confirmed managed stack (`manager_status == "confirmed"`) and needs `gh stack` command recipes. Soft-depend on the CLI: if `gh stack` is missing or exits unavailable (e.g. code 9), surface a clear residual — do not invent managed membership from topology.

Always non-interactive. Scope every recipe to the verified absolute workspace root and export `GIT_DIR=$(jj git root)` there as in `references/setup.md`. Prefer JSON/view probes and explicit branch names. Substitute `<tracking-remote>` with the stack branches' actual JJ tracking remote. If the manager cannot perform an operation with the verified colocated layout and current policy, use the managed-stack residual.

## After an owned push on the active layer (dependents exist)

```bash
gh stack rebase "<first-open-dependent-branch>" --upstack --no-trunk --remote <tracking-remote>
gh stack push --remote <tracking-remote>
```

Starting at the first dependent excludes the active target from the cascading rebase. Quote the branch name — bookmark names may contain shell metacharacters. On conflict: `gh stack rebase --abort`, then surface a needs-human / stack-sync residual. After authorized manager mutations, re-import manager-published refs with `jj git import` when needed and verify JJ state before further work; do not overwrite unrelated bookmarks.

## Check out a layer on a fresh checkout

```bash
gh stack checkout <PR_NUMBER>
```

Use the PR number, which pulls the stack from GitHub. A branch name only resolves stacks already known locally. Use this only for an authorized clean workspace with no conflicting tracked or ignored work. After the manager checkout, verify the recorded layer and revalidate JJ bookmarks and working-copy alignment using `references/setup.md`; stop if the manager and JJ disagree.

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
