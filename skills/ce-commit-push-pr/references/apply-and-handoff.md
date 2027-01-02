# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the draft title and body and stop. A later explicit apply request is description-update mode.

**New PR** (full workflow, no existing PR from Step 1) — in **Stack mode**, follow the Submit section of `references/stack-submit.md`, report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, re-run the scoped PR lookup in `context.md` using the verified bookmark name only and targeting the base repository. This catches a PR that appeared since Step 1. If the list now shows a PR whose exact head repository and bookmark match, switch to the existing-PR path; resolve ambiguity before acting. On a non-zero result, check auth/connectivity and re-run; do not assume no PR exists. Otherwise create per "Applying via gh" below. Open a draft only when the user or project asks for one; verification this run could not do belongs in the body. Report the URL.

**Existing PR** (full workflow, found in Step 1 or at the create preflight) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so the remaining stack layers submit or sync; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise the new commits are already on the PR from Step 3. Report the URL. If the user explicitly requested applying the rewrite, follow the update rule below. For an optional rewrite, preview the proposed change and ask for approval separately from the monitoring handoff. In `mode:pipeline`, skip optional rewrites.

- **No** — leave the description unchanged and continue to any otherwise authorized babysit handoff.
- **Yes** — apply per "Applying via gh" without a second approval.

**Explicit description update or approved optional rewrite** — compare the proposed title and body with the current PR and preserve existing issue links. Skip `gh pr edit` when unchanged; otherwise apply per "Applying via gh" and report the URL. For an optional rewrite only, the approval question can be: “New title: `<title>`. Summary leads with: `<first two sentences>`. Total body: `<L>` lines. Apply?” An explicit apply request already supplies that approval.

**Authorized babysitting maintenance** — when following `ce-babysit-pr`, refresh a stale description with the verified results of this run, preserving unrelated user-authored content and existing issue links. Apply that factual refresh without a preview approval or standalone description-update flow. Optional rewrites remain separate.

**Explainer archival** — runs only in the full workflow, when `pr_teaching_archive` is on, the body has a `## New concepts` section, and the apply is authorized (new PR or requested/approved rewrite). A declined rewrite skips archival entirely. Resolve every path from the workspace root gathered in Context. Write one file per concept and commit them together. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor in `.git/` or `.jj/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Evaluate ignore rules for every planned file before writing, including paths that do not yet exist. Use a local matcher with Git-ignore semantics, or use JJ itself in a fresh disposable repository under the real workspace's ignored `.tmp/`: copy the applicable `.gitignore` files at the same relative paths, reproduce the source repository's resolved global excludes and backend `info/exclude` in the same precedence order, and place empty probes at the exact planned relative paths only in the disposable repo. From its absolute root, use `jj file track -- <exact-file-filesets>` without `--include-ignored`, then `jj file list -- <exact-file-filesets>` to check whether every probe is in its snapshot. Account for source directories that are symlinks or not directories and keep the probe independent of the source repository's metadata. If any path is ignored or the decision cannot be established, report why and skip archival without writing explainer files.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. Load the runtime message-composition section of `commit-and-push.md`, read the full Go guide, and compare full JJ descriptions using the verified feature tip as the history anchor. Compose a message about the concept or concepts documented and commit only those exact paths by the path-scoped `jj commit` recipe there. Verify the remaining work is intact. Re-apply the **Project publishing gate**, then move and push only the verified feature bookmark per that reference. If there is no file change, verify that the intended remote head already contains the doc before keeping its link.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Build the URL for the repo's actual host — for example `gh browse -n -b <head-branch> -- <path>` prints the link on whatever host `gh` targets, GitHub Enterprise included. Do not hardcode `github.com`, or the link 404s on GHE.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say in one line that babysit was skipped by standing config, and stop.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then invoke the skill through the host's normal skill-invocation mechanism; never ask yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

Pass the explicit PR URL and verify its head repository, head bookmark, configured writable remote, and full head commit against the pushed remote bookmark. When the monitoring workspace needs alignment and is clean, align to that exact commit with `jj new "<verified-pushed-head-id>"` from the absolute workspace root. An empty `@` directly above the verified head is already aligned. Check incoming paths against ignored or unsnapshotted work before any move. Dirty, conflicted, ambiguous, or denied state and unknown push authority go through the safe blocker/decision path; preserve work. Clean alignment and starting or re-arming authorized monitoring need no extra approval and never depend on approving a rewrite.

After a stack submit, hand off the bottom open non-draft PR and verified GitHub stack number with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

Pass verified description-refresh context with the handoff. Keep a separate record for each PR, keyed by base host/repository and PR number, head repository/bookmark/remote, full pushed OID, and verified stack number when applicable. Include only facts supported for that layer: applicable plan or defect context, measured verification results, decisions, and required review records. Preserve supplied dedicated records such as `## Unapplied review findings` verbatim. A stack-wide result is not evidence for every layer.

Give these records to `ce-babysit-pr` for its workspace-local invocation journal so checkpoint, scheduler, and session resumes recover the same records. Keep the callee's exact resume URL and posture rather than substituting the original publishing branch. On entry, transition, or resume, the callee matches each record to the freshly verified PR and head before applying its factual refresh; if the head moved, carry forward only facts still supported by verified history, diff, or checks. Apply eligible facts without waiting for another push and honor opt-out and draft gates. If the handoff does not run, return any unapplied required record to the caller without editing the PR under babysit authority.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No PR created or updated this run.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip, and say `ce-babysit-pr` can start once the PR is ready. An explicit `babysit:continuous` or `babysit:checkpoint` still forces the watch — pass `watch` or `checkpoint` into the invocation so its draft boundary arms.
- **A head branch you cannot push to.** **Fork PRs are drivable — not a hard-off** when you can push the head (common for a branch this skill just pushed): babysit reads state on the **base** repo and pushes fixes to the **head** repo. Hard-off only when the head is not pushable.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

Use local ignored `.tmp/` storage, and keep the resulting paths absolute:

```bash
mkdir -p "$workspace_root/.tmp" &&
BODY_FILE=$(mktemp "$workspace_root/.tmp/pr-body.XXXXXX") && cat >> "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr create -R "<base-owner>/<repo>" --base "<verified-base>" --head "<verified-head>" --title "<TITLE>" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr edit "<verified-pr-url>" --title "<TITLE>" --body-file "$BODY_FILE")
```

Use explicit `<owner>:<bookmark>` for `gh pr create --head` when the verified head is a fork; the unqualified branch-name rule applies to `gh pr list --head`. Run only the applicable command.

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory under `$workspace_root/.tmp` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
