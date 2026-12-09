# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Capture one verified comparison base and reviewed head as full commit IDs. Reuse the pair for the file inventory, diff, counts, base policy, and all later review. Use [JJ's revision and diff commands](https://docs.jj-vcs.dev/latest/git-command-table/) from the absolute source workspace root: `(cd "$workspace_root" && jj ...)`. `jj log --no-graph -r '<revision>' -T 'commit_id ++ "\n"'` must return exactly one ID. For a derived merge base, resolve `heads(::<verified-base-tip> & ::<verified-head>)` and require a unique result. Once pinned, use `jj --ignore-working-copy` for source reads to avoid re-snapshotting.

For repository-scoped GitHub commands, first verify that `(cd "$workspace_root" && jj git root)` succeeds and returns this repository's backend. Run each GitHub call as `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`, or export the verified value in that same shell. Resolve the GitHub repository from the verified JJ remote URL; use explicit `--repo` where needed, and never infer the current PR from the backend's HEAD.

**If `base:` argument is provided (fast path):**

The caller supplied the comparison base. Resolve that exact JJ revision (e.g. a commit ID, `main@origin`, or a local bookmark), and snapshot the current `@` once to capture the reviewed head. Skip auto-detection and merge-base computation. **Do not combine `base:` with a PR number or branch target.** If both are present, stop with an error: "Cannot use `base:` with a PR number or branch target — `base:` implies the current checkout is already the correct branch. Pass `base:` alone, or pass the target alone and let scope detection resolve the base."

**If a PR number or GitHub URL is provided as an argument:**

Do **not** change the workspace revision. Scope comes from GitHub read APIs plus optional local alignment when the workspace already carries the PR.

**Skip-condition pre-check.** Before scope detection, run a PR-state probe:

```
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view <number-or-url> --json state,title,body,files)
```

Apply skip rules in order:

- `state` is `CLOSED` or `MERGED` -> stop with reason `PR is closed/merged; not reviewing.`
- **Trivial-PR judgment**: use one lightweight native subagent. Read `references/subagent-model.md` first and resolve its cheapest capable tier subject to model permission, inherited-model suitability, and nesting depth. Give it the title, body, and paths. Ask: "Is this an automated or trivial PR that does not warrant a code review? Consider dependency lock-file or manifest-only bumps, automated releases, and version increments without substantive code changes. When in doubt, answer no." If the judgment returns yes, stop with `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.` If delegation fails or returns no usable judgment, record the actual constraint and continue reviewing rather than skipping.

When any skip rule applies, stop without dispatching reviewers. **Default mode:** emit the reason as plain text. **`mode:agent`:** emit JSON only — `{"status":"skipped","reason":"<same message>"}` — so programmatic callers can parse the outcome. **Standalone**, **`base:`**, and **branch-remote** paths are unaffected. **Draft PRs are reviewed normally.**

If no skip rule applies, fetch PR metadata **without changing the working copy**:

```
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view <number-or-url> --json title,body,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,url,files,reviews,comments)
```

Use `files[].path` for the remote inventory. `hasPriorComments` is true if there is any nonempty review body, any non-approval review, or any comment.

**`local-aligned`** requires all three checks: the applicable local bookmark matches `headRefName` (resolve it on the workspace line, including `@-` when `@` is empty; do not infer it from the workspace's name); the PR is not cross-repository; and `<headRefOid> & ::<captured-local-head>` resolves to the PR head. Resolve the captured `baseRefOid` from the verified base repository, derive the comparison base against the captured local `@`, and use the exact local pair. Include committed and working-copy changes, with no appended remote hunks. Note `scope: local-aligned (PR; local tree diff)` in Coverage.

**`pr-remote`** applies otherwise. Set the logical marker `BASE:` to `pr:<number-or-url>`. Capture the raw diff with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr diff <number-or-url> --color=never)`; stop with an actionable error if it fails. Verify the metadata's head/base IDs and file inventory still describe the diff; if the PR moved, discard the inconsistent capture and repeat against stable metadata or stop. Never silently substitute local hunks.

For remote source context, verify both exact PR commit IDs in JJ; when absent, best-effort fetch their exact bookmarks with `(cd "$workspace_root" && jj git fetch --remote "$verified_remote" --branch "exact:$bookmark")`. Only fetch a fork head from a remote whose URL is verified against the head repository, or use the exact head if already present. A fetched same-name bookmark is not proof of identity: resolve and compare to the captured ID. Resolve the unique comparison base for the exact tip/head, confirming against GitHub's compare `merge_base_commit.sha` for that pair where needed to establish the same base as the PR patch. `PR_BASE_REF` is that proven comparison base, never the moving target tip. Keep the logical marker separate. Carry `<pr-head-ref>` and `<pr-base-ref>` only when verified, plus `<pr-scope-mode>pr-remote</pr-scope-mode>`.

If either endpoint is unavailable, name the missing verification in Coverage; use only the captured remote hunks for checks requiring that missing revision. Do not use the current workspace as a surrogate. Read remote paths using `jj file show -r "$PR_HEAD_REF" -- <path>` from the absolute workspace root when available.

**If a branch name is provided as an argument:**

If `<branch>` is the uniquely verified source bookmark on the workspace line, take the standalone path. Otherwise do not change the working copy:

1. Look up its PR explicitly with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view <branch> --json baseRefName,url,headRefName)` on the verified GitHub repository. If an associated PR exists, use the PR path.
2. Otherwise resolve the requested remote bookmark on the verified remote (e.g. `<branch>@origin`, fetching that exact bookmark if needed), or the exact local bookmark when appropriate. If the requested branch cannot be verified, stop rather than picking another ref.
3. Resolve the verified default base as in standalone; derive a unique comparison base against the pinned branch head. Use that exact pair, set `branch-remote`, and pass `<pr-scope-mode>branch-remote</pr-scope-mode>` and `<branch-head-ref><captured-head-id></branch-head-ref>`. Read sources from that head with `jj file show`, or from the provided hunks.

