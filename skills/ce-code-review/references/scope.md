# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Run from the absolute `jj --ignore-working-copy workspace root`. Capture the local reviewed head once with `jj log -r @ --no-graph -T 'commit_id ++ "\n"'`. This initial command snapshots the working copy; subsequent endpoint reads use `--ignore-working-copy`. If `.tmp` is not already ignored, use a command-local `snapshot.auto-track` override intersecting the existing auto-track fileset with `~.tmp` so new scratch files do not enter the snapshot. Capture revisions as full commit IDs, requiring exactly one result for each ref. When a merge base is called for, resolve `heads(::<base-id> & ::<head-id>)` with the same `jj log` template and require one result. Never merge-base the captured pair again.

**If `base:` is provided:** Resolve the supplied revision and use its unique merge base with the captured local head. When the endpoints have no common ancestor other than JJ's synthetic root, use the supplied endpoint; an explicit `root()` remains valid. Reject ambiguity. Skip branch detection and fetch. Accept JJ revisions (use `main@origin` for the familiar `origin/main` spelling). Reject `base:` combined with a PR or branch target.

**If a PR number or GitHub URL is provided as an argument:**

Do **not** check out the PR branch. Scope comes from GitHub read APIs plus optional local alignment when HEAD already matches the PR head branch.

**Skip-condition pre-check.** Before scope detection, run a PR-state probe:

```
GIT_DIR=$(jj git root) gh pr view <number-or-url> --json state,title,body,files
```

Apply skip rules in order:

- `state` is `CLOSED` or `MERGED` -> stop with reason `PR is closed/merged; not reviewing.`
- **Trivial-PR judgment**: ask a native subagent for a conservative judgment from the title, body, and changed paths; follow `references/subagent-model.md` for the cheapest capable authorized model. If delegation is unavailable, continue the review. Only skip for a clear automated or trivial change (e.g. manifest-only dependency bumps or release bookkeeping). If the judgment returns yes: stop with reason `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.`

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

When any skip rule applies, stop without dispatching reviewers. **Default mode:** emit the reason as plain text. **`mode:agent`:** emit JSON only — `{"status":"skipped","reason":"<same message>"}` — so programmatic callers can parse the outcome. **Standalone**, **`base:`**, and **branch-remote** paths are unaffected. **Draft PRs are reviewed normally.**

If no skip rule applies, fetch PR metadata **without checkout**:

```
GIT_DIR=$(jj git root) gh pr view <number-or-url> --json number,title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments --jq '{number, title, body, baseRefName, baseRefOid, headRefName, headRefOid, isCrossRepository, url, files: [.files[].path], hasPriorComments: ((.reviews | map(select(.state != "APPROVED" or .body != "")) | length) > 0 or (.comments | length) > 0)}'
```

Require `jj git root` to succeed before any `gh` command; an empty `GIT_DIR` is a scope error. Keep `pr:<number-or-url>` as the logical scope marker when the PR is remote.

**PR scope mode.** Classify as **`local-aligned`** only when **all** of these hold; otherwise use **`pr-remote`**. A matching branch name alone is not enough — a fork PR or a stale local branch can share a name with the PR head while pointing at unrelated code, and trusting the name would diff and inspect the wrong tree.

1. An actual local bookmark named `headRefName` points at the captured local head or one of its ancestors. Where several plausible bookmarks exist and the intended one cannot be established, use remote scope.
2. The PR is **not** cross-repository (`isCrossRepository` is false).
3. `jj log -r '<headRefOid> & ::<local-head-id>' --no-graph -T commit_id` returns the PR head itself (allowing unpushed local fixes layered on top).

- **`local-aligned`** — all three checks pass. Resolve the PR base tip, verify it matches `baseRefOid`, and capture its unique merge base with the local head. Review the captured range. Record `scope: local-aligned (PR; local tree diff)` in Coverage.
- **`pr-remote`** — any check fails. The working tree is **not** the PR head; workspace file contents for changed paths may be stale or unrelated.

- **`pr-remote`** — Prefer exact local objects for the metadata OIDs. Where needed, use `jj git fetch --remote <verified-remote> --branch 'exact:<bookmark>'` without checkout. Fetch the base from the PR's base repo, and the head only from the actual head repo (for a fork, use its verified existing remote or rely on the GitHub diff). Verify the resulting objects against both metadata OIDs. Use the unique merge base as `PR_BASE_REF` and the verified head ID as `PR_HEAD_REF`. Pass these and `<pr-scope-mode>pr-remote</pr-scope-mode>` to reviewers and validators. If the exact range is unavailable (including an ambiguous merge base), stage the PR file list and `GIT_DIR=$(jj git root) gh pr diff <number-or-url> --color=never` as the fallback and verify the PR metadata OIDs have not moved since the initial read. Report which endpoints are missing or ambiguous and treat the mechanical scope as unknown/full; never substitute a similarly named branch or the local tree. If the GitHub diff fails or the PR moved, stop or recapture the entire scope.

