# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1, resolve branch and PR state) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` instead of `gh pr create`; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, **always** re-run `gh pr list --head <branch> --state open --json number,url,isDraft,headRefName,headRepositoryOwner` (branch name only; target the base repo on a fork, per Context). This catches a PR that appeared since Step 1, or one the Step 1 check missed because it came back **unknown**, so you do not open a duplicate. If the list now shows a PR whose `headRepositoryOwner` and `headRefName` match the current head, switch to the existing-PR path. When several forks match, pick by head owner as in Step 1 rather than assuming index 0. If this re-check itself exits non-zero, resolve `gh auth status` or connectivity before creating; do not assume no PR exists. Otherwise apply per "Applying via gh" below using `gh pr create`. Open it as a draft only when the user or the project asks for one; verification this run could not do belongs in the body, not in draft status. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so the remaining stack layers submit or sync (shipping from the middle of a stack is normal); then report the bottom open non-draft PR URL and continue to the babysit handoff with the posture derived below. Otherwise the new commits are already on the PR from Step 3 (commit and push). Report the PR URL. An explicit request to apply a rewrite already authorizes it. Otherwise an optional rewrite requires approval through the single preview below. In pipeline mode, skip optional rewrites.

If the optional rewrite is declined, retain the current title and body and continue to any otherwise authorized babysit handoff. Never bundle approval for that rewrite with clean-head alignment or monitoring.

**Description update mode or an existing-PR rewrite** — first compare the proposed title and body with the existing PR. If identical, keep them and do not call `gh pr edit`. If apply has not been authorized, preview: "New title: `<title>` (`<N>` chars). Summary leads with: `<first two sentences>`. Total body: `<L>` lines. Apply?" A declined standalone update may be regenerated from the user's focus; do not apply it. An explicit apply request, a description-update invocation in `mode:pipeline`, or approval of the preview authorizes applying via `gh pr edit` and reporting the URL. A request just to draft remains description-only.

**Already-authorized babysitting maintenance** — `ce-babysit-pr` applies any factual refresh needed to reflect verified results of that run directly. Preserve unrelated user-authored content and existing issue links. Keep this out of the standalone description-update/optional rewrite flow: do not ask for another yes/no or preview approval. Honor actual tool permissions and stop for genuine scope or authority decisions.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply is authorized (a new-PR create or an authorized existing-PR rewrite). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the absolute workspace root gathered in Context. With two taught concepts, write one file per concept and select both in a single commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = absolute `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.git/` or `.jj/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Before writing, evaluate each prospective path against JJ's effective ignore rules with Git-compatible local ignore-pattern matching. Evaluate the configured `core.excludesFile` (or the default `$XDG_CONFIG_HOME/git/ignore` / `$HOME/.config/git/ignore`), then the backend's `info/exclude`, then `.gitignore` files from the workspace root to the proposed file's parent; preserve negation and ignored-parent rules. Check `jj file list -r @` to distinguish existing tracked files from new files. If a new path is ignored (or ignore status cannot be verified), warn and skip archival entirely, writing nothing; never force tracking.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. If the files are unchanged and already committed on the head branch, keep the link and continue. Otherwise compose a description using the full instructions and quoted source in `commit-and-push.md`, with the taught concepts as its semantic content and the feature tip as the history anchor. Confirm JJ tracks the files after the write; if auto-tracking is disabled for them, use `jj file track` with only the verified paths and no override flags. Verify the paths again before the path-scoped `jj commit`. Re-apply the **Project publishing gate** to the exact resulting commit, advance only the verified head bookmark and push as in Step 3.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Build the URL for the actual **head** repository, including its host — for example `gh browse -R <head-host>/<head-owner>/<head-repo> -n -b <head-branch> -- <path>`. This includes fork heads and GitHub Enterprise.

If the doc write, commit, publishing check, or push fails, warn and continue without the link using only the last verified published head. Re-check which head the server has before creating or updating the PR. Keep local work available for recovery.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = absolute `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The standing setting is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. `babysit:off` skips this handoff. `babysit:continuous` or `babysit:checkpoint` overrides a standing opt-out only if it conveys the user's explicit choice to monitor on this run, either directly or faithfully passed through by the caller. An automatically constructed token, inferred mode, or workflow default cannot override the opt-out. If the opt-out still applies, report the PR URL and say monitoring was skipped by standing config; that is a successful finish. When the handoff is authorized and the other gates below pass, use the requested mode.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then load `ce-babysit-pr` in OpenCode with the exact PR URL and verified head identity. Starting or re-arming authorized monitoring is a routine action; do not ask again. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

Use the callee's alignment instructions before it takes ownership. Verify the PR head repository, branch, exact commit ID, matching JJ bookmark/remote and push authority. A clean empty `@` directly above that head is already aligned. If otherwise clean, align to the verified head with `jj new <exact-head-id>` from the target workspace's absolute root and verify the new empty working change and parent. Check that the move will preserve ignored/untracked files as well as tracked work; if dirty or conflicted, the target or authority is uncertain, or a permission is denied, report the blocker through the callee's safe decision path. Never reset, discard work, or guess a target. Routine clean alignment requires no additional approval.

After a stack submit, pass the verified stack number and the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No PR created or updated this run.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip and say `ce-babysit-pr` can start once the PR is ready. If the user explicitly chose `babysit:continuous` or `babysit:checkpoint` for this run, directly or through a faithful caller pass-through, pass `watch` or `checkpoint` so the callee can arm its draft boundary. An automatically constructed token cannot authorize that draft watch. This exception leaves the other handoff gates in force and authorizes no edits or ready-for-review change on the draft.
- **A head branch you cannot push to.** **Fork PRs are drivable — not a hard-off** when you can push the head (common for a branch this skill just pushed): babysit reads state on the **base** repo and pushes fixes to the **head** repo. Hard-off only when the head is not pushable.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

From the absolute workspace root, with `GIT_DIR=$(jj git root)` set for all repository-scoped `gh` calls, write the body to a file under local `.tmp/` and pass it via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp"
BODY_FILE=$(mktemp "$workspace_root/.tmp/pr-body.XXXXXX") && cat > "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
gh pr create -R "$base_repo" --base "$base_branch" --head "$head_selector" --title "$title" --body-file "$BODY_FILE"
gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE"
```

Use the verified branch for `head_selector`, with `owner:branch` for a fork when supported by the create command. Validate the resulting PR against the intended head and base; never let `gh` select a checkout or offer to push on your behalf.

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in their run directory under local `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "$images_dir/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So whatever the exit status, do not run `gh pr create` a second time. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again without the images that failed. Either way, report which images did not upload.
