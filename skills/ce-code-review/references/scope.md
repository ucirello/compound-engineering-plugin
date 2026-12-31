# Determining the reviewed diff and scope

## Stage 1: Resolve the exact endpoints

Run from the absolute JJ workspace: resolve `jj workspace root` from the absolute invocation directory, then set the shell and worker cwd to the returned root. Use the current JJ CLI. Scope selection never switches or edits the workspace. Every repository-scoped GitHub call runs there with `GIT_DIR=$(jj git root) gh …`; verify `jj git root` succeeds before invoking `gh`.

Resolve revsets to **one full commit ID** using `jj log --no-graph -r '<expression>' -T 'commit_id ++ "\n"'`. Resolve `@` after snapshotting current work; its tree includes tracked edits and additions imported by JJ. Inspect `jj status` and snapshot diagnostics for conflicts and paths JJ could not snapshot. List known omissions in Coverage. Do not pretend that JJ has Git's index or separate staged/unstaged trees. Record `BASE:`, `FILES:`, `DIFF:`, and `UNTRACKED:` (known omitted paths only).

- **`base:<revision>`:** use that exact base against `@`. Do not infer a fork point. Reject combining this with a PR or bookmark target.
- **Standalone:** resolve the intended base bookmark from caller context, the configured upstream default, or repository metadata; stop if indeterminate. Find the single divergence point with `heads(::(<base-id>) & ::(<head-id>))` and compare that pinned base to pinned `@`. If there is no unique base, stop. A bookmark is the argument for branch review; it does not make `@` a named branch. Report a branch label only when explicitly selected or unambiguously associated with the checkout.
- **Explicit bookmark:** use standalone only if the bookmark actually names `@` or the verified current bookmark ancestor for this work. Otherwise try a PR lookup for the target bookmark; if none, resolve the exact local bookmark or fetch the remote bookmark with `jj git fetch --remote <remote> --bookmark <name>` and verify the pinned result. Review the unique divergence point against the bookmark tip, setting `branch-remote` and `<branch-head-ref>`; never use working-copy paths for remote changes. Stop if either endpoint cannot be resolved.
- **PR number/URL:** use scoped `gh pr view <target>` to read state, title, body, file paths, base/head names and OIDs, fork flag, URL, and prior reviews/comments. If closed or merged, skip. For trivial automated changes, ask a native lightweight worker using `references/subagent-model.md` for the skip judgment (lockfile-only or routine release bumps may qualify; uncertainty means review). If unavailable, continue and record the omitted check. Skips return plain text in default mode or `{"status":"skipped","reason":"<same reason>"}` in agent mode. Review drafts normally.
  - Verify the PR repository and head with metadata. Classify `local-aligned` only for a non-fork PR whose head OID is an ancestor of pinned `@` **and** whose intended current bookmark matches the PR head. Resolve the **unique** base/head divergence as above and compare it with `@`; keep the working tree as sole source of diff and file evidence.
  - Otherwise use `pr-remote`. Keep `BASE:pr:<target>` as logical label. Fetch only the appropriate named bookmarks with `jj git fetch`; do not fetch an identically named fork head from the wrong repository and label it as the PR. Verify the full `headRefOid` before setting `PR_HEAD_REF`. Pin the PR's effective merge base as `PR_BASE_REF`; use verified metadata base OID and head OID and a unique divergence point, or authoritative immutable PR comparison metadata. A current remote base bookmark is not itself proof of the PR range. If either endpoint cannot be verified, keep the missing endpoint empty for the scope helper, say why in Coverage, and use only the saved successful `GIT_DIR=$(jj git root) gh pr diff <target> --color=never` and metadata files. Stop on diff failure; do not fall back to workspace paths. Include `<pr-scope-mode>pr-remote</pr-scope-mode>` and available pinned refs.

For pinned endpoints, use `jj diff --from "$DIFF_A" --to "$DIFF_B" --name-only` and `jj diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10`. The latter flag is JJ's patch format. Strip whole-file deleted bodies from the saved patch only after validating successful command completion, leaving the deleted file mode, index and paths. Apply the same rule to the saved PR patch fallback. Read a deleted body only if needed, using `jj file show -r "$DIFF_A" -- "file:$path"`. For remote reviewed file content use `jj file show -r "$DIFF_B" -- "file:$path"` or the supplied hunks. Never inspect the unrelated workspace file as remote evidence.

## Stage 1b: Compute scope signals

