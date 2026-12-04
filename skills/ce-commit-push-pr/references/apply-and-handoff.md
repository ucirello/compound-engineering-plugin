# Applying the PR, reporting, and the babysit handoff

Use the target absolute workspace root and scoped `GIT_DIR` from `context.md` for every repository-scoped `gh` call here.

**Description-only mode** — print the draft title and body. It does not edit the PR or start monitoring.

**New PR** (full workflow) — in **Stack mode**, follow the Submit section of `references/stack-submit.md`, then report the bottom open non-draft PR URL and continue to the handoff. Otherwise, immediately before creating, re-verify the published bookmark and rerun the PR-presence probe in Context. A unique matching PR takes the existing-PR path; only exit 0 with `[]` allows creation. On an ambiguous match or non-zero exit, resolve the head identity or auth/connectivity first. Create per "Applying via gh" below with explicit base repository, base branch and published head branch. Open a draft only when the user or project asks; missing verification belongs in the body. Report the URL.

**Existing PR** (full workflow) — in **Stack mode**, still submit or sync remaining layers, then report the bottom open non-draft PR URL and continue to the handoff. Otherwise, report the PR URL after the push. Apply an explicit request to update the description without asking again. For an optional rewrite, present the proposed title and a concise body preview and ask only whether to apply that rewrite. If declined, unanswered when monitoring is due, or skipped in pipeline mode, keep the current description and continue to any otherwise-authorized monitoring. Neither permission to align the workspace nor starting monitoring belongs in the rewrite question.

**Applying a description update** — compare the proposed title and body with the verified current PR. If identical, no edit is needed. Preserve existing issue links and unrelated user-authored content. If there is a change and no explicit apply request, obtain approval for the optional rewrite before editing. A suitable preview is: "New title: `<title>` (`<N>` chars). Summary leads with: `<first two sentences>`. Total body: `<L>` lines. Apply?" On approval, edit the exact PR URL and report it. Already-authorized babysitting owns factual refreshes based on this run's verified results. It applies those within its mode and permission boundaries without routing through this preview or asking again.

**Before any edit**, re-read the exact PR. If its head or body changed after composition, refresh the candidate from the new state rather than overwriting concurrently edited content. If that materially changes an optional rewrite the user approved, preview the changed proposal. The existing approval for an explicit apply or authorized maintenance covers the same requested scope.

**Explainer archival** — runs only in the full workflow when `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and publication of that body is authorized (new PR or approved/explicitly requested rewrite). A declined rewrite skips archival entirely. Resolve every path from the absolute workspace root gathered in Context. Write one file per concept and include the files together in one commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the RocketClaw artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the workspace and is neither the root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Before writing, check each intended `<root>/explainers/YYYY-MM-DD-<concept-slug>.md` against applicable working-copy ignore rules, including parent directories, nested `.gitignore` patterns and applicable configured excludes. Use a local matcher with ignore semantics or read and evaluate the relevant rules in order; do not make an ignored file as a probe. If any destination is ignored, excluded, has unrelated edits, or cannot be verified safe, warn and skip archival entirely.
2. Verify the archive change will be a child of the exact pushed feature tip, with no unrelated unpublished ancestors. Write each file with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and teaching content. Update a prior-run file only if it has no unrelated edits. Verify that JJ tracks the intended paths; if auto-tracking is restricted, use `jj file track -- <paths>` without overriding ignore rules. If the verified pushed tree already contains the same files, keep the links without making an empty commit.
3. For a new archival commit, use **Compose each description at runtime** in `references/commit-and-push.md`: read the full Go guide and its source excerpts and compare actual recent subjects and bodies anchored on the verified feature tip. Compose a locally styled message describing the concepts archived. Commit the exact explainer paths with `jj commit -m "<message composed from the standards above>" -- <explainer-paths>`. Re-apply the **Project publishing gate** and the verified bookmark move and push checks to the resulting commit state.
4. Add a head-branch blob URL per doc to `## New concepts`. Use the verified head repository and its actual host; for example, scoped `gh browse -R <head-repo> -n -b <head-branch> -- <path>` prints the URL. After archival publishes, re-verify PR presence and hand off the new exact head.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The standing setting disables babysitting only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. Apply the invocation override below before acting on the standing setting. A handoff the user opted out of is a **successful terminal for this run** — report the PR URL and the opt-out.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then invoke the skill through the host's normal skill-invocation mechanism; never ask yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

After resolving the skip rules below, read the exact PR URL again and verify the head repository, branch/bookmark, mapped push remote, and full `headRefOid` against the exact pushed or fetched remote tip. Verify push authority separately. In the designated workspace, `@` exactly at the verified head or an empty `@` with that head as its sole parent is already aligned. For an otherwise clean, verified workspace that needs alignment, the authorized workflow can run `(cd "$workspace_root" && jj new <verified-pr-head-id>)` and verify the new parent, without asking again. First check whether the incoming tree would touch ignored, untracked, or otherwise unrelated work; preserve it. Never realign dirty/conflicted state, guess a head, or bypass denied permissions or watch-only boundaries. If the target/authority is uncertain or a required alignment is unsafe, report the blocker through the existing safe decision path. Pass the explicit PR URL and verified head identity to `ce-babysit-pr`; it starts or re-arms authorized monitoring without a second approval.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No PR created, stack submitted, or new commits pushed to an existing PR this run. An unchanged description does not cancel a handoff after publication.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip, and say `ce-babysit-pr` can start once the PR is ready. An explicit `babysit:continuous` or `babysit:checkpoint` still forces the watch — pass `watch` or `checkpoint` into the invocation so its draft boundary arms.
- **A head branch you cannot push to.** **Fork PRs are drivable — not a hard-off** when you can push the head (common for a branch this skill just pushed): babysit reads state on the **base** repo and pushes fixes to the **head** repo. Hard-off only when the head is not pushable.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp" || exit
BODY_FILE=$(mktemp "$workspace_root/.tmp/pr-body.XXXXXX") || exit
cat > "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
(cd "$workspace_root" && GIT_DIR="$(jj git root)" && export GIT_DIR && gh pr create -R "<base-repo>" --base "<base-branch>" --head "<verified-head>" --title "<TITLE>" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR="$(jj git root)" && export GIT_DIR && gh pr edit "<pr-url>" --title "<TITLE>" --body-file "$BODY_FILE")
```

Use the branch alone for a same-repository `--head`; use the verified `owner:branch` for a fork when supported. If the CLI cannot address the verified fork, report the blocker rather than falling back to a different head. Keep scratch under local `.tmp/` (if there is no workspace, use local `.tmp/` in the task directory); a scratch error does not authorize an OS-global fallback.

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the run-owned images directory under local `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So whatever the exit status, do not run `gh pr create` a second time. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again without the images that failed. Either way, report which images did not upload.
