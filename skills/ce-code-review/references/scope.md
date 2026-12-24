# Determining the reviewed diff and scope

### Stage 1: Capture the range

Find the enclosing JJ workspace root and use its absolute path as `workspace_root`. Run every JJ command from that root. Scope repository GitHub CLI calls with `GIT_DIR` from that same root, for example:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR &&
  gh pr view <number-or-url> --json number,state,title,body,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,url,files,reviews,comments)
```

Never switch or update the reviewed checkout to resolve a target. Resolve each endpoint to one full commit ID, using `(cd "$workspace_root" && jj log --no-graph -r "$rev" -T 'commit_id ++ "\n"')`, and keep the IDs for every later step. A local range ends at the captured `@` snapshot (including newly added/nonignored working-copy files). An empty `@` still includes all changes from its ancestors back to the chosen comparison base. Remote probes that must not snapshot use `--ignore-working-copy`. Identify the current branch from its unique relevant bookmark and verified remote/PR relationship; check the nearest carried bookmark on `ancestors(@)` including `@-`, since `@` need not be bookmarked.

- **`base:<rev>`:** use that exact resolved revision as the comparison base, with the captured `@` as head. Do not combine `base:` with a PR or branch target. Describe the scope as `standalone`.
- **PR number or URL:** probe state/title/body/files first; closed/merged PRs return `skipped`. For the automated/trivial-PR check, ask a lightweight native subagent per `subagent-model.md` whether the metadata represents only an automated release, lockfile/manifest churn, or a version-only bump without substantive changes. When in doubt, or when no usable judgment returns, review normally. A positive judgment skips with an explanation and says how to request a review explicitly (`base:` on the relevant checkout). Default skips use plain text; `mode:agent` returns `{"status":"skipped","reason":"<same message>"}`. Review drafts normally. Use the PR metadata's head and base OIDs; where necessary fetch the exact branch names from the verified repository using `jj git fetch --remote <verified-remote> --branch <exact-name>` without switching. A same-named branch does not attest its identity. Accept an endpoint only if it matches the appropriate metadata OID; on mismatch or missing endpoint, name that in Coverage and do not substitute a branch tip.
- **PR local alignment:** require a carried bookmark matching `headRefName`, a non-fork PR, and the exact PR head in `::<captured-local-head>`. On success use the captured local head including unpushed fixes; diff it against its unique common ancestor with the verified base tip. Set `local-aligned`. Otherwise use `pr-remote` and use PR files and scoped `gh pr diff <number-or-url> --color=never`. Capture it successfully before filtering; if it fails, stop with an actionable error. Re-read and compare PR OIDs after capture; if the PR moved, discard the diff and re-resolve once or report unstable scope. Derive its comparison base as the unique common ancestor of the verified PR base tip and actual PR head. Keep `BASE:` as `pr:<number-or-url>` in `pr-remote`, and expose the real comparison base and attested head separately as `PR_BASE_REF` and `PR_HEAD_REF`. If only the diff is available, allow hunk-only inspection, explicitly record the missing endpoints and force full depth. Derive prior-feedback eligibility from reviews other than empty approvals or from comments.
- **Named branch:** when it is the verified carried bookmark, use the standalone path. Otherwise look up its PR using scoped `gh pr view <branch>` and use the PR path if present. If no PR applies, resolve the intended remote bookmark or explicitly identified local branch without checking it out. Resolve its verified base (associated PR base, or the known default bookmark/`trunk()` when appropriate). Set `branch-remote`, with the exact branch commit as the head. If branch or base is unresolved, stop with a scope error.
- **Standalone:** resolve the associated PR's verified base or the known default bookmark (`trunk()` only if it identifies that verified default). Never use `@-` as a substitute for a missing branch base. Compute the unique common ancestor with the captured local head. If the base cannot be resolved, stop with a scope error.

Resolve a unique common ancestor using `heads(::<base-tip-id> & ::<head-id>)`; an empty, ambiguous, or synthetic root-only result for unrelated histories is not a verified branch base. For local and branch-remote scope, list paths and capture the patch for the same IDs:

```bash
(cd "$workspace_root" && jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" \
  -T 'json(path) ++ "\n"')
(cd "$workspace_root" && jj --ignore-working-copy diff --from "$DIFF_A" --to "$DIFF_B" --git --context 10)
```

Preserve status and provenance for renames; diff paths are relative to the workspace root. JJ's snapshot includes nonignored additions it tracks, so don't exclude them by treating them as untracked. Record any known excluded untracked paths in `UNTRACKED:`/Coverage; inspect snapshot warnings for omitted paths and report anything affecting coverage. Ignored data stays outside review scope.

Keep only whole-file deletion headers in the reviewer patch. Work from a successfully captured patch, then remove the deleted bodies with `awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}'`. Readers can retrieve a deleted body from the comparison base with `(cd "$workspace_root" && jj --ignore-working-copy file show -r "$DIFF_A" -- "$path")`. Supply the scope mode and immutable remote head/base IDs to reviewers and validators. Remote scope never reads changed files from the workspace; use `jj file show` at the exact head or the supplied hunks.

