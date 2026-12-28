# Determining the reviewed diff and scope

### Stage 1: Capture scope

Resolve `workspace_root` using `jj workspace root`; run JJ from that absolute root. Scope every repository `gh` call as `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`. Never switch revisions, move bookmarks, or change the workspace to inspect a review target. If any scope step needs a saved patch or error capture, allocate and log the private run directory using Stage 1c's recipe first, then reuse it.

Capture concrete full commit IDs with `jj --no-pager log --no-graph -r '<revision>' -T 'commit_id ++ "\n"'`. Require exactly one ID. Capture local `@` once with a normal JJ command so that the snapshot includes current changes; use `--ignore-working-copy` and captured IDs for subsequent inspection. JJ includes automatically tracked paths; ignored and non-auto-tracked paths are outside the captured tree. Report known excluded non-ignored paths in `UNTRACKED:` and Coverage; do not infer a file is included from its presence on disk. Use the configured snapshot rules unchanged.

**`base:<revision>`:** Reject a combined PR or branch argument. Resolve the caller's revision directly (remote bookmark syntax is `main@origin`, for example). Use the unique `heads(ancestors(<base-id>) & ancestors(<head-id>))` as the diff base, falling back to the caller's resolved base if no unique common ancestor can be computed. The head is the captured `@`.

**PR number or GitHub URL:** First use `gh pr view <target> --json state,title,body,files`. Closed or merged PRs return skipped. Otherwise independently triage manifest/lockfile-only or automated release PRs with one authorized cheap native subagent (read `subagent-model.md`); when uncertain or unavailable continue to review. A confirmed trivial PR returns skipped and recommends `base:<revision>` for an intentional review. In `mode:agent` return `{"status":"skipped","reason":"<reason>"}` only. Drafts are reviewed normally.

Read `title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments` with `gh pr view --json`; retain whether prior comments or reviews exist. A PR is `local-aligned` only when a local bookmark with its head name points into the local ancestry carrying the exact PR head, the PR is not cross-repository, and `headRefOid` is an ancestor of captured `@`. Verify the bookmark identifies this checkout's line of work (e.g. at its current committed parent); a same-named bookmark elsewhere is insufficient. Otherwise the PR is `pr-remote`. The display `BASE:` for remote PRs is `pr:<number-or-url>`, not a revision.

Best-effort obtain missing objects without checkout using `jj --ignore-working-copy git fetch --remote origin -b 'exact:<bookmark>'`. Use the exact PR OIDs from metadata; reject a same-name remote bookmark with the wrong OID. Use the unique common ancestor of the captured PR base/head (or PR base and captured `@` when local-aligned). Local-aligned uses only that local range, never remote hunks. For `pr-remote`, when both exact endpoints resolve, use that captured range for the file list and diff. Otherwise obtain the patch with `gh pr diff <target> --color=never`; verify PR head and base OIDs still match the metadata after capturing it, stopping on error or a moved PR. Use the PR files array and the patch from that verified request, and report any unavailable revision or merge base. Do not substitute the current workspace or a branch tip. An available exact head can still be used for source reads; only a verified diff base can be used to read deleted bodies or base policy. Record unavailable scope facts as unknown rather than estimating from the patch.

**Branch target:** If it names the current checkout's bookmark, use standalone. Otherwise first query for an open PR for that branch and follow the PR path if found. Then resolve the branch as `branch@origin` (fetch if necessary) or an exact local bookmark, capture its ID, and find its unique common ancestor with the resolved default base. Mark this `branch-remote`, even for a local bookmark on another line of work. Stop if the target cannot be resolved without checkout.

**Standalone:** Capture `@` as head. Prefer the current bookmark's PR base if identifiable, then the default branch from repository metadata (or resolvable `main@origin`, `master@origin`, `main`, `master`). Resolve its exact ID and unique common ancestor with head. If the base or merge base cannot be determined, stop instead of silently reviewing only the working-copy change.

