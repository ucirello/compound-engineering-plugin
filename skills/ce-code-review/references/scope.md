# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve `workspace_root` to the target's absolute JJ workspace root (`jj workspace root`). Run every JJ and repository-scoped GitHub command there, e.g. `(cd "$workspace_root" && jj …)` and `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh …)`. Apply the same rule in reviewer and finish contexts. See [JJ revsets](https://docs.jj-vcs.dev/latest/revsets/) and the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/).

**Capture endpoints.** Resolve each selected revision to one full commit ID using `jj log --no-graph -r '<revision>' -T 'commit_id ++ "\n"'`; reject missing or ambiguous revisions. Locally, capture `@` as the reviewed head (including the snapshotted working copy). When computing a merge base, use `heads(::(<head>) & ::(<target-base>))` and require one result. Scope, inventory, diff, signals, deleted-body reads, and history must use the captured endpoints; the helper must not recalculate a merge base or compare against a moving `@`. Describe what was reviewed if `@` changes afterward; do not apply fixes against a changed snapshot.

**Explicit `base:<rev>` (fast path).** Verify this comparison base and use it exactly against the captured `@`, with no branch detection, remote resolution, or merge-base substitution. Do not combine `base:` with a PR or branch target: report the argument conflict and stop.

**PR number or URL.** Never change the working copy to inspect a PR. Initial probe: `GIT_DIR=$(jj git root) gh pr view <number-or-url> --json state,title,body,files`. Skip closed/merged PRs. For open PRs, request a lightweight native subagent (model selection and launch under `references/subagent-model.md`) to judge whether it is an automated or trivial PR: dependency-lock or manifest-only bumps, release automation, or version increments without substantive changes. If the optional triage cannot run, continue reviewing. When in doubt, continue reviewing; only a positive trivial judgment skips. Drafts are otherwise reviewed normally. Emit skips as a plain reason, or `{"status":"skipped","reason":"<reason>"}` in `mode:agent`.

Get metadata with `GIT_DIR=$(jj git root) gh pr view <number-or-url> --json title,body,baseRefName,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments`. Record title, body, URL and prior feedback (a non-approval review, nonempty review body, or comment). Get the exact base/head identities, repositories, and branch names from `GIT_DIR=$(jj git root) gh api repos/<base-owner>/<base-repo>/pulls/<number>`; verify the evidence is consistent with the PR metadata. The PR head, local bookmark, and workspace alignment are separate facts. Use `local-aligned` only for a same-repository PR when the local bookmark of that name is in `::@`, resolves unambiguously, and `jj log -r '<verified-head-oid> & ::@'` confirms the head is included. Check `@-` when `@` is empty. This admits local fixes above the PR head. Verify that the bookmark represents this PR, including its repository/remote association; a name match alone is insufficient.

- **Local-aligned:** Resolve the PR base bookmark against the verified remote for the PR base repository. When needed, refresh the exact branch with `jj --config git.abandon-unreachable-commits=false git fetch --remote <verified-remote> --branch exact:<base-branch>`. Compute the unique merge base of the local captured head and the verified target base. Use the local exact range below; never append remote hunks. Record `scope: local-aligned (PR; local tree diff)` in Coverage.
- **PR-remote:** Keep `BASE:` as the logical marker `pr:<number-or-url>`. Use the PR file inventory and `GIT_DIR=$(jj git root) gh pr diff <number-or-url> --color=never`. Capture that command successfully before filtering it; on failure stop with an actionable error, never review the checkout instead. Recheck the PR endpoints after capturing the inventory and patch; if they moved, recapture coherently or stop without claiming coverage. Best-effort fetch exact head/base branches with `jj --config git.abandon-unreachable-commits=false git fetch --remote <verified-remote> --branch exact:<branch>` using the respective verified repositories. Never assume `origin` carries a fork head. Set `PR_HEAD_REF` only to the exact observed PR head commit ID after verifying it exists locally; if fetching a branch, a successful fetch alone proves nothing. Resolve the PR comparison's exact merge base using the captured base/head commits, corroborating against GitHub's comparison metadata if needed; set `PR_BASE_REF` only when verified for the patch. Do not substitute a moving remote bookmark or use the base branch tip in place of the PR comparison base. Omit each unavailable endpoint and name why in Coverage; reviewers then use the supplied hunks for affected reads. Pass `<pr-scope-mode>pr-remote</pr-scope-mode>` and the verified `<pr-head-ref>` / `<pr-base-ref>` values when available.