Run the bundled helper from the workspace root. Use `python3` or another verified Python 3 interpreter, and set `SKILL_DIR` to the absolute directory of the loaded `SKILL.md`.

```bash
if [ "$SCOPE_MODE" = pr-remote ] || [ "$SCOPE_MODE" = branch-remote ]; then
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>"
else
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --docs-root "<root>"
fi
```

Local mode compares the pinned base to the current `@`; verify that working copy remains the same snapshot used to stage the diff. Remote mode always passes both flags, even when a ref is unavailable. Empty, ambiguous, or invalid endpoints produce unknown scope and a full floor. The helper compares exactly those two trees, never re-resolves their divergence. For countable, non-generated executable files it reports raw `production_lines_added`, `production_lines_deleted`, `test_lines_added`, and `test_lines_deleted`, including whole-file deletions. `exec_lines` (test and production together) and `exec_nontest_lines` exclude whole-file deletions. **200** or more executable production lines in the non-deletion band force full. Whole-file deletions have their own `deleted_files`, `deleted_exec_nontest_lines`, and `deleted_band`, and still contribute to `changed_lines` when countable. The helper also reports unclassified lines by extension. Uncounted binaries and conflicts force full. Renames use the destination path and mode; deletions use the source path and mode. Root basenames and paths in nested directories both count.

`generated_files` is the sorted list of changed paths marked by `.gitattributes` in the **resolved base** only. The last matching `linguist-generated` rule wins; deeper applicable files override parent files, and `-linguist-generated`, `!linguist-generated`, or `linguist-generated=false` clear the mark. A new or edited mark only at head does not apply. Generated files are excluded from line counts, size bands, and `uncounted_files`, but still participate in path-based routing, including hard-block path classes, silent-pass guard signals, test-path detection, and agent-surface detection. Review their generators, inputs, and representative outputs where material; list the generated files and what was sampled or omitted in Coverage in every output mode.

Apply the depth gate from `references/modes-and-output.md` before later stages. `hard_block_full` is a floor; small size never awards lite. `signals` and `silent_pass_classes` inform the consequence assessment. `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` feed reviewer selection. `declared_packs` reads only root `compound.yaml`, never resolves packs here, and leaves `pack_roots` at zero. Remote mode returns `null` for declarations; local `null` means inspect the root `uses:` key yourself.

## Stage 1c: Map criteria and stage artifacts

Enumerate candidates from the reviewed tree (`jj file list -r <pinned-head>`), never the unrelated local workspace in remote mode. Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep only candidates whose directory governs a changed file. For each changed file, use all applicable `CODING_STANDARDS.md` files with the nearest file winning conflicts. Use instruction files only when no standards file governs the path. A path without criteria is complete; inability to read the scoped tree is a Coverage gap. Declared packs supply separate learnings review.

Create a private workspace-local run directory for every path. Check each parent beneath the workspace root for symlinks, current-user ownership, and containment; stop if unsafe. Then create it with restricted permissions:

```bash
umask 077
SCRATCH_ROOT="$WORKSPACE_ROOT/.tmp/rocketclaw/ce-code-review"
mkdir -p "$SCRATCH_ROOT" || exit 1
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d-%H%M%S)-XXXXXX") || exit 1
printf '%s\n' "$RUN_DIR"
"$PY" "$SKILL_DIR/scripts/run-log.py" event --run-dir "$RUN_DIR" --start scope
```

Keep every temporary file in this local tree. Use `run-log.py event` for stage transitions with `--end <stage> --start <stage>`, optional `--reviewers`, `--candidates`, `--tokens` when reported by OpenCode, and `--fact key=value` for scope facts. Stages are `scope`, `review`, `receipt` on lite/focused or `scope`, `select`, `dispatch`, `validate`, `merge`, `report`, `receipt` on full; use `peer` for the overlapping native cross-model pass. `run-log.py summarize` folds the ledger into the receipt. Use native task tracking if available for meaningful outcomes.

## Stage 1d: Stage the review policy

Enumerate root and governing nested `REVIEW.md` paths at the resolved base, not head, and read with `jj file show -r "$DIFF_A" -- "file:$path"`. A root `@<path>` line includes that file at the same ref one level deep; skip already loaded criteria and paths outside the workspace tree. Write `<run-dir>/review-policy.md` with file headings and governed paths. Policy controls severity, exclusions, caps, checks and evidence, separate from criteria. Report base policy that was unreadable and head-added/edited/deleted policy that was not applied. No policy at the base is a complete result.