**If no argument (standalone on current branch):**

Snapshot `@` once and capture its ID as the reviewed head. Look up the PR by an explicit, verified source bookmark when known, including the parent of an empty `@`. Prefer that PR's verified base ref, else the verified remote's default bookmark (GitHub `defaultBranchRef` via the scoped `gh repo view`, or a verified project JJ trunk); derive the unique comparison base. If no base can be verified, stop rather than reviewing only `@` versus its parent and missing committed changes.

**Materialize the local JJ pair or the verified branch pair.** In the following commands `$base` and `$head` are immutable IDs:

```bash
(cd "$workspace_root" && jj --ignore-working-copy diff --from "$base" --to "$head" --name-only)
(cd "$workspace_root" && jj --ignore-working-copy diff --from "$base" --to "$head" --git --context 10)
```

Use the first result for `FILES:` and the second for `DIFF:`. For every scope, save the successful patch before filtering; retain the path, deletion mode, and index header for each whole-file deletion and strip its body, e.g. `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. A reviewer that needs a deleted body reads it from the exact comparison base. Treat filtered output only as reviewer context; Stage 1b computes counts from the immutable pair, not that output.

**Untracked file handling.** The local review includes everything JJ tracks in the captured `@`, including new files that snapshot auto-tracks. Out-of-snapshot paths are out of scope. Check snapshot/status warnings and in local scope compare the worktree file inventory against `jj --ignore-working-copy file list -r "$head"` if needed to identify untracked paths; exclude workspace metadata, and do not list ignored files as review changes. Record excluded untracked paths, or an inability to establish the exclusion list, in `UNTRACKED:` and Coverage. Never read unrelated files in a remote review. If local inputs change after capture, use the pinned sources for evidence and recheck alignment before applying anything.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `SCOPE_MODE` to the Stage 1 scope mode and `DIFF_A`/`DIFF_B` to the exact captured comparison base and head. Omit neither flag, even if an unavailable remote endpoint means its value is empty. Do not recompute a merge base here.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ]; then
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>")
else
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --local --docs-root "<root>")
fi
```

An empty, invalid, or ambiguous endpoint yields unknown scope and forces full review; it never substitutes the local `@`. `hard_block_full` covers the named path classes, uncounted files (including unmarked binary and conflicted files), and `size_band: large` (at least 200 executable non-test added-plus-deleted lines). Whole-file deletions are excluded from the executable size floor; the helper lists them in `deleted_files` and separately reports `deleted_exec_nontest_lines` and `deleted_band`. The comparison base's root and nested `.gitattributes` are read with `jj file show`. Last matching `linguist-generated` attribute wins, including a nested rule; `-linguist-generated` or `linguist-generated=false` clears it. Head-only rules do not apply. List `generated_files` in Coverage on every path: these remain in the review but contribute neither size counts nor `uncounted_files` even when binary. A failed scope calculation does not establish that there are no generated files.

`silent_pass_classes` names guards for consequence assessment, and `signals` are path heuristics. Neither awards lite, and a count below the floor decides nothing on its own. After this stage apply the depth gate before reading any later reference. Stage 3 still judges content-based risk. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as reviewer-selection inputs. `declared_packs` comes from local config alone (`pack_roots` is always 0); it is `null` in remote scope and no resolver runs. In local scope, `null` means the helper could not tell; read the config's `packs:` key yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the workspace only in `local-aligned` scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-code-review"
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  [ ! -L "$dir" ] && (umask 077; mkdir -p "$dir") &&
    [ ! -L "$dir" ] && [ -O "$dir" ] && [ -w "$dir" ] || exit 1
done
RUN_DIR=$(umask 077; mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d-%H%M%S)-XXXXXXXX") || exit 1
RUN_ID=${RUN_DIR##*/}
echo "$RUN_DIR"
```

### Stage log

Every run records what each stage cost, so the thresholds this skill uses can be set from measured runs. The record is `<run-dir>/stages.jsonl`, written only by the bundled script below; the receipt writer folds it into `metadata.json` at the end (`summarize`, named where each path writes its receipt). Open the scope stage now, in the same shell call that printed the run directory when you can:

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/run-log.py" event --run-dir "$RUN_DIR" --start scope
```

Every later boundary is the same call with `--end <stage> --start <stage>` in one invocation, and `--reviewers`, `--candidates`, `--tokens` (only when the host handed you a count), or `--fact key=value` for what that stage learned. The stage names are fixed: `scope`, then `review` and `receipt` on lite and focused (with `peer` overlapping `review` on focused), or `select`, `dispatch`, `validate`, `merge`, and `report` on the full spine (with `peer` overlapping `dispatch`). Fold the call into a shell call the step already makes wherever one exists; a boundary is never its own turn.

### Stage 1d: Stage the review policy

**Goal:** the repository's review policy, read from a copy the change under review cannot have edited, staged where every later reader finds it.

A review policy is a `REVIEW.md` file: instructions for how review behaves in this repository, such as what each severity means here, paths or classes of finding to skip, a cap on minor findings, the evidence a class of finding needs, or checks to run on every change. Claude Code Review reads the same file. It is not a criteria file: it neither supplies criteria nor displaces them, so Stage 1c's precedence ignores it.

- **Which files.** The root `REVIEW.md` governs the whole change. A `REVIEW.md` in a directory that is an ancestor of a changed file adds to the root file for the paths under it.
- **Which copy.** Read each file from the Stage 1 base (`BASE:`, or `PR_BASE_REF` in `pr-remote`), never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
