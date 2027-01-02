# Settle the scope

**Outcome:** one diff, staged on disk, with the intent, criteria, packs, policy, and plan it is judged by. Everything here is read-only for the repository.

## 1. Find the reviewed tree and its base

| Target | Reviewed tree | Base |
|---|---|---|
| None, or the bookmark already under review | the working copy (**local**) | merge base with the PR's base bookmark when the bookmark has a PR, otherwise with the verified default bookmark |
| `base:<ref>` | the working copy (**local**) | merge base with `<ref>`, or `<ref>` itself when the only common ancestor is JJ's virtual root |
| PR number or URL | the working copy when it holds the PR (**local**), otherwise the PR head (**remote**) | merge base with the PR's verified fetched base bookmark |
| Another branch | its verified remote or local bookmark (**remote**); use its open PR instead when it has one | merge base with the verified default bookmark |

Resolve `workspace_root` with `jj workspace root` and run every subsequent workspace command from that absolute directory. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) and [revset documentation](https://docs.jj-vcs.dev/latest/revsets/). Run `jj --config='snapshot.auto-track="none()"' status` there before other commands that could snapshot, and name the reported untracked paths in Coverage. This snapshots tracked work without adding untracked files. Read the resulting `@` ID with `jj --ignore-working-copy log --no-graph -r @ -T 'commit_id ++ "\n"'`. Use this exact ID for the local head: it includes committed and working-copy changes. Inspect bookmarks on both `@` and its ancestors, including `@-` when `@` is empty, to identify the active stack. Do not infer its name from the workspace name.

For a bookmark without a PR, identify the default bookmark of the verified repository before resolving the base. Use the verified remotes and bookmarks in JJ, or `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh repo view --json nameWithOwner,defaultBranchRef)` for a GitHub repository. Resolve the resulting remote-qualified bookmark to an exact ID; a similarly named local bookmark is not a substitute for a required remote bookmark.

Use `jj --ignore-working-copy log --no-graph -r 'heads(::<base-tip-id> & ::<reviewed-head-id>)' -T 'commit_id ++ "\n"'` with the verified endpoint IDs. A real merge base must resolve to one commit. If the base is missing or ambiguous, stop instead of substituting the working-copy parent or an unrelated bookmark. Record the exact comparison base and head; use those IDs for the change list, the diff, scope counts, and all historical reads. For intent from commits, use `jj --ignore-working-copy log --no-graph -r '<comparison-base-id>..<reviewed-head-id>' -T 'description ++ "\n"'` so subjects and bodies from the reviewed range are available.

**For a PR**, first run `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view <pr> --json state,title,body,url,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,files,reviews,comments)`. Stop, without reviewing, when it is closed or merged, or when it is plainly automated and trivial, such as a lockfile bump or a release commit. If you are not sure it is trivial, review it. Drafts are reviewed. In `mode:agent` that stop is `{"status":"skipped","reason":"..."}`. A PR reached through a branch name or the current branch is never skipped this way. Fetch the exact base bookmark from the verified base repository with `jj --ignore-working-copy --config=git.abandon-unreachable-commits=false git fetch --remote <verified-base-remote> --branch 'exact:"<baseRefName>"'`; verify its ID against `baseRefOid` before using it.

The working copy holds the PR only when its active bookmark matches the head name, the PR is not from a fork, and `jj log` confirms `(<headRefOid> & ::<working-copy-id>)` contains the exact advertised commit. A matching bookmark name alone can be unrelated.

**When the reviewed tree is remote**, never read the workspace copy of any file as if it were the reviewed one, including unchanged files, criteria, and callers. For a PR head, use the verified advertised commit if present, or fetch the exact head bookmark from its verified repository and remote using the same fetch form. A fork's branch need not exist on `origin`; if there is no verified remote for its repository, treat the head context as unavailable. Accept the fetched head only if its commit ID equals `headRefOid`. Read files with `jj --ignore-working-copy file show -r <id> 'file:"<path>"'`; search with `jj --ignore-working-copy file search -r <id> --pattern <pattern>`. For a remote PR, save its authoritative patch first with `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr diff <pr> --color=never)`. Verify the PR endpoints have not changed across the fetch and patch capture. If the patch fails or no longer matches the requested PR, stop. If a PR patch is available but an endpoint cannot be verified locally, review from the patch alone, use the unknown-scope full-review floor, and state which counts, base attributes, policy, or context reads were unavailable in Coverage. For a branch without a PR, use the exact native JJ range.

## 2. Stage it

Create the run directory, write the diff and the list of changed files into it, and run the two helpers. For a local review, with already captured `BASE` and `HEAD`:

```bash
(
  cd "$workspace_root" || exit 1
  umask 077
  for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$workspace_root/.tmp/rocketclaw/ce-code-review"; do
    [ ! -L "$dir" ] && mkdir -p "$dir" && [ ! -L "$dir" ] && [ -O "$dir" ] || exit 1
  done
  RUN_DIR=$(mktemp -d "$workspace_root/.tmp/rocketclaw/ce-code-review/$(date +%Y%m%d-%H%M%S)-XXXXXX") || exit 1
  echo "$RUN_DIR"
  SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>"
  PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"
  [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; }
  jj --ignore-working-copy --color=never diff --from "$BASE" --to "$HEAD" -T 'path ++ "\n"' > "$RUN_DIR/files.txt" || exit 1
  jj --ignore-working-copy --color=never diff --from "$BASE" --to "$HEAD" --git --context 10 > "$RUN_DIR/source.diff" || exit 1
  awk '/^diff --git /{del=0} del && !/^index /{next} /^deleted file mode /{del=1} {print}' "$RUN_DIR/source.diff" > "$RUN_DIR/full.diff" || exit 1
  "$PY" "$SKILL_DIR/scripts/review-scope.py" --base "$BASE" --head "$HEAD" --local --docs-root "<root>" || exit 1
  "$PY" "$SKILL_DIR/scripts/packs-resolve.py"
)
```

For a remote review, write the same two files from the saved PR diff, or for a branch with no PR from `jj diff --from <base-id> --to <head-id> --git --context 10`. Use the JJ path template for a verified range; otherwise decode the patch paths (rename destinations and deletion sources). Pass the exact `--base <base-id> --head <head-id>` without `--local`, even when an endpoint is unavailable (pass an empty argument there). Skip `packs-resolve.py`, because the local config is not the reviewed tree's.

The scope helper's `hard_block_full` decides one depth rule; its other fields are hints about where to look. Its counts cover exactly `--base` to `--head`, with additions plus removals and separate test and whole-file-deletion treatment. At 200 executable non-test lines the full review is mandatory. A changed path marked `linguist-generated` by the comparison base's versioned `.gitattributes` is still in the review, but is neither counted nor uncounted. The nearest attributes file and last matching assignment win, including `-linguist-generated` or `linguist-generated=false` clearing the mark. A head-only mark has no effect. Report the helper's `generated_files` by name in Coverage; any other binary, conflict, or uncounted entry forces full review. Strip deleted bodies only from the reader-facing patch as shown above; read a deleted body with `jj --ignore-working-copy file show -r <base-id> 'file:"<path>"'` when a check needs it.

## 3. Find what it is judged by

**Criteria.** In the reviewed tree, find the `CODING_STANDARDS.md`, `CLAUDE.md`, and `AGENTS.md` files that sit in a directory above a changed file. Pair each changed file with every `CODING_STANDARDS.md` above it. Only when it has none, pair it with the instruction files above it, and name that fallback in Coverage. No file is judged against both kinds. Where two standards files conflict, the nearer one wins for the files under it. No criteria is a complete result; a search that failed is not, so say which it was.

**Compound Packs.** Each of the resolver's `roots` is a directory of team rules. Report its `errors` and `warnings` in Coverage.

**Review policy.** A `REVIEW.md` at the repository root, or in a directory above a changed file, tells reviews how to behave here. Read it with `jj --ignore-working-copy file show -r <base-id> 'file:"<path>"'` from the base, because a change must not be reviewed under a policy it wrote. If the change edits a policy file, say in Coverage that its new version was not applied. In the root file, a line holding only `@<path>` includes that file from the same ref, one level deep; skip one you already read as criteria. Save what you read to `<run-dir>/review-policy.md` under headings that give each file's path and the paths it governs. Say so when a policy file exists but could not be read.

**Intent.** Write two or three lines on what the change is meant to do, from the PR text or the commits, the conversation, and the plan. Add, in the user's own words, every limit they set on what to look at or raise. A reader knows only what its brief carries.

**Plan.** Take the first of: the `plan:` argument; a plan path in the PR body that exists; a file in `<root>/plans/` whose name clearly matches the branch. The first two are **explicit**. An ambiguous PR-body match, or a match on the branch name, is **inferred**. Two or more candidates on the branch name means no plan: a wrong plan is worse than none. From the plan, note its requirements (`### Requirements` under `Product Contract`, or the older `## Requirements` or `## Requirements Trace`) and its `## Implementation Units`, and with `plan_group:` only the units in that group and the requirements they trace to. If the label matches no group heading, say so in Coverage and use the whole plan. A Product Contract with no units states intent only. Keep any decision marked `session-settled:`, with the alternative it rejected, to yourself: readers must stay free to question it, and you reconcile it at the end.
