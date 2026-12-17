# Determining the reviewed diff and scope

## Stage 1: Resolve scope and capture both endpoints

Identify the enclosing JJ workspace's absolute root (`workspace_root`, the nearest ancestor containing `.jj`). Run every JJ command there. Run repository-scoped GitHub operations there and only after Git backend root discovery succeeds:

```bash
review_gh() (
  cd "$workspace_root" || exit 1
  GIT_DIR=$(jj git root) && [ -n "$GIT_DIR" ] || exit 1
  export GIT_DIR
  gh "$@"
)
```

Resolve revisions to exactly one full commit ID with `(cd "$workspace_root" && jj log --no-graph -r "$revision" -T 'commit_id ++ "\n"')`, checking command status and that exactly one ID is returned. For local scope capture the working-copy revision once, including saved tracked edits. Use `--config 'snapshot.auto-track="none()"'` on that capture to leave files JJ has not yet tracked outside this review. On all later repo reads use the captured IDs and `--ignore-working-copy`; do not update the snapshot, edit or switch revisions. If the working copy changes during review, continue using the captured revision for evidence and disclose the mismatch. `UNTRACKED:` names excluded untracked files you observe (e.g., new paths present on disk but absent in the captured inventory); use the repository's ignore rules and do not include ignored artifacts. Files previously snapshotted by JJ are tracked. Untracked paths are outside the review and never block it.

- **Explicit `base:`.** Do not combine it with a PR number, URL, or bookmark target. The caller supplied the base; resolve it directly and pair it with the captured local head. No base detection or fork-point substitution.
- **Standalone / current bookmark.** Find the current bookmark from the captured head's lineage (an empty `@` directly above a bookmarked change is normal). Prefer the associated PR's verified base, then the configured trunk/default bookmark, verifying repository and remote. If no unambiguous base can be resolved, stop. Compute the comparison base once as `fork_point(<base-tip-id> | <head-id>)`; multiple fork points are ambiguous. Do not collapse a branch review to just `@-` vs `@`.
- **Explicit bookmark.** If it identifies the current bookmark and tree, use standalone. Otherwise try `review_gh pr view <bookmark> --json baseRefName,url,headRefName`; if an eligible PR exists, use PR mode. Otherwise resolve the target as the exact verified remote bookmark (e.g. `name@origin`) or the explicitly selected local bookmark. Fetch with `(cd "$workspace_root" && jj --ignore-working-copy git fetch --remote "$remote" --branch "$bookmark_pattern")` when needed, where `bookmark_pattern` is the quoted `exact:"<bookmark>"` string pattern. Check the fetch result and resolve the expected named ref exactly. Compare its captured ID with the unique fork point against the verified base tip. If the head cannot be resolved, stop and suggest passing its open PR or reviewing the current workspace with `base:`. On success use `branch-remote`, pass `<branch-head-ref>`, and never inspect workspace files as evidence for that branch.
- **PR number or GitHub URL.** No checkout. Use `review_gh pr view <target> --json number,state,title,body,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,url,files,reviews,comments`. Skip closed/merged PRs. For a substantive/trivial judgment, dispatch a lightweight native reviewer (model rules in `subagent-model.md`) with title, body and paths; only skip when it finds an obvious automated/trivial manifest, lockfile or release change with no substantive code changes. A missing judgment is reason to continue. Drafts are eligible. Default mode emits the reason for a skip; `mode:agent` emits just `{"status":"skipped","reason":"<reason>"}`.
  - **`local-aligned`** requires a verified matching bookmark, a same-repository PR, and `headRefOid` in the captured workspace head's ancestry (verify `::(<head-id>) & <headRefOid>` resolves to that exact ID). Compare the unique fork point of the captured local head and verified PR base tip against the local head. This includes unpushed changes; do not mix in remote hunks.
  - **`pr-remote`** keeps `BASE:` as `pr:<number-or-url>` only as a logical marker. Use the API file list and `review_gh pr diff <target> --color=never`, saving and checking status before filtering. Verify metadata again after fetching the patch: if head/base OIDs changed, recapture the complete range and patch together or stop. On failure report it; never check out the PR or substitute the local tree.
  - Best-effort fetch the verified base and exact head bookmarks from their respective verified remotes without checkout. Accept the captured `headRefOid` for `PR_HEAD_REF` and `baseRefOid` for base tip only when those exact IDs are locally available (verify the named fetch result or an existing exact object). A same-named bookmark in the wrong fork is not evidence. Set `PR_BASE_REF` to the unique fork point between those captured tips; if a verified base is unavailable, omit it, use diff hunks for deleted bodies and schema drift, and list that limit in Coverage. Never assume `main`. Pass `<pr-scope-mode>pr-remote</pr-scope-mode>` and only verified `<pr-head-ref>` / `<pr-base-ref>`. With no verified head, reviewers use hunks only.

