# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md`, then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, **always** repeat the Context PR list query against the base repo. Compare the head repository, owner, bookmark and OID to the verified published head. If a matching PR appeared, switch to the existing-PR path; stop if the match is ambiguous, its head changed, or the query failed. Otherwise apply per "Applying via gh" below using `gh pr create`. Open it as a draft only when the user or the project asks for one; record unfinished verification in the body. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, follow `references/stack-submit.md`. Otherwise the new commits are already on the PR from Step 3 (commit and push). Report the PR URL. If a rewrite was explicitly requested, compose and apply it. If offering an optional rewrite, show the proposed title and summary and ask only whether to apply that rewrite. Pipeline mode skips optional rewrites.

- **No** — skip the description rewrite and continue to the babysit handoff rule below.
- **Yes** — apply the approved rewrite and continue to the babysit handoff.

**Description update or approved rewrite** — compare against the existing title and body, preserve unrelated user-authored content and existing issue links, and skip a no-op. Otherwise apply via `gh pr edit` and report the URL. An explicit apply request or approval of the proposed rewrite does not need a second question. Authorized babysitting instead refreshes stale facts with verified results in place, without a rewrite preview or approval.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and apply is authorized (a new PR or an explicitly requested or approved rewrite). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the workspace root gathered in Context. With two taught concepts, write one file per concept and commit both in one change. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. For each untracked candidate (including absent paths), evaluate the workspace's ignore rules before writing: applicable global excludes, repository `info/exclude`, and ancestor `.gitignore` files, honoring precedence, negation, and ignored parents. Use local ignore evaluation; do not force-track ignored files. If any candidate is ignored or ignore status cannot be resolved, warn and skip archival without writing.
2. Write each file with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. Update a file this run owns from a prior attempt only if it has no unrelated edits. If the workspace is not based directly on the published feature tip, stop archival rather than including other work.
3. Commit only the explainer files with the composition and path-scoped commit procedure in `commit-and-push.md`, anchored at the verified pushed feature tip. Re-apply the **Project publishing gate**, then advance and push only the intended bookmark. If an identical doc already exists at the published tip, keep its link without creating an empty commit.
4. Add a blob URL for each doc into the `## New concepts` section before applying. Use the verified head repository's HTTPS URL plus `/blob/<pushed-oid>/<URL-encoded-path>`. This links the exact version and works on GitHub Enterprise.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** Use `/ce-explain <name>` as an inline invocation.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Without a `babysit:` override, babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a successful terminal for this run: report the PR URL and the reason monitoring was skipped, and preserve any typed needs-human residual.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then invoke the skill through the host's normal skill-invocation mechanism; never ask yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

Pass the exact verified PR URL and head repository, bookmark, remote and commit to `ce-babysit-pr`. Where the handoff requires alignment, `ce-babysit-pr` may align a clean workspace to that exact head and start or re-arm authorized monitoring without another approval. An empty `@` directly above the head is already aligned. Preserve unrelated tracked and ignored work; stop and report dirty/conflicted state, potential collisions, ambiguous targets, denied permissions or unknown push authority. Never bypass watch boundaries, opt-outs, final-merge approval or a genuine needs-human decision. An optional rewrite is never part of the alignment or monitoring decision.

After a stack submit, hand off the verified bottom open non-draft PR, the verified remote stack number, and the full list of member PR URLs in bottom-to-top order from the post-submit readback. `ce-babysit-pr` uses the number and URLs to verify remote stack membership and order before acting. Pass `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Apply the same authorization and opt-out rules below. Report the ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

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
- **A head branch you cannot push to.** Fork PRs qualify when push authority is verified: babysit reads state on the **base** repo and pushes fixes to the **head** repo. Report an unpushable or unverified head rather than assuming authority.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp" &&
BODY_FILE=$(mktemp "$workspace_root/.tmp/pr-body.XXXXXX") && cat >> "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
GIT_DIR=$(jj git root) gh pr create -R "$base_repo" --base "$base_branch" --head "$create_head" --title "$title" --body-file "$BODY_FILE"
GIT_DIR=$(jj git root) gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE"
```

Run these commands from the absolute workspace root. `$create_head` is the verified branch name for a same-repo PR and `owner:branch` for fork creation (the `gh pr list --head` probe still takes only the name).

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' workspace-local `.tmp/` directory so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
