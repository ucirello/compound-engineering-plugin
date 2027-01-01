# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve the absolute target workspace with `jj root` before review. Run every JJ command from that workspace (`cd "$workspace_root" && jj ...`), and run repository-scoped GitHub commands there after setting `GIT_DIR` from `jj git root`. Check that each command succeeds before using its output:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view "$target" --json state,title,body,files)
```

**Pin both endpoints.** Resolve each revset to exactly one full commit ID with `jj log --no-graph -r "$revset" -T 'commit_id ++ "\n"'`. `fork_point(<base> | <head>)` computes a common base; require exactly one result. Resolve bookmarks and remote names as exact JJ symbols, for example `main@origin` after `jj git fetch --remote origin --branch 'exact:main'`. Use an immutable ID in every subsequent read. Record `REVIEW_HEAD` from `@` for local scope (allow one snapshot so nonignored edits and new files are included); use `--ignore-working-copy` for reads against pinned IDs afterwards. Record the active bookmark only when a bookmark on the working-copy change or its parent unambiguously identifies the current line of work; do not fabricate a branch name for bookmark-less work.

**Explicit `base:`.** Treat the argument as the exact left endpoint, resolve it directly, and compare with the pinned `@`. Do not rediscover a base or substitute a fork point. Do not combine `base:` with a PR number/URL or branch target.

**PR number or URL.** Never switch the workspace. First probe `state,title,body,files`; stop for closed or merged PRs. Dispatch the lightweight native subagent per `references/subagent-model.md` to judge an obviously automated/trivial PR using title, body and paths (dependency-only bumps, automated releases and version increments with no substantive change). When uncertain, proceed. If skipped, default mode reports the reason and `mode:agent` returns `{"status":"skipped","reason":"<same reason>"}`. Draft PRs are reviewed normally.

Fetch full metadata (`title,body,baseRefName,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments`) with `gh pr view`; get exact base and head OIDs and their repository identities from the PR REST metadata, using the same repo-scoped `gh` pattern. Set `hasPriorComments` for any issue comment or submitted review other than an empty approval. If metadata reads disagree about the head, retry metadata together or record the moving target and stop rather than mix versions.

- **`local-aligned`:** use only if the workspace bookmark matches `headRefName`, the PR is in the same repository, and the full PR head ID is an ancestor of pinned `@` (`jj log --no-graph -r '<head-oid> & ::<working-id>' -T 'commit_id'` returns that ID). Resolve the PR base OID and compute the unique fork point with pinned `@`. The local diff includes unpushed work; do not append `gh pr diff` hunks.
- **`pr-remote`:** retain the logical `BASE: pr:<number-or-url>` marker, plus the exact head and effective diff base (`PR_HEAD_REF`, `PR_BASE_REF`) when verified. Best-effort fetch exact named bookmarks using `jj git fetch --remote <named-remote> --branch 'exact:<bookmark>'`. Fetch from the verified owning repository for each endpoint; never accept a same-named branch from the wrong remote or replace an API OID with a different fetched tip. Check the requested full OIDs exist and compute their unique fork point for `PR_BASE_REF`. When both endpoints are verified, stage the exact JJ diff. Otherwise use the saved successful `gh pr diff <target> --color=never` and API file list only after rechecking the PR OIDs have not changed, omit unverified refs, and name the endpoint gap in Coverage. If the remote diff fails, stop with its diagnostic. Pass `<pr-scope-mode>pr-remote</pr-scope-mode>` and the verified `<pr-head-ref>`/`<pr-base-ref>` to reviewers and validators. Inspect changed content only with `jj file show -r "$PR_HEAD_REF" -- "$path"` or the staged hunks, never with local Read/Grep for those paths.

**Branch argument.** If an unambiguous local bookmark identifies the current workspace, use standalone scope. Otherwise prefer an associated PR returned by repo-scoped `gh pr view <branch> --json baseRefName,url,headRefName`. With no PR, resolve the exact branch as a remote or local bookmark; fetch the exact remote bookmark if needed. Compute its unique fork point with the resolved default base. This is `branch-remote`: pass `<pr-scope-mode>branch-remote</pr-scope-mode>` and the pinned `<branch-head-ref>`; use that ref or staged hunks for changed paths, never mismatched workspace content. Stop with the unresolved endpoint if the exact base or branch cannot be determined.

**Standalone.** Resolve the default base using the PR's base bookmark when an unambiguous current bookmark has a PR, otherwise the remote repository's default branch metadata, then the verified configured/local default branch. Stop if no base can be resolved; a working-copy-only diff would miss committed branch changes. Compare the unique fork point of the resolved base and pinned `@` against pinned `@` itself.

**Stage one comparison.** From the absolute workspace, collect full paths with `jj --ignore-working-copy diff --from "$diff_base" --to "$review_head" -T 'path ++ "\n"'` and the patch with `jj --ignore-working-copy diff --from "$diff_base" --to "$review_head" --git --context 10`. A checked remote API patch is the exception described above. Whole-file deletions are presented as path/mode headers only: strip their bodies from a successfully staged patch with `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. Use the unfiltered comparison for counts. Read a deleted body only when evidence needs it, via `jj file show -r "$diff_base" -- "$path"`. Enumerate applicable standards from `jj file list -r "$review_head"` in remote scope.