**Output:** Set `DIFF_A` to the verified diff base and `DIFF_B` to the captured head. On a concrete range, use `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --name-only` for file names and `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10` for the exact patch. Check success before processing either output. Keep only the header and path of whole-file deletions in the reviewer patch, for both JJ and PR patches. For example, after saving the successful raw diff, strip bodies with `awk '/^diff --git /{del=0} /^deleted file mode /{del=1; print; next} !del || /^index /{print}'`. The scope helper independently counts the unstripped range. Keep the raw patch private.

Include scope mode and captured endpoints in the reviewer context, including `<pr-head-ref>` or `<branch-head-ref>` for remote scope, and `<pr-base-ref>` for a verified PR diff base. For source reads use `jj --ignore-working-copy file show -r <captured-head> -- 'root-file:<path>'` or the supplied hunks. Read workspace files only when they correspond to the captured local tree; never use workspace paths for changed remote files.

### Stage 1b: Compute scope signals

From the absolute workspace root, set `SKILL_DIR` to the directory of this skill and run:

```bash
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)";
[ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
remote=();
if [ "$SCOPE_MODE" = pr-remote ] || [ "$SCOPE_MODE" = branch-remote ]; then remote=(--remote); fi;
"$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>" "${remote[@]}";
```

Always pass both endpoints; the helper never recomputes the merge base or snapshots `@`. A missing or invalid endpoint fails closed.

The helper counts additions and removals, classifying each side by path and executable mode. Production executable lines at or above 200, known hard-block classes and uncounted binaries/conflicts force full. Whole-file deletions contribute to `changed_lines`, but their executable production lines are reported in `deleted_exec_nontest_lines` and do not count toward the 200-line floor. `silent_pass_classes`, `signals`, `unclassified_lines`, `test_files_changed`, and `agent_surface` inform consequence and reviewer selection. Local `declared_packs` describes the root `compound.yaml` without resolution (`pack_roots` is 0); if unknown, inspect that file's `uses:` declaration. Remote `declared_packs` is null.

Generated paths are identified by the **base** tree’s applicable `.gitattributes` files (root and nested, with nearer files overriding ancestors), read using `jj file show` at `DIFF_A`. Last matching `linguist-generated` rule wins; `-linguist-generated`, `!linguist-generated`, and `linguist-generated=false` clear it. Head-only changes cannot exempt files. Report `generated_files` by path in Coverage. These paths are excluded from size and uncounted-file tallies but still contribute to changed-path policy signals. A marked binary does not force full review by being binary; a separate reason, such as a migration path, still can.

Apply the review depth gate in `modes-and-output.md` before any later reference. The helper provides facts, never awards lite.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the captured `DIFF_B`, using `jj --ignore-working-copy file list -r "$DIFF_B"` in every scope. A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

If not already allocated, create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw";
for p in "$workspace_root/.tmp" "$SCRATCH_ROOT" "$SCRATCH_ROOT/ce-code-review"; do
  if [ -L "$p" ]; then echo "unsafe scratch directory: $p" >&2; exit 1; fi;
  (umask 077; mkdir -p "$p") || exit 1;
  if [ ! -O "$p" ]; then echo "scratch directory not owned by caller: $p" >&2; exit 1; fi;
done;
RUN_ID=$(date +%Y%m%d-%H%M%S)-$(head -c4 /dev/urandom | od -An -tx1 | tr -d ' ');
RUN_DIR="$SCRATCH_ROOT/ce-code-review/$RUN_ID";
(umask 077; mkdir "$RUN_DIR") || exit 1; chmod 700 "$RUN_DIR" || exit 1;
echo "$RUN_DIR";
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
- **Which copy.** Read each file with `jj --ignore-working-copy file show -r "$DIFF_A" -- "root-file:<path>"` from the Stage 1 base (the captured `DIFF_A`), never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
