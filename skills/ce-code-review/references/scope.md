# Determining the reviewed diff and scope

## Stage 1: Resolve a single exact range

Discover the target with `jj root` and set `WORKSPACE_ROOT` to its absolute path. Run every subsequent JJ and repository GitHub command from that path. The GitHub form is `(cd "$WORKSPACE_ROOT" && GIT_DIR=$(jj git root) gh …)`. Honor the workspace already adopted by the harness. Scope selection never switches or edits the working copy; explicitly authorized remote fetches do not change the reviewed endpoints once pinned. For read-only inspection of pinned commits use `--ignore-working-copy`.

Resolve each revision to exactly one full commit ID with `jj log --no-graph -r '<revision>' -T 'commit_id ++ "\n"'`; a successful empty or multiple result is unresolved. For the local head, snapshot `@` once with normal JJ behavior and pin its commit ID. That snapshot includes existing changes and newly auto-tracked files under JJ configuration. Check `jj status` and snapshot warnings for excluded untracked paths, report those in Coverage, and continue on tracked changes. A path JJ has already tracked belongs to the snapshot even if it is new. In remote scopes local untracked paths are informational only.

**Explicit `base:`.** Validate the supplied revision and use it directly as `DIFF_A`; use the pinned local snapshot as `DIFF_B`. Do not replace the supplied base with a fork point. Do not combine `base:` with a PR or branch target: stop with “Cannot use `base:` with a PR number or branch target — pass `base:` alone, or pass the target alone and let scope detection resolve the base.”

**PR number or URL.** First run the repository-scoped equivalent of `gh pr view <number-or-url> --json state,title,body,files`. A closed/merged PR returns `PR is closed/merged; not reviewing.` A lightweight native subagent judges whether the title, body and file list indicate a trivial automated PR (lockfile/manifest-only bump, release or version increment with no substantive changes; when uncertain answer no). Use `references/subagent-model.md`; if native delegation is unavailable, judge in context and record the limit. An affirmative result returns `PR appears to be a trivial automated PR; not reviewing. Run without a PR argument to review the current branch, or pass base:<ref> if review is intended.` Emit only `{"status":"skipped","reason":"<same message>"}` in `mode:agent`, otherwise plain text. Draft PRs follow the normal path.

Fetch metadata via `gh pr view <number-or-url> --json title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments` in the repository-scoped form above. Preserve title, body, URL, file paths and whether comments or non-empty/non-approval reviews exist. A PR is **local-aligned** only when its local head bookmark unambiguously identifies the current line of work, the PR is not cross-repository and `<headRefOid>` is an ancestor of the pinned local snapshot (verify non-empty `<headRefOid> & ::<DIFF_B>`). A same-named unrelated bookmark is insufficient. Resolve the verified PR base and compute the single `fork_point(<verified-base> | <DIFF_B>)` as `DIFF_A`. Use the local range only; never append PR hunks. Report `scope: local-aligned (PR; local tree diff)`.

Otherwise use **pr-remote**. Save `gh pr diff <number-or-url> --color=never` with checked exit status and use its file manifest/hunks; failure stops with an actionable error. Keep `BASE: pr:<number-or-url>` as the logical label. Resolve metadata OIDs locally or best-effort fetch exact bookmarks with `jj git fetch --remote <verified-remote> --branch 'exact:<bookmark>'`; a same-named branch in another repository is not proof of identity. Verify the resulting head against `headRefOid` and the target tip against `baseRefOid`; compute the unique fork point for `PR_BASE_REF`, and use it with `PR_HEAD_REF` for scope counts if they match the reviewed patch's range. Recheck PR metadata after obtaining the patch; if endpoints moved, retry the metadata/patch pair or stop. If the reviewed endpoints cannot be verified or the local manifest/hunks disagree, report the missing/mismatched endpoint in Coverage and force full; reviewers fall back to supplied PR hunks, without guessing a base or using mismatched local files. Pass `<pr-scope-mode>pr-remote</pr-scope-mode>` and the verified `<pr-head-ref>` / `<pr-base-ref>` when available.

