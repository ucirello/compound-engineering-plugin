# Determining the reviewed diff and scope

## Stage 1: Capture the comparison

Find the absolute workspace root (`jj workspace root`). Run all JJ commands from that directory, including commands that take a revision or fileset; `-R` does not change cwd. Run repository-scoped GitHub CLI calls as `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`. Verify the remote repository identity before trusting its refs.

- **`base:`** Review the current JJ tree against exactly the supplied base. Resolve `base:` and `@` to single full commit IDs; reject a missing or ambiguous endpoint. Do not combine `base:` with a PR or named bookmark target.
- **Standalone:** Determine the current bookmark from `@` or its parent when `@` is empty; do not guess between ambiguous bookmarks. Prefer the associated PR's base bookmark, otherwise the verified default bookmark of the repository's remote. Resolve the unique common ancestor with `jj log --no-graph -r 'heads(::(<verified-base>) & ::(<captured-head>))' -T 'commit_id ++ "\n"'`, using the captured `@` as head. If the base or merge base cannot be established, stop; reviewing only the current change would silently omit commits.
- **Named bookmark:** Prefer its verified open PR when GitHub identifies one. If the bookmark identifies the current line of work, use the standalone path; otherwise resolve the local bookmark or the exact remote bookmark. Fetch when needed with `jj git fetch --remote <verified-remote> --branch 'exact:<bookmark>'` and use `<bookmark>@<verified-remote>` only after verification. Capture that commit and the unique common ancestor with the verified default base as above. Set `branch-remote`; never switch the workspace.
- **PR number or URL:** Use `gh pr view <target> --json state,title,body,baseRefName,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments` with the repository scope above. Stop on closed or merged PRs. Before review, request a native lightweight skip judgment on title, body, and file paths, following `subagent-model.md`; skip only a clear automated or trivial PR, such as a version-only release with no substantive change. If judgment is unavailable or uncertain, review. Review draft PRs normally. In `mode:agent`, skips emit only `{"status":"skipped","reason":"<reason>"}`.

  Mark a PR `local-aligned` only if its verified same-repository head bookmark identifies this workspace's line of work and `jj log -r '<verified-PR-head> & ::<captured-workspace-head>'` proves the expected `headRefOid` is an ancestor. An empty working-copy change above that head is aligned; unpushed local work on that line is included. Use the resolved PR base bookmark and unique common ancestor with the captured workspace head. Do not combine this diff with GitHub hunks.

  Otherwise mark `pr-remote`. Capture the exact PR pair from GitHub: query the PR's base/head SHAs and the compare API's `merge_base_commit.sha` for those SHAs; bind the files and patch to that comparison, rechecking PR metadata if using `gh pr diff` or the PR files API. Save and check the actual `gh pr diff` exit status before filtering output. Best-effort fetch only from verified remotes (or resolve an exact commit already present); compare every resolved endpoint to the expected full ID. For a fork use the verified head repository or omit the head ref; never assume the same-named `origin` bookmark is its head. When exact local refs are unavailable, use the verified GitHub diff and files; leave missing endpoint fields empty and name fetch/mismatch failures in Coverage. If no stable GitHub patch can be obtained, stop instead of checking out the PR. Carry the logical `BASE: pr:<target>` marker plus `PR_BASE_REF` (actual comparison base) and `PR_HEAD_REF` (actual reviewed head) when verified.

For resolved endpoints capture `FILES:` with `jj diff --from "$DIFF_A" --to "$DIFF_B" --name-only` and the patch with `jj diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10`. Keep the raw patch for mechanical scope and strip only whole-file deletion bodies from the reviewer copy (keep `diff --git`, `deleted file mode`, and `index` headers). Include scope mode and exact available endpoints in all reviewer and validator prompts; for branch-remote include `<branch-head-ref>` and for pr-remote include `<pr-head-ref>` and `<pr-base-ref>` when available. `local-aligned` can inspect the workspace only while it still matches the captured head. Remote scope inspects `jj file show -r <head> <path>` or provided hunks, never local working files. A whole-file deletion body comes from the comparison base when needed.

