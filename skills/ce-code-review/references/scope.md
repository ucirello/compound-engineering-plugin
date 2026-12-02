# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Compute the diff endpoints, file list, and diff. Run JJ in the absolute target workspace root (`workspace_root=$(jj workspace root)`; check success). See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/). Resolve a single revision with `jj log --no-graph -r '<revset>' -T 'commit_id ++ "\n"'`; reject an empty, ambiguous, or failed result. For a merge base, require one result from `fork_point(<base-id> | <head-id>)`. Capture immutable endpoint IDs once and reuse them in the manifest, patch, scope helper, peer, and review history.

Run repository-scoped GitHub commands from that same absolute root with `GIT_DIR` set from a successful `jj git root` lookup, e.g. `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view <target> --json state,title,body,files)`. Repeat the preamble in each separate shell invocation. Use a verified repository remote; never infer the PR repository from a same-named bookmark.

**`base:<revision>`:** Do not combine with a PR or branch argument. Resolve this exact base, without a fork-point rewrite. Snapshot the reviewable local tree with `jj log --no-graph -r @ -T 'commit_id ++ "\n"'`, and use that ID as the right endpoint. This includes committed and working-copy changes JJ tracks. Use JJ revision syntax such as `main@origin`, a bookmark, or a commit ID.

**PR number or URL:** Do not switch the workspace. First probe `gh pr view <target> --json state,title,body,files`. A closed or merged PR is skipped (`PR is closed/merged; not reviewing.`). For open PRs, dispatch a lightweight native reviewer to judge whether it is an automated or trivial PR (dependency-only bumps, automated releases, version increments without substantive code). Follow `references/subagent-model.md`; when dispatch is unavailable, do not skip on an unverified judgment. In doubt, the reviewer answers no. A yes skips with `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<revision> if review is intended.` Draft PRs otherwise follow normal review. A skip is plain text by default and `{"status":"skipped","reason":"<same reason>"}` in `mode:agent`.

Get the PR title, body, base and head refs/OIDs, fork status, URL, file list, and whether there are substantive prior comments or reviews. Use `gh pr view <target> --json title,body,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,url,files,reviews,comments`. Verify the base remote against the PR repository; validate the head repository and bookmark before fetching. If the fork remote is not available under current authority, rely on the supplied patch and report the unavailable ref. The scope is **`local-aligned`** only if the current line of work is provably associated with `headRefName` (the matching bookmark is at `@`, its parent when `@` is empty, or unambiguously on the current line of work), the PR is not cross-repository, and `jj log -r '<headRefOid> & ::<captured-local-head>'` proves the advertised PR head is an ancestor. Otherwise use **`pr-remote`**.

- **`local-aligned`:** Resolve the verified base bookmark `<baseRefName>@<remote>`, fetching that exact bookmark when needed with `jj git fetch --remote <remote> --branch 'exact:"<baseRefName>"'`. Capture the fork point with the local head as `BASE`. Use only the local patch; pending fixes are canonical. Note `scope: local-aligned (PR; local tree diff)` in Coverage.
- **`pr-remote`:** The logical `BASE:` marker is `pr:<target>`. Use the metadata file list and save `gh pr diff <target> --color=never` to a private local run file, checking its exit status before filtering. Recheck the PR head and base OIDs; if they moved, recapture the scope rather than combining versions. If the diff call fails, stop with the observed error; do not switch workspace. Best-effort fetch the exact base branch and PR head ref without checkout via JJ from verified remotes. Use an ordinary exact head branch fetch only from the verified head repository; a similarly named origin bookmark is not evidence. Use a locally resolvable commit only when its ID matches the metadata. The GitHub PR patch compares the common ancestor against the head: when both advertised endpoints are available and the fork point is unique and verified, set `PR_BASE_REF` to that fork point ID and `PR_HEAD_REF` to `headRefOid`. Keep a verified head alone for source inspection if the base is unavailable. Record any missing endpoint in Coverage; reviewers must use the supplied diff for unavailable refs and never guess `main`. Pass `<pr-scope-mode>pr-remote</pr-scope-mode>` and the verified `<pr-head-ref>` / `<pr-base-ref>` values when present.

