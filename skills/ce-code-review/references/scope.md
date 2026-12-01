# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve `workspace_root` to the absolute `jj workspace root` before inspecting scope. Run every subsequent JJ command and repository-scoped `gh` command from that root. See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) and [CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

```bash
review_gh() {
  (cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh "$@")
}
```

At the root, run `jj --config 'snapshot.auto-track="none()"' status` once. This snapshots edits to already tracked files without auto-tracking fresh files. Capture its `Untracked paths` section as `UNTRACKED:` for Coverage; paths already tracked by JJ (including deliberate `jj file track`) are in scope, and ignored and untracked paths remain out of scope. Save the resulting local `@` commit ID with `jj --ignore-working-copy log --no-graph -r @ -T 'commit_id ++ "\n"'`. Record `pre_review_clean` for the eventual finish handoff: the working-copy change was empty, and there were no conflicts or untracked paths. Use `--ignore-working-copy` for subsequent review reads, including JJ commands in the references, to keep later tool calls from auto-tracking excluded files.

For the receipt's local `head_sha`, use the captured local ID, except when it is an empty change directly above one verified parent. In that case use the parent's full commit ID for compatibility with callers matching a pushed head. Keep the actual review comparison endpoints separately in `DIFF_A` and `DIFF_B`.

Resolve candidate revisions to single verified full commit IDs using `jj --ignore-working-copy log --no-graph -r '<candidate>' -T 'commit_id ++ "\n"'` and check for a successful command and exactly one ID. Where the scope requires a common ancestor, resolve `fork_point(<verified-base-id> | <verified-head-id>)` the same way; stop or degrade as the scope path specifies if it is unavailable, ambiguous, or only the synthetic `root()` of unrelated histories. Never use an ambiguous candidate, inferred ref, or alternate range in place of a failed resolution.

There is no checked-out branch in JJ. For current-branch discovery, inspect local bookmarks on the captured `@` and its ancestors (`jj --ignore-working-copy log --no-graph -r '::<captured-local-id>' -T 'commit_id ++ " " ++ local_bookmarks ++ "\n"'`). Prefer an explicit intended bookmark verified against that ancestry, otherwise a unique nearest applicable feature bookmark, including a bookmark on `@-` beneath an empty `@`. If the identity is ambiguous, leave it unset. Use verified tracking and remote repository identity when matching a PR; a same-named bookmark alone proves nothing.

**If `base:` argument is provided (fast path):**

The caller already knows the diff base. Skip base-branch detection and remote resolution. Resolve the supplied base (a commit ID, bookmark, `main@origin`, or other single JJ revision) and use its unique common ancestor with the captured local `@` as `BASE`, matching the three-dot review scope. If a caller explicitly supplied the already captured comparison endpoint, use that exact endpoint and do not recalculate it. Use the captured local `@` as reviewed head. **Do not combine `base:` with a PR number or branch target.** If both are present, stop with an error: "Cannot use `base:` with a PR number or branch target — `base:` implies the current workspace is already correct. Pass `base:` alone, or pass the target alone and let scope detection resolve the base."

**If a PR number or GitHub URL is provided as an argument:**

Do **not** switch or edit the workspace to the PR head. Scope comes from GitHub read APIs plus optional local alignment when the verified local bookmark carries the PR head.

**Skip-condition pre-check.** Before scope detection, run a PR-state probe:

```
review_gh pr view <number-or-url> --json state,title,body,files
```

Apply skip rules in order:

- `state` is `CLOSED` or `MERGED` -> stop with reason `PR is closed/merged; not reviewing.`
- **Trivial-PR judgment**: dispatch a native lightweight subagent (default cheapest capable model) under `references/subagent-model.md`, with the PR title, body, and changed file paths. Ask: "Is this an automated or trivial PR that does not warrant a code review? Consider: dependency lock-file or manifest-only bumps, automated release commits, chore version increments with no substantive code changes. When in doubt, answer no — skipped reviews that should have run are more costly than unnecessary reviews." If the check cannot dispatch or return a judgment, continue the review; never infer that the PR is trivial. If the judgment returns yes: stop with reason `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.`

When any skip rule applies, stop without dispatching reviewers. **Default mode:** emit the reason as plain text. **`mode:agent`:** emit JSON only — `{"status":"skipped","reason":"<same message>"}` — so programmatic callers can parse the outcome. **Standalone**, **`base:`**, and **branch-remote** paths are unaffected. **Draft PRs are reviewed normally.**

If no skip rule applies, fetch PR metadata **without checkout**:

```
review_gh pr view <number-or-url> --json number,title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments --jq '{number, title, body, baseRefName, baseRefOid, headRefName, headRefOid, isCrossRepository, url, files: [.files[].path], hasPriorComments: ((.reviews | map(select(.state != "APPROVED" or .body != "")) | length) > 0 or (.comments | length) > 0)}'
```