JJ snapshots ordinary newly tracked files in `@`; honor repository snapshot rules and caller exclusions. Do not force-track ignored or untracked paths. Identify snapshot-excluded untracked files from `jj status` and its snapshot diagnostics when present and list them in `UNTRACKED:` scope notes and Coverage; do not confuse them with new files already captured in `@`. Leave ignored content alone.

## Stage 1b: Compute scope signals

From the workspace root, use the absolute skill directory and a working Python 3:

```bash
python3 "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>"
```

For local scope include `--local`; for remote scope always pass both flags, even when a fetch left one empty. The helper compares the two endpoints as supplied; it never substitutes a parent or recalculates a merge base. An invalid or unavailable endpoint forces full review, without invented counts. Unmarked binary, conflicted, and otherwise uncounted files also force full review. Additions plus deletions in executable non-test files reaching 200 force full; whole-file deletions are recorded separately in `deleted_files`, `deleted_exec_nontest_lines`, and `deleted_band` and excluded from the executable size floor. `changed_lines` includes countable whole-file deletions.

`.gitattributes` from the comparison base controls `linguist-generated`. Apply rules from root to the file's closest ancestor, with the last matching assignment winning; `-linguist-generated` and `linguist-generated=false` clear the mark. A mark introduced only in the reviewed head does not apply. `generated_files` names excluded paths: they contribute neither lines nor uncounted files, even when binary. Name those paths in Coverage rather than treating the scope as silently complete.

`hard_block_full` and `silent_pass_classes` feed the Review depth gate in `modes-and-output.md`; named silent-pass classes require consequence assessment, not automatic escalation. Below the floor the agent still judges risk. `signals` are heuristics, and `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` feed reviewer selection. `declared_packs` is a local parse-only check of `compound.yaml`, with `pack_roots` always 0. It is `null` remotely; locally a `null` means to inspect the `uses:` key directly. Apply the depth gate before reading later review phases.

## Stage 1c: Map criteria and allocate run artifacts

Enumerate `CODING_STANDARDS.md`, `AGENTS.md`, and `CLAUDE.md` in the exact reviewed tree (`jj file list -r "$DIFF_B"`), retaining only files whose directory is an ancestor of a changed path. Use every applicable `CODING_STANDARDS.md` cumulatively; nearest directory wins conflicts. Only use instruction files for paths without governing coding standards. Treat declared packs as separate review evidence. Report unavailable criteria discovery in Coverage; do not equate a failed search with an empty mapping.

Create a private unique run directory under the workspace's ignored `.tmp/rocketclaw/code-review/`. Verify that the scratch path is real, contained and user-owned, rejecting symlinks and unsafe parents. Use `umask 077` and `mktemp -d "$scratch_root/review.XXXXXXXX"` after creating the root; do not use system temporary storage. Confirm JJ ignores the new run directory before generating artifacts. All paths, including failure evidence, use this directory.

### Stage log

Write `<run-dir>/stages.jsonl` through `scripts/run-log.py`; use `event --run-dir "$RUN_DIR" --start scope` when allocating the run. Later boundaries combine `--end <stage> --start <stage>`, with `--reviewers`, `--candidates`, `--tokens` (only if supplied by the host), and `--fact key=value` when known. The stages are `scope`, `review` and `receipt` on lite/focused; `select`, `dispatch`, `validate`, `merge`, and `report` on full; `peer` may overlap `review` or `dispatch`. Fold calls into adjacent shell work where possible. The receipt writer runs `summarize` as `modes-and-output.md` specifies.

## Stage 1d: Stage the review policy

Find root and governing ancestor `REVIEW.md` files at the exact comparison base, including PR-remote. Read their base versions with `jj file show`; a policy added or edited at the head cannot govern its own review. Scope each nested policy to its changed descendant files. Resolve standalone `@<path>` include lines from root `REVIEW.md` at that same revision, one level deep; skip files already read as criteria. Stage these with source and governance headings in `<run-dir>/review-policy.md`. A genuinely absent file requires no artifact; a failed read or unavailable comparison base is a Coverage limitation. Note any unapplied change to the policy in Coverage.

## Task visibility

If native task tracking is available, track outcomes once scope is resolved; add conditional work only when selected. Update meaningful transitions instead of simulating a task list in chat.
