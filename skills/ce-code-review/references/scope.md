# Determining the reviewed diff and scope

Read at Stage 1. Use the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) and [revsets](https://docs.jj-vcs.dev/latest/revsets/). Run from the absolute workspace root (`jj --ignore-working-copy workspace root`). For repository-scoped GitHub queries there, first resolve `GIT_DIR=$(jj git root)` and stop those queries if that fails; then export `GIT_DIR` in the same shell or prefix each `gh` invocation with it. A PR or bookmark selects scope, not permission to switch revisions.

### Stage 1: Determine scope

**Capture immutable endpoints once.** Resolve each revision with `jj --ignore-working-copy log --no-graph -r "$REV" -T 'commit_id ++ "\n"'`. Require one full commit ID. Where a merge base is called for, resolve `heads(::<base-id> & ::<head-id>)` the same way and require exactly one result. Never silently choose among multiple candidates, or use a parent-relative commit diff as a substitute.

**Local review.** As the first working-copy inspection, run `jj --color never --config 'snapshot.auto-track="none()"' status` to snapshot edits to known files without starting to track unknown paths. Capture the paths under `Untracked paths:`, if present; exclude those from scope and list them in Coverage. Files already tracked by JJ (including files previously auto-tracked or explicitly added) are part of the JJ tree; there is no separate staging area. Resolve `@` to its captured ID, `DIFF_B`. Resolve the local base as follows:

- **Explicit `base:`**: resolve the supplied single JJ revision as `DIFF_A` directly. Do not recompute a merge base. Reject combination with a PR or bookmark target.
- **Standalone/current bookmark:** prefer a verified associated PR's base bookmark; otherwise determine the remote's default bookmark (`gh repo view --json defaultBranchRef` when applicable) or the repository's established base. Resolve/fetch that verified bookmark, then compute the unique merge base with `DIFF_B`. If the base cannot be established, stop instead of reviewing only uncommitted work. Record `scope: local-aligned` and whether a PR supplied the base.

**PR target.** From the absolute workspace root, use:

```bash
GIT_DIR=$(jj git root) && export GIT_DIR || exit 1
gh pr view <number-or-url> --json state,title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments
```

- If closed or merged, stop with `PR is closed/merged; not reviewing.` Drafts are reviewed normally.
- Dispatch a lightweight native subagent for the trivial-PR check under `references/subagent-model.md`: ask it about the title, body, and changed paths only, looking for automated releases, dependency-only or version bumps without substantive code. When in doubt or when dispatch cannot start, continue to review, recording unavailable triage as needed. If affirmative, stop with `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.` Any skip is plain text in default mode and JSON only (`{"status":"skipped","reason":"<same message>"}`) in `mode:agent`.
- Use `local-aligned` only if the PR is not cross-repository, a matching local bookmark is verified on this workspace's `::DIFF_B` lineage (and workspace intent agrees; JJ has no checked-out branch name), and `headRefOid` is an ancestor of `DIFF_B` (resolve `<headRefOid> & ::<DIFF_B>`). If ambiguous, use `pr-remote`. For local alignment, fetch the verified PR base bookmark if needed, compute its unique merge base with `DIFF_B`, and use the local tree including local fixes. Never append remote hunks.
- For `pr-remote`, `BASE` remains the logical marker `pr:<number-or-url>`. Best-effort obtain both metadata OIDs without switching: resolve locally or `jj git fetch --remote <verified-remote> --branch 'exact:<bookmark>'` for the appropriate base/head repository (do not assume origin carries a fork's branch). Verify the metadata OIDs themselves resolve, not just a same-named bookmark. Compute the unique PR merge base of the captured metadata base and head OIDs; this actual diff base is `PR_BASE_REF`, and the captured head OID is `PR_HEAD_REF`. Use that exact pair as `DIFF_A`/`DIFF_B`. Record mismatches or unavailable endpoints; never substitute a moving ref or `main`.
- If the exact pair cannot be obtained, stage `gh pr diff <number-or-url> --color=never` first to a private workspace `.tmp` file, checking its exit status, and take `FILES` from the PR `files` array. Preserve whole-file deletion paths from the staged patch headers before stripping their bodies. Recheck PR head/base OIDs against metadata; if they changed, discard and restart scope capture. On diff failure, stop rather than checking out the PR. Pass empty endpoint flags as needed: do not invent mechanical counts. With only a verified head, use it for read-only source inspection; otherwise use the supplied hunks only. Omit a diff base that was not verified.
- Include `<pr-scope-mode>pr-remote</pr-scope-mode>` and each verified `<pr-head-ref>`/`<pr-base-ref>` in the review context. `hasPriorComments` means a nonempty comment or a review other than an empty approval.

**Explicit bookmark target.** If workspace intent and a unique local bookmark on the current lineage verify this is the active work, use standalone scope. Otherwise first try `gh pr view <bookmark> --json baseRefName,url,headRefName` with the scoped `GIT_DIR`; prefer the PR path if one exists. Else resolve the exact remote bookmark (`<bookmark>@origin`, or the verified remote) or the exact local bookmark; fetch the matching remote bookmark if necessary. Stop if unresolved. Use the unique merge base with the standalone base bookmark and the captured target ID, not `@`. Mark `branch-remote` and pass `<branch-head-ref>` containing that captured ID.

**Produce `BASE`, `FILES`, and `DIFF`.** Set `BASE=DIFF_A` (the captured ID) except for the logical `pr-remote` marker. For verified endpoints use `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" -T 'json(path) ++ "\n"'` for the destination-path inventory and `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10` for the patch. Decode the JSON path lines, and check both exit statuses. Preserve an unfiltered patch only in private local `.tmp` when needed. For the reviewer patch (including the `gh` fallback), strip the body of every whole-file deletion, retaining the `diff --git`, `deleted file mode`, and `index` headers. E.g., on an already captured successful patch:

```sh
awk '/^diff --git /{del=0} /^deleted file mode /{del=1; print; next} !del || /^index /' "$RAW_PATCH" > "$REVIEW_PATCH"
```

Remote scope never reads changed paths from the workspace. Use `jj --ignore-working-copy file show -r <verified-head> -- <path>` or supplied hunks; local readers use the captured head and verify workspace contents still match it before relying on live reads. Never inspect another tree's contents as if it were the review head.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `SCOPE_MODE` to the Stage 1 scope mode and set `DIFF_A`/`DIFF_B` to its two endpoints:
- **`local-aligned` / standalone / `base:`** — both captured commit IDs from Stage 1; pass `--local` to read workspace pack configuration.
- **`pr-remote` / `branch-remote`** — `DIFF_A=<PR_BASE_REF>`, `DIFF_B=<PR_HEAD_REF>` (or `<branch-head-ref>`) — the exact endpoints from Stage 1 (never a moving ref).

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ]; then
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>";
else
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --local --docs-root "<root>";
fi
```

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Countable whole-file deletions contribute to `changed_lines` but not the executable review floor: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local RocketClaw config names any Compound Pack, read from the config alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the config's `packs:` key yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, using `jj --ignore-working-copy file list -r "$DIFF_B"` at the captured head. Live workspace enumeration is allowed only for verified `local-aligned` scope. If the head is unavailable, mark criteria enumeration uncertain, not empty. A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now, or run this block earlier when the PR fallback needs private staging; reuse the same run directory. Every path, lite or full, writes its artifacts there:

```bash
WORKSPACE_ROOT=$(jj --ignore-working-copy workspace root) || exit 1
SCRATCH_ROOT="$WORKSPACE_ROOT/.tmp"
if [ -L "$SCRATCH_ROOT" ]; then echo "unsafe scratch root: $SCRATCH_ROOT" >&2; exit 1; fi
(umask 077; mkdir -p "$SCRATCH_ROOT") || exit 1
[ -O "$SCRATCH_ROOT" ] && [ -w "$SCRATCH_ROOT" ] || exit 1
RUN_ID=$(date +%Y%m%d-%H%M%S)-$(head -c4 /dev/urandom | od -An -tx1 | tr -d ' ');
RUN_PARENT="$SCRATCH_ROOT/ce-code-review";
(umask 077; mkdir -p "$RUN_PARENT") || exit 1
[ ! -L "$RUN_PARENT" ] && [ -O "$RUN_PARENT" ] || exit 1
RUN_DIR="$RUN_PARENT/$RUN_ID";
(umask 077; mkdir "$RUN_DIR") || exit 1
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
