# Determining the reviewed diff and scope

Read this at Stage 1. It defines how to resolve scope on every invocation path and how to compute the deterministic scope signals that Stage 3 (Select reviewers) uses.

### Stage 1: Determine scope

Resolve `workspace_root` with `jj workspace root`. Run each JJ command from that absolute workspace root; use `--ignore-working-copy` after capturing the snapshot so the diff, helper, history, criteria, and reviewers all use the same endpoints. Consult the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) and [CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

1. Capture `UNTRACKED:` with `(cd "$workspace_root" && jj --color=never --config 'snapshot.auto-track="none()"' status)`, using its **Untracked paths** section. This snapshots tracked edits, leaving untracked paths out; previously tracked additions remain in scope. Name excluded paths in Coverage and continue. Capture the full local commit ID with `(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r @ -T 'commit_id ++ "\n"')`. Determine the current source bookmark from the actual lineage, including `@-` if `@` is empty. Require an unambiguous association when selecting by name; do not assume `@` itself has a bookmark.
2. Resolve each selected endpoint to one full commit ID with `jj --ignore-working-copy log --no-graph -r '<resolved-revset>' -T 'commit_id ++ "\n"'`. Where a merge base is called for, run the same command on `heads(::<base-tip-id> & ::<head-id>)`. Require exactly one result; do not pick one in ambiguous history or fall back to a parent-only diff.
3. For repository-scoped GitHub calls, resolve context in the target workspace: `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh …)`. Use an explicit PR number/URL or verified source bookmark in `gh pr view`; do not rely on implicit branch selection in a JJ workspace.

**`base:<ref>`:** Resolve the supplied JJ revision directly as the comparison base and use the captured local head. Do not detect or substitute another base. Pass `base:` alone, never with a PR or branch target.

**PR number or URL:** Do not switch workspaces or revisions. Probe `gh pr view <number-or-url> --json state,title,body,files` using the context above. Skip closed/merged PRs. For a trivial-PR judgment, request a lightweight native subagent per `references/subagent-model.md` (inline judgment is allowed when it cannot launch). Give it the title, body, and changed paths. Skip clear automated lock-file/manifest-only bumps, release commits or chore version increments without substantive code; when uncertain, review. For a skip return the reason in default mode or `{"status":"skipped","reason":"<same reason>"}` in `mode:agent`. Draft PRs are reviewed normally.

Gather `title,body,baseRefName,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments` from `gh pr view`; use the PR API `.base.sha`, `.head.sha`, and `.base.repo.full_name` / `.head.repo.full_name` to capture/verify exact endpoints and repository identities. Determine whether prior review comments exist (ignore empty approvals). Resolve those immutable IDs locally or best-effort fetch the named bookmarks from verified matching JJ remotes only, e.g. `(cd "$workspace_root" && jj --config 'snapshot.auto-track="none()"' --config git.abandon-unreachable-commits=false git fetch --remote "$remote" --branch "$exact_branch_pattern")`, where the pattern is `exact:"<branch-name>"`. Never trust a same-named bookmark in another repository or a moved ref to prove the captured ID. A later fetch or workspace snapshot does not change the captured endpoints.

- **`local-aligned`:** The local source bookmark matches `headRefName`, the PR is same-repository, and the verified PR head is an ancestor of the captured local head (`<pr-head-id> & ::<local-head-id>` returns that PR head). Use the unique merge base of the verified base tip and captured local head. Do not mix in remote hunks; report `scope: local-aligned (PR; local tree diff)`.
- **`pr-remote`:** Otherwise use the PR files list and `gh pr diff <number-or-url> --color=never`. Save the raw output only on success; recheck the PR endpoint IDs after fetching it and recapture on drift, or stop when no stable snapshot can be confirmed. On failure stop with an actionable error; do not switch the working copy. Set the logical `BASE:` marker to `pr:<number-or-url>`. Set `PR_HEAD_REF` to the exact verified head ID when available, and `PR_BASE_REF` to the unique merge base of the verified PR base tip and PR head when both are available. Never use the base-branch tip in place of this comparison base. Name missing endpoints and reasons in Coverage, and pass `<pr-scope-mode>pr-remote</pr-scope-mode>` with `<pr-head-ref>` / `<pr-base-ref>` when known. With no head ref, reviewers and validators use the supplied hunks only; they never read changed paths from the local workspace.

**Branch target:** If it matches the unambiguous local source bookmark, use the standalone path. Otherwise try `gh pr view <branch> --json baseRefName,url,headRefName` with the established context; prefer the PR path when one exists. Without a PR, resolve the verified remote bookmark `<branch>@<remote>` or the explicitly named local bookmark, fetching the exact named branch without checkout if needed. If no revision can be verified, stop and name the target. Resolve the default base as described below and use its unique merge base with the branch commit. Use `branch-remote` scope, passing `<branch-head-ref>` and `<pr-scope-mode>branch-remote</pr-scope-mode>`; never read workspace paths as branch evidence.

**Standalone:** Use PR metadata for the verified current source bookmark when available, otherwise resolve the repository's actual default base from its instructions and matching remote default/trunk identity. Compare its unique merge base with the captured local head. Stop if no base can be verified; a parent-only working-copy diff would miss committed branch work.

**Stage the selected diff.** For JJ ranges, set `BASE:` to the comparison commit and capture `FILES:` and `DIFF:` with these commands. Preserve filenames as structured JSON when needed (especially names with whitespace or escapes).

```bash
(cd "$workspace_root" && jj --ignore-working-copy --color=never diff --from "$DIFF_A" --to "$DIFF_B" -T 'json(path) ++ "\n"')
(cd "$workspace_root" && jj --ignore-working-copy --color=never diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10)
```

In all scopes, keep whole-file deletions as headers only in the reviewer diff. After successful capture, filter the saved patch with `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. The size helper uses the full exact range independently. Read a deleted body from the captured comparison base with `jj file show` only when the review needs it.

### Stage 1b: Compute scope signals (cheap, deterministic)

Derive deterministic facts once with `scripts/review-scope.py` from this skill's directory. The helper validates the endpoints, counts changed lines, derives path classes, and reports floors. It never awards lite. Do not reproduce those mechanics in prose or estimate them from diff hunks. The invocation below is the helper's contract: run it directly rather than inspecting the script or probing its `--help`, unless it actually fails with an incompatibility.

Set `SCOPE_MODE` to the Stage 1 scope mode and set `DIFF_A`/`DIFF_B` to its two endpoints:
- **`local-aligned` / standalone / `base:`** — `DIFF_A="$BASE"` and `DIFF_B` is the captured local commit ID.
- **`pr-remote`** — `DIFF_A="$PR_BASE_REF"` and `DIFF_B="$PR_HEAD_REF"`; **`branch-remote`** uses the resolved comparison base and branch commit ID.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
if [ "$SCOPE_MODE" = "pr-remote" ] || [ "$SCOPE_MODE" = "branch-remote" ]; then
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>");
else
  (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --local-head --docs-root "<root>");
fi
```

Remote scope always passes both endpoint flags, even if one is empty: missing endpoints force the full spine. The helper compares the captured trees directly, counts additions plus deletions, and forces full when executable non-test changed lines reach 200, a path hits a hard-block class, or a file is uncounted (including unmarked binaries or conflicts). Whole-file deletions stay out of the executable floor and appear in `deleted_files`, `deleted_exec_nontest_lines`, and `deleted_band`.

The helper reads `.gitattributes` at the exact comparison base using `jj file show`. The last matching declaration wins, with nearer ancestor files applied after outer ones; `-linguist-generated` and `linguist-generated=false` clear the mark. Head-only marks do not apply. Base-marked paths remain in the diff and path inventory but contribute no line counts and are never uncounted, even if binary or conflicted. Carry `generated_files` through to Coverage and name the paths whose size was excluded.

`silent_pass_classes`, `signals`, and sub-floor sizes inform judgment, not reviewer selection or depth by themselves. Apply the depth gate before later references. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as selection inputs. `declared_packs` checks the local config only (`pack_roots` remains 0); in remote scope it is `null` and the resolver is not run. If `null` in local scope, read the config's `packs:` key yourself. See `references/persona-catalog.md` and `references/depth-paths.md` for how both paths use that fact.

### Stage 1c: Map criteria files to changed paths

**Goal:** the mapping that pairs each criteria file governing this change with the changed files it governs. Paths, not contents. Both depth paths consume it: the lite path checks the diff against it in context, and Stage 3b decides the `project-standards` dispatch from it.

Enumerate candidates with `jj --ignore-working-copy file list -r "$DIFF_B"` from the absolute workspace root for the captured reviewed tree. Use the reviewed commit for reads, especially if the local workspace has moved. A criteria file that exists only in the reviewed tree must appear, and one deleted there must not. An unavailable head limits this check to criteria evidenced by the supplied diff; report the uncertain scope rather than declaring an empty or complete mapping.

Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth. Keep those whose directory is an ancestor of a changed file — a root-level file governs the whole checkout, `skills/AGENTS.md` only what is under `skills/`.

`CODING_STANDARDS.md` is the designated criteria source, so an instruction file supplies criteria only for changed files that no `CODING_STANDARDS.md` governs, and no file is graded against both kinds. Every governing `CODING_STANDARDS.md` applies cumulatively. When two of them state rules that cannot both hold for the same changed file, the one whose directory is nearer that file decides it, so a nested file's rule wins only for changed files under its directory. Declared Compound Packs are not a criteria kind here. On the full spine they select `learnings-researcher`, which grades them; on the lite and focused paths they are graded in context. Either way they are graded separately from criteria files, so a line that violates a standards rule and a pack rule yields one finding per source.

**Done** when no changed file could be graded against two kinds of criteria. A changed file that no criteria file governs is a complete result, not a gap. A search failure or uncertain scope is recorded as exactly that, never as an empty result; the Review depth gate and Stage 3b each state what it means for them.

Create the review run directory now under the workspace's ignored `.tmp/`. Every path, lite or full, writes its artifacts there. If this directory is not writable or private, report the setup failure without falling back to OS-global scratch:

```bash
umask 077
SCRATCH_ROOT="$workspace_root/.tmp"
for dir in "$SCRATCH_ROOT" "$SCRATCH_ROOT/rocketclaw" "$SCRATCH_ROOT/rocketclaw/ce-code-review"; do
  [ ! -L "$dir" ] && mkdir -p "$dir" && [ -O "$dir" ] && [ -w "$dir" ] ||
    { echo "unsafe or unwritable review scratch path: $dir" >&2; exit 1; }
done
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/rocketclaw/ce-code-review/review-XXXXXXXX") || exit 1
RUN_ID=${RUN_DIR##*/}
printf '%s\n' "$RUN_DIR"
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