Use `pr:<number-or-url>` as the logical `BASE:` marker for remote PR scope; it is not a revision. `UNTRACKED:` describes the current workspace only.

**PR scope mode.** Classify as **`local-aligned`** only when **all** of these hold; otherwise use **`pr-remote`**. A matching branch name alone is not enough — a fork PR or a stale local branch can share a name with the PR head while pointing at unrelated code, and trusting the name would diff and inspect the wrong tree.

1. The verified local feature bookmark equals `headRefName` and its tracking remote is the PR repository.
2. The PR is **not** cross-repository (`isCrossRepository` is false).
3. `jj --ignore-working-copy log --no-graph -r '<headRefOid> & ::<captured-local-id>' -T 'commit_id ++ "\n"'` returns that exact PR head ID. Local fixes layered on top may be part of the review.

- **`local-aligned`** — all three checks pass. Local Read/Grep against workspace files are valid for PR changed paths while they still match the captured tree. Use JJ annotation for history.
- **`pr-remote`** — any check fails. The working tree is **not** the PR head; workspace file contents for changed paths may be stale or unrelated.

**Diff by scope mode** (do not mix remote and local diffs — contradictory hunks cause false positives):

- **`local-aligned`:** Resolve the verified PR `baseRefOid` from the PR repository (fetch the exact base bookmark if needed) and find its unique common ancestor with the captured local ID. Capture that comparison base and the local head, and render the JJ range below. Do **not** call `gh pr diff` or append remote hunks. Note in Coverage: `scope: local-aligned (PR; local tree diff)`.
- **`pr-remote`:** Set `FILES:` from the PR `files` array. Save the successful output of `review_gh pr diff <number-or-url> --color=never` before filtering it. Recheck both metadata OIDs; if the PR moved during capture, capture metadata and diff together again or stop with an actionable error. A diff failure stops the path; do not switch the workspace. Filter the successfully saved patch as below.

When **`pr-remote`**, before Stage 4:

1. Use already-present verified OIDs where possible. Otherwise fetch only the applicable bookmark from a verified existing named remote: `jj --ignore-working-copy --config git.abandon-unreachable-commits=false git fetch --remote "<remote>" --branch "exact:<bookmark>"`. Verify remote URLs with `jj --ignore-working-copy git remote list`. The base comes from the PR's base repository; for a fork, a same-named `origin` head is never evidence. If no verified head remote exists, retain the diff-only fallback.
2. Set `PR_HEAD_REF` only to the exact metadata `headRefOid` if it resolves; if relying on a fetched head bookmark, verify its remote target equals that OID. When it cannot be verified, omit it, explain in Coverage, and use diff hunks only.
3. For `PR_BASE_REF`, resolve the exact metadata `baseRefOid`, then the unique common ancestor of it and `PR_HEAD_REF`. Record this actual comparison base, not the base branch tip, so policy, schema, deleted-file evidence, and scope counts all use the captured PR range. If the pair or ancestor cannot be verified, omit `PR_BASE_REF`, explain in Coverage, and fall back to diff hunks for range-dependent checks; never assume `main`.
4. Include `<pr-scope-mode>pr-remote</pr-scope-mode>` and, when set, `<pr-head-ref>...</pr-head-ref>` and `<pr-base-ref>...</pr-base-ref>` in the Stage 4 review context bundle.

Reviewers and Stage 5b validators in **`pr-remote`** mode must **not** Read/Grep local workspace files as reviewed source. Inspect via `jj --ignore-working-copy file show -r "<PR_HEAD_REF>" -- 'file:"<path>"'` when set, otherwise use only the provided hunks. Use a properly escaped JJ fileset string for unusual names.

**If a branch name is provided as an argument:**

Substitute the provided branch name as `<branch>`. Do **not** check out `<branch>`.

If the verified current local bookmark equals `<branch>`, use the **standalone** path — same tree, explicit bookmark name.

Otherwise diff the remote/local ref **without checkout**:

1. Try `review_gh pr view <branch> --json baseRefName,url,headRefName` — if a PR exists, prefer the **PR number/URL path** above.
2. Otherwise resolve the matching bookmark on the intended remote (for example `<branch>@origin`), or a verified matching local bookmark when there is no remote head to review. Fetch the exact branch as above when needed; if an intended remote fetch fails, never use a stale or unrelated substitute.
3. Resolve the default base bookmark as in standalone mode below. Capture the unique common ancestor and resolved branch head as the comparison pair.
4. If the branch cannot be resolved, stop: "Cannot diff branch `<branch>` from this workspace. Pass its open PR URL/number, or review the current workspace with `base:`."

On success, set **branch-remote** scope and include `<pr-scope-mode>branch-remote</pr-scope-mode>` and `<branch-head-ref><verified-branch-id></branch-head-ref>` in the Stage 4 context. Apply the same remote inspection rule as for `pr-remote`, using that captured head.

**If no argument (standalone on current branch):**