JJ snapshots new nonignored files without an index. A new file present in the pinned working-copy tree is in scope; ignored paths outside that tree are out of scope. Preserve `UNTRACKED:` as a coverage note for any relevant excluded path JJ did not snapshot; never add ignored files or treat them as part of the reviewed tree.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `SCOPE_MODE` to the Stage 1 scope mode and set `DIFF_A`/`DIFF_B` to its two endpoints:
- **`local-aligned` / standalone / `base:`** — `DIFF_A="$BASE"` (a real SHA/ref), `DIFF_B="$REVIEW_HEAD"` (the pinned working-copy snapshot).
- **`pr-remote` / `branch-remote`** — `DIFF_A=<PR_BASE_REF>`, `DIFF_B=<PR_HEAD_REF>` (or `<branch-head-ref>`) — the fetched refs from Stage 1.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
cd "$workspace_root" || exit 1;
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ]; then
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>";
else
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --local-head --docs-root "<root>";
fi
```

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions are excluded from the executable floor (their text deletions do contribute to `changed_lines`): the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local checkout's `compound.yaml` names any RocketClaw Pack, read from that file alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the `uses:` key of the checkout's root `compound.yaml` yourself.

**Generated paths.** The helper lists and reads the root and applicable ancestor directories’ `.gitattributes` files at the exact left endpoint with `jj file list` and `jj file show`. For each path, evaluate ancestors from the root inward. An anchored pattern or a pattern containing a slash is relative to its attribute file’s directory; a slashless pattern matches names at any level under that directory. The last matching `linguist-generated` assignment wins, so a child rule can override a parent rule. Unset (`!`), minus (`-`), and `=false` clear a prior mark. Changes made only in the head or working copy do not affect classification. Generated paths are excluded before line and uncounted-file computation, including marked binaries or conflicts, and listed separately as `generated_files`. Leave the comparison itself intact; report the generated exclusions in Coverage. Unmarked binaries and unresolved conflicts remain uncounted and force full review, including deletions.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the pinned workspace snapshot in local scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared RocketClaw Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
cd "$workspace_root" || exit 1;
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$workspace_root/.tmp/rocketclaw/ce-code-review"; do
  [ ! -L "$dir" ] && (umask 077; mkdir -p "$dir") && [ ! -L "$dir" ] && [ -O "$dir" ] || exit 1;
done;
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-code-review";
chmod 700 "$SCRATCH_ROOT" || exit 1;
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d-%H%M%S)-XXXXXXXX") || exit 1;
RUN_ID="${RUN_DIR##*/}";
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

A review policy is a `REVIEW.md` file: instructions for how review behaves in this repository, such as what each severity means here, paths or classes of finding to skip, a cap on minor findings, the evidence a class of finding needs, or checks to run on every change. It is not a criteria file: it neither supplies criteria nor displaces them, so Stage 1c's precedence ignores it.

- **Which files.** The root `REVIEW.md` governs the whole change. A `REVIEW.md` in a directory that is an ancestor of a changed file adds to the root file for the paths under it.
- **Which copy.** Read each file from the Stage 1 base (`BASE:`, or `PR_BASE_REF` in `pr-remote`), never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