**Branch target.** If the bookmark unambiguously identifies the local line of work, use standalone scope. Otherwise try repository-scoped `gh pr view <branch> --json baseRefName,url,headRefName`; use the PR path when found. Else resolve the specific local or remote bookmark (prefer the verified `"<branch>"@origin` for a remote target); if needed fetch exactly that name with JJ. Use that verified commit as `DIFF_B`, and a single `fork_point(<default-base> | <DIFF_B>)` as `DIFF_A`. If the bookmark/base cannot be resolved without switching workspaces, stop with an actionable error. Pass `<pr-scope-mode>branch-remote</pr-scope-mode>` and `<branch-head-ref>` with the pinned head.

**Standalone.** Identify a current-line bookmark from JJ ancestry without assuming one must exist. Use the open PR's base when known; otherwise verify the repository default bookmark from repository metadata or an unambiguous local `main`/`master` bookmark. Compute the unique fork point with the pinned local head. No base or ambiguous fork point is a blocker; reviewing only working-copy changes could miss committed changes.

For local and branch scope use `jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --name-only` for the file list and the same explicit endpoints with `--git --context 10` for the patch (Git-format data). Check each exit before transforming output. Preserve the deletion header and path but omit the old body for each whole-file deletion from the displayed patch, including PR patches: `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. The unfiltered range is used for counting. Preserve the `BASE:`, `FILES:`, `DIFF:` and `UNTRACKED:` markers for downstream reviewers; carry the pinned head separately. In remote scopes reviewers and validators may inspect reviewed source with `jj --ignore-working-copy file show -r <reviewed-head> -- <path>` or supplied hunks only; never Read/Grep local copies of reviewed paths.

### Stage 1b: Compute scope signals (cheap, deterministic)

From the absolute workspace root run `python3 "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --docs-root "<root>"`, adding `--local` only for local scope. `SKILL_DIR` is the absolute directory of the skill. Pass both flags even if a PR endpoint could not be verified (empty placeholder) so unverified scope fails closed. The helper compares exactly these endpoints; it never computes another fork point. Load its JSON once. `hard_block_full` forces the full spine for unknown scope, uncounted binary/conflicted files, named hard-block classes, or at least 200 added plus deleted executable non-test lines. Whole-file deletions have a separate `deleted_files`, `deleted_exec_nontest_lines` and `deleted_band` inspection cue. `changed_lines` can include such deletions; the production floor cannot. `silent_pass_classes` and `signals` inform consequence and selection without awarding lite. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` to inform reviewer selection. `declared_packs` is local parse-only `compound.yaml` data; in remote scope it is null, and in local scope null means read the `uses:` block yourself. No pack roots resolve here.

`generated_files` lists changed paths marked `linguist-generated` by the base revision's `.gitattributes`, read with `jj file show` (later matching rules override earlier ones, nested files override parents, unset/false clears). Exclude them from deterministic line counts and the uncounted-file floor only. They still contribute to the manifest and independent path signals, including hard migration classes, test and agent surfaces, and silent-pass guards. Mention the exclusion in Coverage on every review path. A marker added only at the reviewed head does not exclude anything in that review. An unreadable base attributes file makes scope unknown.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate the candidates from **the tree under review**, never from whichever tree happens to be checked out: the workspace only in `local-aligned` scope, and the reviewed head ref in `pr-remote` and `branch-remote` (Stage 1 resolved which). A criteria file that exists only in the reviewed tree must appear, and one deleted there must not, or the review enforces criteria the change never had.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now. Every path, lite or full, writes its artifacts there:

```bash
SCRATCH_ROOT="$WORKSPACE_ROOT/.tmp/rocketclaw/code-review"
for dir in "$WORKSPACE_ROOT/.tmp" "$WORKSPACE_ROOT/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  [ ! -L "$dir" ] && (umask 077; mkdir -p "$dir") && [ -O "$dir" ] || exit 1
done
RUN_DIR=$(umask 077; mktemp -d "$SCRATCH_ROOT/run.XXXXXXXX") || exit 1
RUN_ID=${RUN_DIR##*/}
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