**Branch target.** Do not change the workspace. If the verified bookmark identifies the current work (including an empty `@` above it), follow standalone scope. Otherwise check `GIT_DIR=$(jj git root) gh pr view <branch> --json baseRefName,url,headRefName` and prefer the PR path if it resolves an open PR for that branch. Otherwise resolve the target's verified remote bookmark (fetch exact branch if needed) or an unambiguous local bookmark. Resolve the default base below, capture one merge base and the target commit as head, and use the exact range below. If the branch or base cannot be verified, stop with an actionable scope error. Pass `<pr-scope-mode>branch-remote</pr-scope-mode>` and `<branch-head-ref>` with the captured target.

**Standalone (no target).** Identify the current work's bookmark from `@` and its ancestry (including `@-` for an empty working-copy change); never infer a branch from the workspace name. If there is a verified associated PR, use its base branch. Otherwise use the repository's verified default branch and remote from active repository instructions or repository metadata (e.g. `GIT_DIR=$(jj git root) gh repo view --json nameWithOwner,defaultBranchRef`, corroborated with `jj git remote list` and `jj bookmark list --all-remotes`); fetch the exact bookmark when needed. Compute the unique merge base against captured `@`. If the base cannot be verified, stop; a parent-only comparison silently loses committed work.

**Exact-range outputs.** For JJ-backed ranges, capture `FILES:` with `jj diff --name-only --from "$DIFF_A" --to "$DIFF_B"` and `DIFF:` with `jj diff --git --context 10 --from "$DIFF_A" --to "$DIFF_B"`. After successful capture, filter whole-file deletion bodies from both local and PR patches, preserving the path and deletion header: `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. Read a deleted body only when needed with `jj file show -r "$DIFF_A" -- <path>`. For remote scope do not read/search local workspace paths as reviewed code; read `jj file show -r <captured-head> -- <path>` or use the supplied hunks. Report `UNTRACKED:` from the current JJ workspace's untracked status (when auto-tracking is restricted or a file exceeds snapshot limits); exclude unsnapshotted paths, list them in Coverage, and continue. JJ auto-tracks eligible new paths by default; once snapshotted, they are in the exact range.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Use `DIFF_A` and `DIFF_B` from Stage 1, including the captured local `@` commit ID. Pass `--local` only for standalone, `base:` and local-aligned reviews so repository pack declarations are read for a locally reviewed tree.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>"
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"
[ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; }
case "$SCOPE_MODE" in
  pr-remote|branch-remote) set -- ;;
  *) set -- --local ;;
esac
(cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>" "$@")
```

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions are included in `changed_lines` but not in the executable size floor: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. `generated_files` names paths marked `linguist-generated` by `.gitattributes` in the comparison base, with deeper directories and later matching rules taking precedence; `-linguist-generated` or `=false` clears the mark. Marks added only in the reviewed head do not apply. These paths remain in the inventory but contribute no lines or uncounted files, even if binary. Every unmarked binary or conflicted path remains uncounted and forces full. Name all generated paths in Coverage. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local checkout's `compound.yaml` names any Compound Pack, read from that file alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the `uses:` key of the checkout's root `compound.yaml` yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the captured reviewed head via `jj file list -r "$DIFF_B"` in every scope for which that endpoint is known; an unavailable captured head is a coverage gap. A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw";
if [ -L "$workspace_root/.tmp" ]; then echo "unsafe workspace scratch parent" >&2; exit 1; fi;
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
- **Which copy.** Read each file with `jj file show -r "$DIFF_A" -- <path>` from the captured Stage 1 comparison base, never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
