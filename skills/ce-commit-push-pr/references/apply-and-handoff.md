# Applying the PR, reporting, and the babysit handoff

Use the absolute workspace root and repository-scoped `gh` wrapper in `context.md` for every command here.

**Description-only mode** — print the title and body and stop.

**New PR** — in stack mode, use `references/stack-submit.md`. Otherwise re-run the exact PR-presence probe in `context.md` against the base repo immediately before creating. If an exact head match appeared, switch to the existing-PR path; stop if the result is ambiguous or unknown. If no match exists, create the PR with explicit base and head. Open it as a draft only when the user or project asks for one. Verify the created PR's head against the pushed commit and report the URL.

**Existing PR** (full workflow) — if stack mode is active, follow `references/stack-submit.md`. Otherwise verify that the open PR advertises the intended pushed head; an already-pushed PR can qualify without a new push. Report its URL. If a rewrite was explicitly requested for application, proceed without a second ask. Otherwise preview any optional rewrite and ask separately whether to apply it. Pipeline mode skips that optional rewrite. A decline keeps the existing title and body and continues to any authorized handoff.

**Apply an existing-PR rewrite** — compare the proposed title and body with the freshly read PR. If identical, leave it alone. Show what changes. If apply was neither expressly requested nor already approved, ask whether to apply the proposal. Once authorized, preserve existing issue links and unrelated user-authored content, verify the expected head and body again, apply via `gh pr edit` to the explicit URL, and report that URL. Stop and re-evaluate if someone changed the body while the proposal was pending.

**Authorized babysitting maintenance** — the active babysitting workflow may directly correct stale factual claims using verified results from its run. Preserve user-authored prose outside the affected claims, issue links, and unrelated references. Refresh only what the evidence supports; no preview approval or standalone description-update call. A broader rewrite remains a separate decision and never gates monitoring.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply was confirmed (a new-PR create, or an existing-PR rewrite the user accepted). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the repo root gathered in Context, never from the CWD. With two taught concepts, write one file per concept and stage both in the single commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<workspace-root>/.rocketclaw/config.yaml` only. Unset means `docs`.
- **Validate** a set value: a workspace-relative directory whose real, symlink-resolved path stays inside the workspace and is neither its root nor under `.git/` or `.jj/`. Otherwise stop with an error naming `docs_root` and the value.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Inspect all intended `<root>/explainers/YYYY-MM-DD-<concept-slug>.md` paths, their containing directories, and ignore rules. Honor exclusions. Never overwrite existing ignored, untracked, conflicted, or unrelated files. Reuse an identical tracked document; update a prior run's clean tracked document only when ownership is verified and its prior contents are available for recovery.
2. Write the teaching content with YAML frontmatter `title`, `date`, `input_shape: concept`, and `subject`. Use exclusive creation for new paths. Verify each file is tracked with `jj file list -r @` on the exact path; if necessary try exact-path `jj file track` without `--include-ignored`. If any file is ignored or untrackable, skip the archive, removing only unchanged files exclusively created by this attempt and restoring only this attempt's verified edits. Report any retained state.
3. Read `commit-message.md` and compose a message about the archived concept documentation in repository style. Commit only the archived paths using `commit-and-push.md`, re-apply the project publishing gate, and verify the push. Reuse existing links when the content already exists on the verified pushed head.
4. Add a head-repository blob URL for each published document under `## New concepts`. Use the head repo's actual host, for example `gh browse -n --commit=<verified-head-oid> -- <path>` against the head repository.

If archival cannot be written safely before committing, report it and omit archive links. A publishing-gate failure, or denied, failed or unknown push after an archive commit, blocks application and handoff; report the retained local commit and verified remote state.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `<workspace-root>/.rocketclaw/config.yaml`. Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say in one line that babysit was skipped by standing config, and stop.

**Babysit handoff — default on; completion gate.** After a new PR, successful stack submit, or verification of an existing open pushed PR in the full workflow, the run is complete once `ce-babysit-pr` owns follow-on or an explicit skip below applies. Announce the handoff in one line, then load and follow `ce-babysit-pr` in OpenCode. Starting or re-arming authorized monitoring needs no extra confirmation. A request for the PR link, a report back, or no merge is not a skip. Keep final merge and scope-expansion decisions separate.

**Verify clean head alignment before handoff.** Re-read the PR's head repository, bookmark and full commit ID. Verify the intended local bookmark and its tracking remote URL identify the same head repository, and fetch the exact remote bookmark; its full ID must equal `headRefOid`. Establish push authority for that destination from verified current evidence (a successful push there in this run, or equivalent existing authority); read access alone is insufficient. Stop and report denied or unknown authority, conflicts, unrelated tracked or untracked changes, or ambiguous identity.

An empty `@` with the exact head as its sole parent is already aligned. If the workspace is clean but at a different revision, compare the target tree against the workspace's current tree and check the actual paths, including ignored and untracked files, symlinks and file/directory collisions. When the exact move is safe, use `jj new <verified-head-oid>` from the absolute target root without a new ask; keep other bookmarks untouched. Reconfirm the clean `@` and exact `@-` afterward. Never reset, discard, stash or guess. If excluded work remains, preserve it and report the alignment blocker through the existing safe decision path. Do not bundle optional description approval with alignment or monitoring.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No eligible open PR was verified for the full workflow.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip, and say `ce-babysit-pr` can start once the PR is ready. An explicit `babysit:continuous` or `babysit:checkpoint` still forces the watch — pass `watch` or `checkpoint` into the invocation so its draft boundary arms.
- **A head branch you cannot push to.** Report denied or unknown authority as blocked. Fork PRs are eligible when the head is verified and pushable: babysit reads state on the base repository and pushes fixes to the head repository.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp" &&
BODY_FILE=$(mktemp "$workspace_root/.tmp/pr-body.XXXXXX") &&
cat > "$BODY_FILE" <<'PR_BODY_END'
<the composed body markdown goes here, verbatim>
PR_BODY_END
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr create -R "$base_repo" --base "$base" --head "$head" --title "$title" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE")
```

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory beneath the workspace's `.tmp/`, so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
