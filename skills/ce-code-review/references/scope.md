# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve `workspace_root` with `jj workspace root` and run every repository command from that absolute directory. For repository-scoped GitHub calls use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

**Capture the endpoints.** Use `jj log --no-graph -r '<revision>' -T 'commit_id ++ "\n"'`; require exactly one complete commit ID. Capture local `@` once (this snapshots the working copy); use `--ignore-working-copy` when reading the pinned IDs afterward. Identify the local bookmark from `@` or its ancestry, checking `@-` when `@` is empty. Require evidence before assigning the workspace to a named branch. Resolve a unique comparison base with `fork_point(<base-id> | <head-id>) ~ root()` when the base names the upstream line rather than the exact review boundary.

- **`base:<revision>`:** Review the captured local `@` against the explicitly supplied comparison base. Resolve the revision directly; do not guess a base or combine `base:` with a PR or branch target.
- **PR target:** Query state, title, body, files, base/head names and OIDs, cross-repository status, reviews, and comments via `gh pr view <number-or-url> --json ...`. Never check it out. Closed or merged PRs stop with `PR is closed/merged; not reviewing.` Drafts are reviewed normally. Before further scope work, request a lightweight native subagent (permission/model rules in `subagent-model.md`) to judge whether the title, body, and paths establish a trivial automated dependency/release/version change; on uncertainty or unavailable delegation, continue. A clear yes stops with `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.` In `mode:agent`, emit only `{"status":"skipped","reason":"<same message>"}` for these skips.
  - **`local-aligned`:** Require all of: same-repository PR, the workspace's associated bookmark matches `headRefName`, and `<headRefOid> & ::<local-head-id>` resolves to that PR head. Resolve/fetch the PR base bookmark with `jj git fetch --remote <verified-remote> --bookmark <base-name>` as needed, then take its unique fork point with the captured local head. The local diff is authoritative and includes local fixes. Record `scope: local-aligned (PR; local tree diff)`.
  - **`pr-remote`:** Use the PR files and a verified PR base/head pair. Fetch the base or the actual head repository's bookmark without changing the workspace, only as necessary, via `jj git fetch`. Verify the fetched OIDs against the PR metadata (for forks, never trust a same-named bookmark from the base repository). Use the unique fork point as `PR_BASE_REF` and the verified PR head as `PR_HEAD_REF`. Preserve `BASE:pr:<number-or-url>` as a logical label. If exact endpoints are unavailable, use a saved `gh pr diff <number-or-url> --color=never` after checking success and rechecking that PR metadata did not move; name unavailable endpoints in Coverage. Do not use local files for reviewed paths or claim mechanical scope in that fallback. If the PR diff is unavailable or moved, stop with an actionable reason.
- **Branch target:** Use local scope if the verified workspace bookmark matches. Otherwise check for a PR for that bookmark with `gh pr view <branch>` and follow the PR path if found. Without a PR, resolve the named bookmark from the intended remote (`<branch>@<remote>`, fetch it with `jj git fetch --remote ... --bookmark ...` if needed) or verified local bookmark. Use `branch-remote` and the fork point with the upstream base. If the requested bookmark cannot be resolved, stop; never substitute the local tree.
- **Standalone:** Use the local tree and the current bookmark's PR base when known, otherwise the verified default upstream bookmark (`trunk()` if it identifies that bookmark). Take the unique fork point. Stop when no base is verified, even if a parent-only diff is available.

Produce `FILES:` from `jj diff --from "$DIFF_A" --to "$DIFF_B" --name-only` and `DIFF:` from `jj diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10` on that same pinned pair. Save the successful raw result before filtering whole-file deletions: keep each `diff --git`, `deleted file mode`, and `index` header and drop the deleted-file body. Reviewers read a needed deleted body with `jj file show -r "$DIFF_A" 'file:<path>'`. Supply scope mode and captured endpoints in the review bundle, including `<pr-head-ref>`/`<pr-base-ref>` or `<branch-head-ref>` when applicable. Remote reviewers inspect pinned files with `jj file show` or supplied hunks only.

**Working-copy paths:** JJ snapshots eligible new files into `@`; additions in the captured tree are in scope. Never add ignored or still-untracked files to the reviewed tree. Record known exclusions under `UNTRACKED:` and in Coverage. Remote scope never includes local working-copy paths.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Use `DIFF_A` and `DIFF_B` from Stage 1: the exact comparison base and captured head used for the reviewed diff. Set `--local` only when the pinned head came from the workspace.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
local_scope_args=()
if [ "$SCOPE_MODE" != "pr-remote" ] && [ "$SCOPE_MODE" != "branch-remote" ]; then
  local_scope_args+=(--local)
fi
(cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --exact-range \
    --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>" "${local_scope_args[@]}")
```

`generated_files` lists changed paths marked `linguist-generated` by root or nested `.gitattributes` at `DIFF_A`, read using `jj file show`. The nearer file overrides its parent, the last matching rule wins, and an unset or `=false` clears the mark. Head-only rules do not apply. Name these paths in Coverage; they remain in the review diff and path classes but are excluded from all line counts and `uncounted_files`, including generated binaries. An unmarked binary or conflicted file forces full.

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions are not in any of the line counts above: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local checkout's `compound.yaml` names any Compound Pack, read from that file alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the `uses:` key of the checkout's root `compound.yaml` yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the workspace only in `local-aligned` scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw";
if [ -L "$workspace_root/.tmp" ]; then echo "unsafe workspace .tmp symlink" >&2; exit 1; fi;
if [ -L "$SCRATCH_ROOT" ]; then echo "unsafe scratch root symlink: $SCRATCH_ROOT" >&2; exit 1; fi;
(umask 077; mkdir -p "$SCRATCH_ROOT") || exit 1;
if [ -L "$SCRATCH_ROOT" ] || [ ! -O "$SCRATCH_ROOT" ]; then echo "scratch root is not owned by the current user: $SCRATCH_ROOT" >&2; exit 1; fi;
chmod 700 "$SCRATCH_ROOT" || exit 1;
RUN_ID=$(date +%Y%m%d-%H%M%S)-$(head -c4 /dev/urandom | od -An -tx1 | tr -d ' ');
RUN_DIR="$SCRATCH_ROOT/ce-code-review/$RUN_ID";
(umask 077; mkdir -p "$RUN_DIR") || exit 1; chmod 700 "$RUN_DIR" || exit 1;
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
- **Which copy.** Read each file from the Stage 1 base (`BASE:`, or `PR_BASE_REF` in `pr-remote`), never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