**Branch argument:** If it is the verified current bookmark, use standalone below. Otherwise look up its associated PR by explicit bookmark name (`gh pr view <branch> --json baseRefName,url,headRefName`) and use the PR path if found. Without a PR, resolve the exact remote bookmark (fetch it from the verified remote when needed), or the exact local bookmark when that is the requested scope. Resolve the repository's verified default base (`trunk()` if it is configured correctly), capture its fork point with the branch head, and set **`branch-remote`**. Do not switch workspace. If the head or base cannot be verified, stop and name which endpoint is missing. Pass `<pr-scope-mode>branch-remote</pr-scope-mode>` and `<branch-head-ref>` with the captured branch head ID.

**Standalone:** Resolve the associated PR base using the current bookmark as an explicit `gh pr view` argument when one is known; otherwise use the verified default base. If no base can be verified, stop. Capture the local tree once as above and resolve the fork point; a working-copy-only diff would miss committed changes. This and `base:` use the `standalone` scope mode.

**Build local and branch-remote output:** From the workspace root, get `FILES:` with `jj --ignore-working-copy diff --from "$BASE" --to "$HEAD" --name-only` and save `DIFF:` with `jj --ignore-working-copy diff --from "$BASE" --to "$HEAD" --git --context 10`, checking each exit status. In all modes keep deletion paths and headers but drop deleted bodies from the saved patch, e.g. `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. Keep the original endpoints, not the stripped patch, for mechanical counts. Store staging files under private workspace-local `.tmp/`; the run-directory creation below may be done before capturing the patch.

Reviewers and validators in remote scopes never Read/Grep workspace paths for changed files. Use `jj file show -r '<reviewed-head-id>' -- '<path>'` when that endpoint is verified, otherwise use the supplied patch. Local scopes can inspect the workspace only while it still matches the captured review tree.

**Untracked files:** Check `jj status` for files JJ refused to track and any paths deliberately left untracked; inspect any reported exclusions and list them in Coverage. JJ normally snapshots new non-ignored files into `@`; files actually in the captured tree are in review scope, and anything outside it is excluded. Do not stage or force-track excluded files to obtain coverage.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Pass exactly the captured endpoints, from the absolute target workspace root. For local scope use `--base "$BASE" --local-head "$HEAD"`; for remote scope use `--base "${DIFF_A:-}" --head "${DIFF_B:-}"`. `DIFF_A` / `DIFF_B` are the captured range (PR merge base / PR head, or branch fork point / branch head). In both cases pass `--docs-root "<root>"`. For example:

```bash
(cd "$workspace_root" && python3 "$SKILL_DIR/scripts/review-scope.py" --base "$BASE" --local-head "$HEAD" --docs-root "<root>")
```

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions are not in the executable depth-floor count: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local RocketClaw config names any Compound Pack, read from the config alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the config's `packs:` key yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the workspace only in `local-aligned` scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. For a captured tree, enumerate with `jj file list -r '<captured-head-id>'` from the workspace root, then keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
workspace_root=$(jj workspace root) || exit 1
local_tmp="$workspace_root/.tmp"
SCRATCH_ROOT="$local_tmp/rocketclaw"
for dir in "$local_tmp" "$SCRATCH_ROOT" "$SCRATCH_ROOT/ce-code-review"; do
  [ ! -L "$dir" ] && (umask 077; mkdir -p "$dir") && [ ! -L "$dir" ] && [ -O "$dir" ] || exit 1
done
chmod 700 "$SCRATCH_ROOT/ce-code-review" || exit 1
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
- **Which copy.** Read each file from the Stage 1 base (`BASE:`, or `PR_BASE_REF` in `pr-remote`), never from the reviewed tree, because a change must not be reviewed under policy it wrote itself. When the diff adds, edits, or deletes a policy file, the base copy (read with `jj file show -r '<base-id>' -- '<path>'`) applies (none for a new file), and Coverage says the change's version was not applied.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