### Stage 1b: Compute deterministic scope signals

Use the exact comparison IDs captured in Stage 1, including for multi-commit reviews; the helper never recomputes the common ancestor. Resolve a runnable Python 3 interpreter and anchor `SKILL_DIR` to the absolute directory of this `SKILL.md`.

```bash
(cd "$workspace_root" &&
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$DIFF_A" --head "$DIFF_B" --docs-root "<root>")
```

In local scope add `--local` to this invocation. In remote scope always supply both options even if one ID is missing; use an empty value for an unresolved endpoint so the helper returns unknown, never a local comparison.

The helper reads the comparison base's root and applicable nested `.gitattributes` with `jj file show`. Last matching attribute wins, and `-linguist-generated`, `!linguist-generated`, or `linguist-generated=false` clears the mark. Macro definitions in the root attributes file can set or clear the mark when used in either root or nested rules. A reviewed-head-only mark has no effect. `generated_files` names paths left out of the size counts and `uncounted_files`; keep those paths in the review inventory and name them in Coverage. Every unmarked binary or conflicted path forces full depth.

`hard_block_full` is a floor, including unknown scope, uncounted paths, named hard-block path classes and `size_band: large` (at least 200 non-test executable additions plus deletions). Whole-file deletions count separately toward `deleted_exec_nontest_lines`/`deleted_band`, not the executable floor. `silent_pass_classes`, `unclassified_lines`, and `signals` inform consequence assessment but never award lite. Use `test_files_changed`, `agent_surface`, `has_learnings_corpus`, and `declared_packs` as reviewer-selection inputs. `declared_packs` is a parse-only check of the local root `compound.yaml`; no packs resolve here (`pack_roots` is 0). In remote scope it is `null`; in local scope a `null` result means read `uses:` from the root `compound.yaml` yourself. Apply the Review depth gate in `modes-and-output.md` before later stages.

### Stage 1c: Map criteria files to changed paths

Enumerate `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` at any depth in the reviewed head (use `jj file list -r <captured-head>` or inspect the verified aligned workspace). Keep only ancestors of changed files. A designated `CODING_STANDARDS.md` governs all changed files in its subtree; multiple standards files apply cumulatively, with nearer files taking precedence on contradictions. Use instruction files only for paths without any designated standards. Judge declared packs separately and report their coverage. An empty successful criteria search is complete; an uncertain/failed search forces full depth and must be reported.

Create a private unique run directory under the absolute workspace-local `.tmp/ce-code-review/` (also use `.tmp` below the current directory for diagnostics outside a workspace). Reject symlinked or foreign-owned scratch components. Use `umask 077` and create a single run directory using `mktemp -d` with an explicit template inside that root. If creation fails, stop instead of using a global temporary directory. Stage the inventory and diff there for all review depths.

### Stage log

Use `scripts/run-log.py` to record timing in `<run-dir>/stages.jsonl` and fold it into `metadata.json` with its `summarize` command. Open the scope stage with `event --run-dir "$RUN_DIR" --start scope`. Later boundaries can combine `--end <stage>` and `--start <stage>` and include `--reviewers`, `--candidates`, `--tokens` if known, or `--fact key=value`. The stages are `scope`, then `review` and `receipt` on lite/focused (with `peer` overlapping `review` on focused), or `select`, `dispatch`, `validate`, `merge`, `report` on full (with `peer` overlapping `dispatch`). Combine the log call with work already in flight where possible.

### Stage 1d: Stage the review policy

Read root and governing ancestor `REVIEW.md` files from the exact comparison base via `jj file show`. These supply review severity, evidence, exclusions and caps, separate from criteria. Follow a root line containing only `@<path>` at that same base, one level deep; skip a file already used as criteria. Save policy and paths governed to `<run-dir>/review-policy.md`. A missing base copy means no rule from that path; an unreadable copy or missing base must be reported. If any supplied policy path changed in the diff, report that the reviewed-tree version was not applied.

## Task Visibility

Use native task tracking when available to show outcomes and meaningful stage transitions. Add conditional work only when selected; normal progress and the final report are sufficient when task tracking is unavailable.