**If a branch name is provided:** Use local scope only if it is the established current bookmark. Otherwise first try `GIT_DIR=$(jj git root) gh pr view <branch> --json baseRefName,url,headRefName` when the GitHub repository is available and follow the PR path if found. Else resolve the branch read-only using `jj log` (fetch the exact bookmark on the verified remote if necessary). Capture its unique merge base with the default-base tip and set `branch-remote`, passing `<branch-head-ref>` with the captured head ID. Stop with an actionable error if either endpoint cannot be resolved.

**Standalone:** Prefer the base of an open PR for the established current bookmark; otherwise use the verified default bookmark (an explicitly configured JJ `trunk()` or `GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef`). Resolve local or remote bookmark equivalents explicitly; do not guess when the default cannot be established. Capture the unique merge base against the local head or stop if unavailable.

**Stage the selected pair.** Set `DIFF_A`/`DIFF_B` to the captured base and head IDs; `BASE:` is `DIFF_A` in local and branch-remote modes. Generate `FILES:` with `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --name-only`. Save the successful result of `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10` before filtering it (likewise for a GitHub fallback). Preserve whole-file deletion headers but strip their bodies with:

```bash
awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}' "$RAW_DIFF"
```

Reviewers may retrieve a needed deleted body with `jj --ignore-working-copy file show -r "$DIFF_A" -- <path>`. Remote scopes never inspect workspace paths; use the captured head with `jj file show` or use the supplied diff hunks if the head is unavailable. For local scope the JJ snapshot includes automatically tracked new files. List any known files excluded from the snapshot in Coverage (e.g. via `jj status` snapshot warnings); ignored files remain outside the captured range. Keep the `UNTRACKED:` slot for these scope notes.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Use the exact Stage 1 `DIFF_A`/`DIFF_B` pair on every path, including local scope. Use an empty endpoint when a remote fallback did not establish that endpoint.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ]; then
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --remote --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>";
else
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --docs-root "<root>";
fi
```

Remote scope always passes both endpoint flags, even when a best-effort fetch left one value empty; the helper then refuses to compute rather than comparing the fetched base to the unrelated local worktree. Load the JSON result. `hard_block_full` is a floor for the Review depth gate in `references/modes-and-output.md`; it covers the named hard-block classes, uncounted files, and a `size_band` of `large` (executable non-test changed lines at the full floor). `silent_pass_classes` names guards for consequence assessment under that gate, not a depth floor. Neither awards lite, and a count below the floor decides nothing on its own. Whole-file deletions are not in any of the line counts above: the helper lists them in `deleted_files`, counts their executable non-test lines in `deleted_exec_nontest_lines`, and bands that count in `deleted_band` (`none`, `small`, or `large`), which the gate reads. `signals` are path heuristics, not selection decisions and not a lite block. After this stage, apply that gate before reading any later reference. On the full spine, Stage 3 still judges content-based risk such as auth, payments, mutation, external I/O, concurrency, and process execution. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as inputs to the conditions that select generic reviewers, not as automatic spawn decisions. `declared_packs` reports whether the local checkout's `compound.yaml` names any Compound Pack, read from that file alone (nothing is resolved, so `pack_roots` is always 0); the learnings selection rule in `references/persona-catalog.md` decides what that fact selects on the full spine, and `references/depth-paths.md` decides how the lite and focused paths use it. It describes the local checkout, so the helper evaluates it only in local scope: in remote scope it is `null` and no resolver runs. In local scope, `null` means the helper could not tell; read the `uses:` key of the checkout's root `compound.yaml` yourself.

Generated files are identified only by versioned `.gitattributes` at `DIFF_A`, read with `jj file show`. Resolve matching `linguist-generated` attributes in file order, then from root to nearest directory; the last matching assignment wins. Bare and `=true` set it; `-linguist-generated`, `!linguist-generated`, and `=false` clear it. These files stay in the changed-file inventory and are omitted from line counts and uncounted totals. List `generated_files` in Coverage; source inputs and representative outputs still warrant review when relevant. Conflicts at either captured endpoint force full even on a generated path.

`exec_nontest_lines` and `exec_test_lines` report added plus deleted lines within surviving files. `changed_lines` also includes counted whole-file deletions, while `deleted_exec_nontest_lines` reports their production executable portion separately. A mode-only text change or pure text rename can have zero changed lines and still appear in `changed_files`.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the workspace only in `local-aligned` scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
WORKSPACE_ROOT=$(jj --ignore-working-copy workspace root) || exit 1;
[ ! -L "$WORKSPACE_ROOT/.tmp" ] || exit 1;
SCRATCH_ROOT="$WORKSPACE_ROOT/.tmp/rocketclaw";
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