For a verified current bookmark, query it explicitly with `review_gh pr view "$bookmark" --json baseRefName,baseRefOid,url`; do not rely on `gh` inferring a branch from a JJ working copy. Otherwise use the verified repository default (`review_gh repo view --json defaultBranchRef`, the remote default bookmark, or project-configured `trunk()` after checking its identity). Resolve the selected base and its unique common ancestor with the captured local `@`. If no base can be resolved, **stop**. Reviewing only the working-copy change would silently miss committed work.

**Render the captured range.** In JJ-rendered scopes set `FILES:` via `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" -T 'json(self.path()) ++ "\n"'` and decode each JSON path. Save the successful `jj --ignore-working-copy diff --git --context 10 --from "$DIFF_A" --to "$DIFF_B"` patch under the run directory. For both JJ and remote PR patches, filter the saved patch to retain deletion headers while omitting their bodies:

```bash
awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}' "$raw_diff"
```

Use the filtered patch as `DIFF:`; a reviewer needing a deletion body reads it from the same comparison base. Never count the filtered patch for scope. List any excluded untracked files in Coverage and continue without prompting. Pass the captured reviewed head and workspace root to all reviewers and validators, including in local scope.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `SCOPE_MODE` to the Stage 1 scope mode and set `DIFF_A`/`DIFF_B` to its two endpoints:
- **`local-aligned` / standalone / `base:`** — `DIFF_A="$BASE"`, `DIFF_B` is the captured local `@` commit ID.
- **`pr-remote` / `branch-remote`** — `DIFF_A` is the captured comparison base, `DIFF_B` is the exact PR or branch head ID. For a PR these are `PR_BASE_REF` and `PR_HEAD_REF`.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ]; then
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>");
else
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --local-head "$DIFF_B" --docs-root "<root>");
fi
```

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then fails closed instead of comparing the base to the unrelated workspace. Load the JSON result. `hard_block_full` forces the full spine for named hard blocks, uncounted surviving changes, or at least 200 added-plus-deleted executable non-test lines. `silent_pass_classes` names guards for consequence assessment, and neither those classes nor a below-floor count awards lite. Whole-file deletion lines that can be counted contribute to `changed_lines`, but are excluded from the executable floor. `deleted_files`, `deleted_exec_nontest_lines`, and `deleted_band` separately report deletions; a binary whole-file deletion has no count but still appears in the deletion inventory. `signals` are path heuristics, not selection decisions. Apply the gate before later references. Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` are reviewer-selection inputs, not automatic spawns. `declared_packs` reads config only (`pack_roots` is always 0); `references/persona-catalog.md` and `references/depth-paths.md` govern its uses. In remote scope it is `null` and no resolver runs. In local scope a `null` result means the helper could not tell; read the config's `packs:` key yourself.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the captured tree under review** with `jj --ignore-working-copy file list -r "$DIFF_B"`, never from a different workspace tree. A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory before saving any patches or other temporary files. Every path, lite or full, writes its artifacts there:

```bash
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-code-review";
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  [ ! -e "$dir" ] && [ ! -L "$dir" ] && (umask 077; mkdir "$dir");
  [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] && [ -w "$dir" ] ||
    { echo "unsafe or unwritable scratch directory: $dir" >&2; exit 1; }
done
chmod 700 "$SCRATCH_ROOT" || exit 1;
RUN_ID=$(date +%Y%m%d-%H%M%S)-$(head -c4 /dev/urandom | od -An -tx1 | tr -d ' ');
RUN_DIR="$SCRATCH_ROOT/$RUN_ID";
(umask 077; mkdir "$RUN_DIR") || exit 1;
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
- **Which copy.** From the absolute workspace root, list and read policy files at the Stage 1 comparison base (`BASE:`, or `PR_BASE_REF` in `pr-remote`) with `jj --ignore-working-copy file list` and `file show -r "<base>"` using literal filesets. Never use policy from the reviewed head. When the diff adds, edits, or deletes a policy file, the base copy applies (none for a new file), and Coverage says that the change's version was not applied. If no verified base is available, record that the policy could not be checked.
- **Includes.** In the root file, a line holding only `@<path>` stands for that file, read from the same ref, one level deep. Skip an include of a file this review already reads as criteria, such as `@CODING_STANDARDS.md`.

Write what you read to `<run-dir>/review-policy.md`, each file under a heading that names its path and the paths it governs. No policy file at the base is a complete result: write nothing. A policy file you found but could not read is recorded for Coverage as unread, never treated as absent.

## Task Visibility

For the multi-agent path, once the review scope is resolved, use the platform's task-tracking capability when available to show a short user-facing view derived from the execution spine. Track review outcomes, not individual personas, setup mechanics, or tool calls; add conditional work only when its condition is met, and update the view at meaningful transitions. If no task-tracking capability is available, continue with the normal progress and final report without simulating a task list in chat.
