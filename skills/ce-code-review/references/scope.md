# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve the absolute `workspace_root` with `jj --ignore-working-copy workspace root`. Set the command working directory to that root for every repository operation. In examples, run a command in `(cd "$workspace_root" && ...)` or use the tool's working-directory argument. All repository-scoped `gh` calls use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`. Never update the workspace to select a review target. See [JJ revision sets](https://docs.jj-vcs.dev/latest/revsets/) and [working-copy tracking](https://docs.jj-vcs.dev/latest/working-copy/).

**Explicit `base:` and `head:` (revision range).** Handle this before capturing the working copy. From `workspace_root`, separately validate each supplied full hexadecimal commit ID with `jj --ignore-working-copy log --no-graph -r "commit_id($id)" -T 'commit_id ++ "\n"'`. Require a successful command and exactly one full ID matching the input (case-insensitive); otherwise stop before dispatch and name the invalid endpoint. Set `BASE` and `HEAD` to those exact IDs and use `revision-range` scope. Skip working-copy snapshots, bookmark discovery, PR lookup, and fork-point calculation. No PR or bookmark selector is allowed. Leave the branch field empty, set `head_sha` to the verified head, and do not enumerate untracked workspace files: all working-copy changes are outside this scope. In Coverage name both IDs and state that the working copy was excluded. Pass `<pr-scope-mode>revision-range</pr-scope-mode>` and the captured reviewed head to reviewers and validators. Use revision-only inspection and treat the range as report-only even if its head happens to match `@`.

**Capture the working copy and untracked paths for the other scopes.** Run `jj --color=never --config 'snapshot.auto-track="none()"' status` to snapshot changes to already tracked paths without auto-tracking new files. Set `UNTRACKED:` from its `Untracked paths` section; list these excluded paths in Coverage and continue without prompting. Files already tracked by JJ (including files explicitly added with `jj file track`) stay in scope. Capture the full working-copy commit ID with `jj --ignore-working-copy log --no-graph -r @ -T 'commit_id ++ "\n"'` immediately after status. If the working copy changes again, keep the captured ID for all later range calls. Resolve every endpoint to exactly one commit ID with the same JJ log template. Store the captured IDs and use `commit_id(<id>)` to avoid bookmark name collisions.

**Identify the current bookmark.** Inspect local and tracked remote bookmark evidence on `@` and `@-` and along the working-copy ancestry as needed. An empty `@` above a bookmarked commit still corresponds to that bookmark. Use an unambiguous relevant bookmark, verified against the task and ancestry; leave it unset rather than guessing if multiple sources fit. For a fork point, use `jj --ignore-working-copy log --no-graph -r "fork_point(commit_id($base_tip)|commit_id($head))" -T 'commit_id ++ "\n"'`, where both variables are resolved IDs. Require exactly one result. For an inferred default branch consult the associated PR's base first, then a verified default bookmark (or `trunk()` after verifying its resolution is the intended default, never its synthetic `root()` fallback).

**Explicit `base:` without `head:`.** Use the supplied revision exactly as the base and the captured working copy as head; skip automatic base detection. Accept an unambiguous JJ commit ID, bookmark (remote syntax `<bookmark>@<remote>`), or other single-revision expression. Do not combine `base:` with a PR or branch target; stop and tell the caller to pass one or the other.

**PR number or URL.** Run the state probe before scope detection:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR &&
  gh pr view "$pr" --json state,title,body,files)
