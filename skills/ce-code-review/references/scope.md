# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve the absolute workspace root with `jj workspace root`. Run every subsequent JJ command from that root, e.g. `(cd "$workspace_root" && jj log ...)`; for every repository-scoped GitHub CLI call use `(cd "$workspace_root" && export GIT_DIR="$(jj git root)" && gh ...)`. See [JJ commands](https://docs.jj-vcs.dev/latest/cli-reference/) and [revsets](https://docs.jj-vcs.dev/latest/revsets/). Never switch the working tree merely to review.

**Local working tree.** Snapshot once with `jj status` from the workspace root; record any files left unsnapshotted (such as oversized files) as excluded in Coverage. Ignored files remain outside scope. Resolve `@` to a full commit ID with `jj log --no-graph -r @ -T commit_id`; this captures JJ's working-copy change, including snapshotted edits. Set `LOCAL_SCOPE=1` and keep this exact ID throughout the run. Choose the base below. For an inferred branch base, use `heads((::<verified-base-bookmark>) & (::<captured-head>))` and require a unique merge base; do not fall back to an arbitrary endpoint.

- **Explicit `base:<rev>`:** resolve exactly that supplied JJ revision, with no branch lookup or merge-base recomputation. Reject an ambiguous revision or a simultaneous PR/branch target.
- **Standalone:** identify the current line from verified bookmarks on the working-copy history (an empty `@` can sit above the bookmarked `@-`). Ask `gh pr view <verified-bookmark> --json baseRefName,url` when that bookmark is verified; otherwise determine the verified remote default (e.g. `gh repo view --json defaultBranchRef`). Resolve its remote bookmark; fetch that exact branch with `jj git fetch --remote <verified-remote> --branch 'exact:<name>'` if needed. Stop if there is no verified base; comparing only `@-` to `@` can miss committed work.

**PR number or URL.** Probe `gh pr view <number-or-url> --json state,title,body,files` with the repository preamble above. Closed/merged returns `PR is closed/merged; not reviewing.` For trivial automation, explicitly dispatch one cheap capable native reviewer using `references/subagent-model.md`, with the PR title, body, and paths. Skip only if it confidently identifies an automated release/version or dependency-only bump with no substantive change; if unavailable or uncertain, continue. Skip returns plain reason or `{"status":"skipped","reason":"<reason>"}` in `mode:agent`. Drafts are reviewed normally. The trivial filter applies only on the PR path.

Read PR metadata with `gh pr view <number-or-url> --json title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments`. Record whether comments exist or any review contains more than an empty approval. Use `local-aligned` only if the verified local bookmark corresponds to `headRefName`, the PR is not cross-repository, and the PR `headRefOid` is in `::<captured-head>`; otherwise use `pr-remote`. Local alignment includes unpushed changes, and its diff comes exclusively from JJ, against the unique merge base with the verified PR base bookmark. Use `BASE=pr:<number-or-url>` as a logical marker only in `pr-remote`.

**Remote PR.** Use metadata paths and `gh pr diff <number-or-url> --color=never`; save successful output before filtering. If the command fails, stop without switching workspaces. Best-effort fetch exact head and base bookmarks with `jj git fetch` from verified source and base repositories respectively, without switching workspaces. Use a full revision for `PR_HEAD_REF` only when it equals `headRefOid`; a same-named branch is not proof. Set `PR_BASE_REF` to the verified unique comparison merge base of the fetched `baseRefOid` and `PR_HEAD_REF`; do not substitute the base branch's current tip. If an endpoint cannot be verified, record why in Coverage and use the API hunks only. Include `<pr-scope-mode>pr-remote</pr-scope-mode>` and available `<pr-head-ref>` and `<pr-base-ref>` in the review context. Reviewers and validators must not Read/Grep changed paths in the working tree: use `jj file show -r <PR_HEAD_REF> -- <path>` or diff hunks only. Check PR metadata again if the PR moved during retrieval; resolve the exact range again or report scope incomplete.

**Branch argument.** If it names the verified current bookmark, use standalone. Otherwise look up `gh pr view <branch> --json baseRefName,url,headRefName`; if a PR exists, use the PR path. Otherwise resolve the verified remote bookmark (`<branch>@<remote>`; fetch exactly if necessary) or the exact local bookmark, then find its unique merge base with the verified default base. If unresolved, stop and request a verified PR/revision or `base:` from the appropriate workspace. Set `branch-remote` and `<branch-head-ref>` to the captured ID. Use `jj file show -r <branch-head-ref> -- <path>` or diff hunks, never local files for changed paths.

**Exact JJ diff.** For all JJ-scoped paths use captured IDs: `jj --ignore-working-copy diff --name-only --from "$DIFF_A" --to "$DIFF_B"` for the file list and `jj --ignore-working-copy diff --git --context 10 --from "$DIFF_A" --to "$DIFF_B"` for the raw patch. After a successful command, drop deleted-file bodies (including in successful API diffs) using `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'` on the saved patch. Keep the deletion header; reviewers may inspect the base body on demand. Keep artifacts under the workspace-local run directory described below.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `DIFF_A` and `DIFF_B` to the exact captured comparison base and head from Stage 1, including the saved working-copy commit ID for local scope. Set `LOCAL_SCOPE=1` only for local scope (never for remote). Pass empty endpoint strings when a remote endpoint is unavailable; this forces the full floor rather than using the local tree.

```bash
SKILL_DIR="<absolute directory of the loaded SKILL.md>"
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"
[ -n "$PY" ] || exit 1
scope_flags=()
[ "${LOCAL_SCOPE:-0}" != 1 ] || scope_flags+=(--local-scope)
(cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" "${scope_flags[@]}" --docs-root "<root>")
```

The helper uses only comparison-base `.gitattributes` for `linguist-generated` (nearest applicable file and last matching assignment win; unset or `=false` clears it). Name the `generated_files` in Coverage. They remain reviewed paths and are excluded from changed-line floors and uncounted files. An unmarked binary or conflict forces full review.

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions are excluded from executable size floors: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local checkout's `compound.yaml` names any Compound Pack, read from that file alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the `uses:` key of the checkout's root `compound.yaml` yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the workspace only in `local-aligned` scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory before fetching or staging any patch that needs a file. Every path, lite or full, writes its artifacts there:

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
- **Which copy.** Read each file with `jj --ignore-working-copy file show -r "$DIFF_A" -- <path>` from the absolute workspace root, never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says the change's version was not applied. If `DIFF_A` cannot be verified, report the policy scope unavailable rather than falling back.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