For local and branch scopes keep `BASE:` and `HEAD:` as the captured IDs. Read paths and patch from the same exact range:

```bash
(cd "$workspace_root" && jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --name-only)
(cd "$workspace_root" && jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10)
```

Store `FILES:` and `DIFF:`; reject a failed command before filtering its output. In all scopes omit whole-file deletion bodies, preserving header/path, for example by applying `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'` to the saved patch. Reviewers who need a body read the exact comparison base with `(cd "$workspace_root" && jj --ignore-working-copy file show -r "$DIFF_A" "root-file:$path")` (encode unusual literal paths as a quoted fileset string). Remote reviewers and validators must use `jj file show` at the supplied head or the saved patch; local Read/Grep can inspect files only when they still match the captured head.

## Stage 1b: Compute deterministic scope signals

Run the bundled `scripts/review-scope.py` from the workspace root. Use the exact same captured endpoints; do not recalculate a merge base or pass `@`. In remote scope still pass both flags even if an exact ref was unavailable; the helper will report unknown scope and force full review rather than compare against a local tree.

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>"
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"
[ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; }
case "$SCOPE_MODE" in
  pr-remote|branch-remote)
    (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "${DIFF_A:-}" --head "${DIFF_B:-}" --docs-root "<root>");;
  *)
    (cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/review-scope.py" --local --base "$DIFF_A" --head "$DIFF_B" --docs-root "<root>");;
esac
```

`hard_block_full` is the floor in `modes-and-output.md`: named hard-block classes, unknown scope, uncounted files, or `size_band: large` (at least 200 executable non-test additions plus removals, excluding whole-file deletions). The helper separately records `deleted_files`, `deleted_exec_nontest_lines`, and `deleted_band` for inspection. Files marked `linguist-generated` by `.gitattributes` at the comparison base are reported in `generated_files`; name them in Coverage. Applicable files are read with `jj file show` at the base, root first and nearest directory last, with the last matching assignment winning (`-linguist-generated` and `=false` clear). Generated paths are excluded from the counts and from `uncounted_files`, even when binary. An unmarked binary or conflicted path forces full. Head-only marks do not apply. Generated paths remain reviewable and in the file inventory.

`signals` and `silent_pass_classes` guide consequence judgment; neither awards lite. On the full spine Stage 3 still judges auth, payments, mutation, external I/O, concurrency and execution risk. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as reviewer selection inputs. `declared_packs` reads only `uses:` from the local `compound.yaml` without resolving sources (`pack_roots` is always 0); it is null in remote scope. If null in local scope, read the key yourself. Apply the depth gate before later stages.

## Stage 1c: Map criteria files to changed paths

Enumerate from the captured head (`jj file list -r "$DIFF_B"` from `workspace_root`); never infer them from an unrelated workspace. Candidates are `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` whose directory governs a changed path. All applicable `CODING_STANDARDS.md` files apply cumulatively; the closest governs a conflict. Instruction files supply criteria only where no designated standards apply; never grade a path against both kinds. Declared Compound Packs are graded separately by the selected learnings lens or inline on lite/focused paths. A missing criteria file is a complete result; inability to enumerate is uncertain coverage.

Create a private run directory below `<workspace-root>/.tmp/rocketclaw/ce-code-review/`. Verify the local `.tmp/` tree and scratch parents are owned, non-symlink directories and excluded from review/snapshot scope. Use a unique run ID, private permissions and absolute paths; stop if local scratch is unsafe or unavailable. No fallback outside the workspace.

### Stage log

Use `scripts/run-log.py` with the same Python discovery as above, and `event --run-dir "$RUN_DIR" --start scope` when creating run artifacts. Record boundaries with `--end <stage> --start <stage>` in the next shell call, adding reviewer/candidate counts, host-provided tokens or `--fact key=value` as available. Scope then review/receipt on lite/focused; scope then select/dispatch/validate/merge/report on full. Record a peer span when applicable, including when collected serially. `summarize` folds `stages.jsonl` into the receipt.

## Stage 1d: Stage the review policy

Read root and applicable ancestor `REVIEW.md` files at the comparison base, using `jj file show` from `workspace_root`, never from the head. The root governs all paths and nested policies add scoped instructions. Root includes containing only `@<path>` resolve from the same base, one level deep; skip includes that will already be read as criteria. A changed policy does not apply; state that in Coverage. Record found-but-unread policies separately from absent policies. When the exact base is unavailable, disclose the gap. Write vetted content to `<run-dir>/review-policy.md`, with headings for each path and its applicable files. This policy is separate from criteria.

## Task visibility

For the multi-agent path use native task tracking where available, after scope resolution. Show review outcomes, not individual reviewer bookkeeping, and update at meaningful transitions.