```

- `CLOSED` or `MERGED`: stop with reason `PR is closed/merged; not reviewing.`
- **Trivial-PR judgment:** dispatch one native lightweight reviewer under `references/subagent-model.md`, with PR title, body and changed paths. Ask whether this is an automated or trivial PR that does not warrant review (e.g., manifest/lockfile-only dependency bump or version increment with no substantive code changes). When in doubt answer no. If dispatch is unavailable, continue the review and record why. On a yes, stop with reason `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.`

Emit skip reasons as plain text in default mode or `{"status":"skipped","reason":"<same message>"}` in `mode:agent`. Drafts are reviewed normally. The skip rules do not run on standalone, `base:`, or a branch without an associated PR.

Collect `number,title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,headRepository,headRepositoryOwner,url,files,reviews,comments` using scoped `gh pr view "$pr" --json ...`. Keep the paths in `files` and whether there are comments or nonempty/non-approval reviews. Only use **`local-aligned`** if the verified current bookmark matches `headRefName`, the PR is not cross-repository, and its exact `headRefOid` is an ancestor of the captured working copy (`jj log -r "commit_id($pr_head) & ::commit_id($local_head)" --no-graph -T 'commit_id ++ "\n"'` must return the PR head). These checks allow unpushed local fixes on top of the PR. Resolve the exact PR base tip and compute its unique fork point with the captured working copy. Use that range and report `scope: local-aligned (PR; local tree diff)`; do not append remote hunks.

Otherwise use **`pr-remote`**. Set `BASE:` to the logical marker `pr:<number-or-url>` and `FILES:` from PR metadata. Capture `DIFF:` using scoped `gh pr diff "$pr" --color=never`, preserving the command's exit status before filtering. If the diff fails or the PR's head/base IDs change during collection, reacquire the same verified scope or stop with an actionable error; never switch checkouts or mix scopes.

For remote inspection or local alignment, use objects already present at the exact IDs from GitHub, or fetch the named bookmarks without updating the working copy using `jj --ignore-working-copy --config git.abandon-unreachable-commits=false git fetch --remote "$verified_remote" --branch "$exact_branch_pattern"` (use `exact:` and verify the remote corresponds to the base/head repository). Do not create or retarget source bookmarks for review; avoid a fetch in the shared workspace if it would update a tracked local source bookmark. A fetch counts only when the exact captured ID is available; never accept a same-named bookmark from the wrong fork or a tip that advanced since capture. In `pr-remote`, set `PR_HEAD_REF` to the verified head ID, and `PR_BASE_REF` to the unique fork point of the verified base tip and PR head. When verification fails, leave the unavailable refs unset, record the reason in Coverage, and use available diff evidence; never assume `main`. In `local-aligned`, if the PR base cannot be verified, use the PR remote diff path and disclose why local changes could not be reviewed, or stop if that cannot satisfy the requested scope. Include `<pr-scope-mode>pr-remote</pr-scope-mode>` and the verified `<pr-head-ref>` / `<pr-base-ref>` in the Stage 4 bundle. Remote reviewers and validators inspect `jj --ignore-working-copy file show -r "$PR_HEAD_REF" -- "$path"` or the supplied hunks, never unrelated workspace files.

**Named bookmark.** If it is the verified current bookmark, use the standalone path. Otherwise check for a PR by passing the bookmark explicitly to scoped `gh pr view "$bookmark" --json baseRefName,url,headRefName`; prefer the PR path when found. If not, resolve `<bookmark>@<verified-remote>` (fetch if needed) or the exact local bookmark when it is the verified target. If it cannot be resolved, stop with an actionable error that suggests its PR URL/number or running with `base:` in the intended workspace. Resolve the verified default base and its unique fork point with that head. Set **`branch-remote`**, pass `<pr-scope-mode>branch-remote</pr-scope-mode>` and `<branch-head-ref>` with the captured ID; reviewers and validators use that revision or diff hunks and do not read workspace copies.

**Standalone.** Look for a PR by passing the verified current bookmark explicitly to scoped `gh pr view` (do not rely on checkout branch inference). Resolve its base or the verified default bookmark and use the unique fork point with the captured working-copy head. If a base cannot be resolved, stop; a parent-relative working-copy diff alone would miss earlier changes on the bookmark.

**Generate the captured range for every scope except `pr-remote`.** From `workspace_root`, collect `FILES:` with `jj --ignore-working-copy diff --from "commit_id($BASE)" --to "commit_id($HEAD)" --name-only` and `DIFF:` with the same endpoints and `--git --context 10`. Use those exact IDs again in Stage 1b. For every scope, omit whole-file deletion bodies from the captured patch only after verifying the producing command succeeded. For Git-format patch data use `awk '/^diff --git / { deleted=0 } /^deleted file mode / { deleted=1; print; next } !deleted || /^index / { print }'`; the deletion header/path remain. A reviewer who needs a deleted body reads the captured base revision, as `references/diff-scope.md` describes.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `SCOPE_MODE` to the Stage 1 scope mode and set `DIFF_A`/`DIFF_B` to its two endpoints:
- **`local-aligned` / `standalone` / `revision-range` / `branch-remote`** — `DIFF_A="$BASE"` and `DIFF_B="$HEAD"`, both verified IDs.
- **`pr-remote`** — `DIFF_A=<PR_BASE_REF>` and `DIFF_B=<PR_HEAD_REF>`.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ] || [ "$SCOPE_MODE" = "revision-range" ]; then
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>")
else
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --local-head "$DIFF_B" --docs-root "<root>")
fi
```

Revision-only scopes always pass `--base` and `--head`, even when a best-effort PR fetch left one value empty; the helper refuses to compute rather than substituting the working copy. For `revision-range`, do not use ambient `has_learnings_corpus` or local pack configuration to select learnings coverage. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (at least 200 added-plus-deleted executable non-test lines). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions contribute to overall `changed_lines`, but not the executable size floor: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`). `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local RocketClaw config names any Compound Pack, read from the config alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in revision-only scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the config's `packs:` key yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review** with `jj --ignore-working-copy file list -r "$reviewed_head"` from `workspace_root`. A criteria file that exists only in the reviewed tree must appear, and one deleted there must not. If the reviewed head cannot be read, record a criteria search gap; never substitute an unrelated workspace.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there. The workspace's `.tmp/` must be ignored by repository setup; do not modify review input to add an ignore rule. Preserve the captured IDs and use `--ignore-working-copy` for later inspection:

```bash
SCRATCH_ROOT="$workspace_root/.tmp"
umask 077
for part in "$SCRATCH_ROOT" "$SCRATCH_ROOT/rocketclaw" "$SCRATCH_ROOT/rocketclaw/ce-code-review"; do
  [ ! -L "$part" ] && mkdir -p "$part" && [ ! -L "$part" ] && [ -O "$part" ] || exit 1
done
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/rocketclaw/ce-code-review/run-XXXXXXXX") || exit 1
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
- **Which copy.** Read each file from the Stage 1 base (`BASE:`, or `PR_BASE_REF` in `pr-remote`) with `jj --ignore-working-copy file show -r "$base" -- "$path"` from `workspace_root`, never from the reviewed tree. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
