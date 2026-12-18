# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` instead of `gh pr create`; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, **always** re-run the scoped PR-list query from Context against the base repo, using the bare bookmark as `--head`. This catches a PR that appeared since Step 1 or was missed because the result was unknown. If there is an exact match on head repository and bookmark, take the existing-PR path. Stop on ambiguity. If the query fails, resolve authentication or connectivity before creation. On verified absence, create the PR as below. Open it as a draft only when the user or project asks; incomplete verification belongs in the body. Report the URL.

**Existing PR** (full workflow) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so remaining layers submit or sync, then report the bottom open non-draft PR and hand off as below. Otherwise report the PR URL. If proposing an optional rewrite that was not explicitly authorized, compose a preview and ask once, independently of the monitoring handoff. Pipeline mode skips unauthorized rewrites.

- **No** — skip the description rewrite and continue to the babysit handoff rule below.
- **Yes** — apply the preview the user accepted. A materially different proposal still requires approval.

**Description update or existing-PR rewrite** — compare the proposed title and body with the existing PR; if identical, skip the edit. When the user has explicitly authorized applying the update, apply it and report the URL without another approval. For an optional interactive rewrite, ask: "New title: `<title>` (`<N>` chars). Summary leads with: `<first two sentences>`. Total body: `<L>` lines. Apply?" If declined, keep the current description and proceed to any otherwise authorized monitoring. During already-authorized `ce-babysit-pr` maintenance, the callee applies a stale-description refresh from verified run results without entering this preview flow; preserve unrelated user-authored content and issue links.

**Explainer archival** — runs only in the full workflow, when `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and apply is authorized. A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the workspace root gathered in Context. With two concepts, write one file per concept and include both in one scoped commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Before writing, evaluate ignore rules for each exact target, including absent paths. Read the workspace's applicable `.gitignore` files, Git-backed repository excludes and configured global excludes; honor precedence, negations, ignored parent directories and directory-only patterns. If a target is ignored, or the result cannot be determined safely, print a one-line warning and skip archival entirely. Never force-track it.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. Follow the full message-composition instructions and source excerpts in [Committing and pushing](commit-and-push.md). Use the verified feature history as the style anchor; describe the archival work and concepts taught. Use `jj commit -m "<message composed from the standards above>" -- <explainer-paths>` from the absolute workspace root and preserve all unrelated changes. Re-apply the **Project publishing gate** to the resulting exact commit, then move and push only the verified feature bookmark per Step 3. If the docs are unchanged and already present at the pushed head, keep the links and continue.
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

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Exact workspace alignment before handoff.** After checking the opt-outs and watch boundaries, re-read the PR from its base repository and verify its full head repository, bookmark and `headRefOid` against the verified head remote URL and fetched remote bookmark. Verify the local bookmark agrees; do not move a divergent local bookmark to make it match. An empty `@` with that exact commit as its sole parent is already aligned. Otherwise, if the workspace is clean and the move would preserve unrelated tracked, untracked and ignored files, use `(cd "$workspace_root" && jj new <verified-head-commit>)`, then verify the resulting parent and empty working change. This alignment and starting or re-arming authorized monitoring require no further approval. If target identity or push authority is uncertain, permissions are denied, there are conflicts or competing edits, or ignored or untracked files could be overwritten, preserve the workspace and report the blocker or seek the required decision. Never reset, discard, or guess. Never link this decision to an optional rewrite.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No PR created or updated this run.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip, and say `ce-babysit-pr` can start once the PR is ready. An explicit `babysit:continuous` or `babysit:checkpoint` still forces the watch — pass `watch` or `checkpoint` into the invocation so its draft boundary arms.
- **A head branch you cannot push to.** Fork PRs are eligible when head push authority is verified: babysit reads state on the **base** repo and pushes fixes to the **head** repo. If authority is unknown, report it as a blocker rather than assuming.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp/rocketclaw"
BODY_FILE=$(mktemp "$workspace_root/.tmp/rocketclaw/pr-body.XXXXXX") && cat > "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create -R "<base-owner>/<repo>" --head "<head-owner>:<bookmark>" --base "<base>" --title "<TITLE>" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr edit "<pr-url>" --title "<TITLE>" --body-file "$BODY_FILE")
```

Use the bare bookmark for `--head` on a same-repository PR. **Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the same images directory under workspace-local `.tmp/rocketclaw/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image. `gh` uploads each file and rewrites the matching reference to a GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
