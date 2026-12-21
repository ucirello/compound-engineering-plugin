# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body as a draft and stop. A later explicit apply request enters description-update mode.

**New PR** (full workflow) — Step 5 in Stack mode follows [Submit](stack-submit.md#submit-step-5). Otherwise, immediately before creating, re-run the exact PR-list probe in [Context](context.md) against the base repo using only the bookmark name. A PR with a verified matching head repo and bookmark takes the existing-PR path. A moved head or ambiguous match blocks until resolved. If the probe fails, resolve auth or connectivity before creating; only exit 0 with `[]` authorizes a create. Open it as a draft only when the user or the project asks; verification this run could not do belongs in the body. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so the remaining layers submit or sync. Otherwise, report the PR URL. If rewriting is optional, preview the proposed title and body and ask once whether to apply that specific rewrite. Pipeline mode skips optional rewrites. Declining leaves the original description in place and proceeds to any otherwise authorized monitoring. Keep this approval independent of clean-head alignment and monitoring.

**Explicit description update or approved optional rewrite** — compare the proposal to the latest title and body and do not call `gh pr edit` for an identical result. If the PR head or description changed during preparation, re-check the exact PR, preserve concurrent user edits, and stop if the approved scope can no longer be confirmed. Apply the authorized update via the explicit PR URL. An already-authorized babysit factual refresh follows the babysitter's maintenance path without preview approval, preserving unrelated user-authored content and existing issue links.

**Explainer archival** — runs only in the full workflow when `pr_teaching_archive` is on, the body has a `## New concepts` section, and apply is authorized (a new-PR create or an authorized existing-PR rewrite). A declined rewrite skips archival. Resolve every path from the absolute workspace root gathered in Context. Write one file per concept and commit only those files together.

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<workspace-root>/.rocketclaw/config.yaml` only (`<workspace-root>` from `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the workspace and is neither its root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value; never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Check every proposed path against the workspace's effective ignore rules before writing, including nonexistent paths. Use a local Git-ignore-format matcher, accounting for parent-directory exclusion, nested `.gitignore` files, negations and repository/global excludes. If any path is ignored or the result cannot be established, warn and skip all archival without writing. Never force-track ignored content.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. Replace an existing explainer only when its identity is verified and it has no unrelated edits.
3. Use [Compose each message](commit-and-push.md#compose-each-message), including the full Go guide, source excerpts, and verified recent subjects and bodies; the message should explain which concepts these docs teach. Verify the archival change sits directly atop the intended published head and commit only the explainer paths: `jj commit -m "<message composed from the standards above>" -- "file:<explainer-path>"`. Re-apply the **Project publishing gate** and the exact bookmark/remote verification before pushing. If the docs are unchanged and already present on the verified head, keep their links without making a new commit.
4. Add a blob URL at the verified pushed commit for each doc under `## New concepts`. Use the actual head repository and host, including on forks or GitHub Enterprise. Verify the published file exists at that commit before linking it.

If archival fails, preserve the remaining state, warn, and omit the link. Continue the PR operation only on the previously verified published head and only if authority and PR identity are still known. Never guess that an uncertain push failed or succeeded.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `<workspace-root>/.rocketclaw/config.yaml`. Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Without a per-run `babysit:` token, babysit is off only when the winning active value is exactly `false`; otherwise the default is **on**. An opted-out handoff is a successful terminal: report the URL and the skip, along with any known needs-human residual.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. After verifying alignment and eligibility below, announce the handoff in one non-blocking line and load the skill through OpenCode's native skill mechanism. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land. Include the verified remote stack identity and the ordered authorized PR scope; a pipeline stack submission supplies stack-wide scope. Report the ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Verify and align the handoff** — after resolving the opt-out and draft boundaries, re-read the PR by URL and match its base repo, head repo, bookmark, exact head commit, and the JJ remote authorized for pushing to that head repo. Verify the fetched remote bookmark points to the same commit; check the local bookmark for conflict, unpublished commits, or an unrelated target. Confirm the target workspace has no tracked, untracked or ignored work that would be moved or overwritten, and no conflicts. A clean `@` directly on the head, or an empty `@` directly above that exact head, is already aligned. Otherwise, if the workspace is verified clean and belongs to this task, run `jj new <verified-head-commit>` there and confirm its exact parent and conflict-free state. Do not rewrite an unrelated bookmark or reset/discard anything. A dirty or conflicted workspace, colliding ignored files, ambiguous head, denied permission, or unknown push authority takes the existing needs-human/blocked path; do not report that monitoring started. Verified clean alignment and starting or re-arming already-authorized monitoring need no extra approval.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No PR created and no new commits shipped to an open PR this run. Declining a description rewrite does not count as an absence of shipped work.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip, and say `ce-babysit-pr` can start once the PR is ready. An explicit `babysit:continuous` or `babysit:checkpoint` still forces the watch — pass `watch` or `checkpoint` into the invocation so its draft boundary arms.
- **A head bookmark without verified push authority.** For a fork, babysit reads the **base** repo and pushes fixes to the verified **head** repo only when authority is confirmed. Report denied or unknown access as a blocker and preserve state.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

Run the repository-scoped `gh` calls in this reference using `GIT_DIR=$(jj git root)` from the absolute workspace root, per [Context](context.md). Without a JJ workspace, description updates must use the verified explicit PR URL. Write the body to a temp file and pass `--body-file <path>`. Never send the body on stdin or interpolate it into `--body`; wrappers can silently create an empty body.

```bash
mkdir -p "$scratch_root" && BODY_FILE=$(mktemp "$scratch_root/pr-body.XXXXXX") && cat > "$BODY_FILE" <<'PR_BODY_END'
<the composed body markdown goes here, verbatim>
PR_BODY_END
```

`scratch_root` is an absolute path under `$(jj workspace root)/.tmp/`, or local `.tmp/` outside a JJ workspace. Keep images, fallback body files and errors there too. Verify `.tmp/` is ignored before writing inside a workspace. The quoted sentinel keeps `$VAR`, backticks, and other shell syntax literal.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

For create, supply the verified head bookmark or `<head-owner>:<bookmark>` for a cross-repository head. Verify the returned PR has the expected repository, bookmark and commit before continuing. If the installed CLI does not support that verified head selector, report the blocker rather than selecting a different fork.

```bash
GIT_DIR=$(jj git root) gh pr create -R "<base-repository>" --base "<verified-base>" --head "<verified-head>" --title "<TITLE>" --body-file "$BODY_FILE"
GIT_DIR=$(jj git root) gh pr edit "<verified-pr-url>" --title "<TITLE>" --body-file "$BODY_FILE"
```

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file alongside the images under local `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
