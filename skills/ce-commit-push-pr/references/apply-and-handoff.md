# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body and stop. An explicit subsequent request to apply enters description-update mode.

**New PR** (full workflow) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` instead of `gh pr create`; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise immediately before creating, re-run Context's scoped PR list against the base repository with the verified head bookmark name alone. An exact repository/bookmark match takes the existing-PR path; exit-0 `[]` allows creation. Stop on a failed query or ambiguous identity. Re-verify the published head, base, and any fork selector before applying via `gh pr create`. Open as a draft only when the user or project asks; put unavailable verification in the body. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so the remaining stack layers submit or sync (shipping from the middle of a stack is normal); then report the bottom open non-draft PR URL and continue to the babysit handoff with the posture derived below. Otherwise the new commits are already on the PR from Step 3. Report the URL. In an interactive run, if considering an optional rewrite, show a preview and ask only whether to apply that rewrite. In pipeline mode skip optional rewrites.

**Description update or optional rewrite** — first compare the proposed title and body with the existing PR. If identical, keep them and do not call `gh pr edit`. For an optional rewrite, preview the new title and length, opening summary, and body line count; apply only with approval. If declined, keep the existing content and continue any otherwise authorized handoff without asking again. For an explicit request to apply, run the same comparison and apply a material change without another approval. If evidence capture was deferred pending approval, follow the visual evidence reference now. Use the explicit PR URL and report it.

**Authorized PR babysitting** — factual refresh is part of the watch. The watcher reads the current PR, verifies its exact head and the results of this run, and updates only stale facts while preserving unrelated user-authored content and existing issue links. Apply to that explicit PR without another yes/no or preview-approval question. This does not invoke the standalone description-update flow, start a second watch, or authorize an optional rewrite.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and apply is authorized (a new-PR create or an authorized rewrite). A declined rewrite skips archival. With two taught concepts, write one file per concept and commit both in the single scoped change. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the workspace and is neither the workspace root nor under `.git/` or `.jj/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Evaluate the applicable ignore rules for the exact proposed path before writing, including inherited `.gitignore` files and configured excludes. If ignored or if the result cannot be established, warn and skip archival without writing. Never force-track an ignored file.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. **Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.** Follow **Compose each change description** in `commit-and-push.md`: read the full Go guide and compare several subjects and bodies from the verified feature history before composing. Describe the concepts taught by these exact files, in the observed repository syntax. Commit only the named explainer files using that reference's path-scoped JJ recipe. Re-apply the **Project publishing gate** and advance/push only the verified feature bookmark. If the files are already in the pushed head with identical content, keep the links without another commit.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Build the URL for the repo's actual host — for example `gh browse -n -b <head-branch> -- <path>` prints the link on whatever host `gh` targets, GitHub Enterprise included. Do not hardcode `github.com`, or the link 404s on GHE.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** Render `/ce-explain <name>` as inline code.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say in one line that babysit was skipped by standing config, and stop.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Announce the handoff and load `ce-babysit-pr` through OpenCode's native skill tool. Pass the exact PR URL and head identity. A declined rewrite keeps the existing description and does not block the handoff. A request for the link, a report back, or no merge is not a skip. Preserve final-merge and scope-expansion decisions.

**Verify alignment before starting the watch.** Re-read the PR head repository, bookmark, and OID, match the authorized push remote, and fetch and verify the exact head. Check JJ status and filesystem-only changes, including ignored and untracked content. A clean empty `@` directly above that single exact parent is already aligned. If a clean workspace needs alignment, follow `ce-babysit-pr`'s exact-head procedure and re-verify alignment; no second approval is needed to align or start/re-arm authorized monitoring. Dirty or conflicted state, unrelated work that would be touched, an uncertain target, denied permissions, or unknown push authority blocks handoff. Report the blocker; do not discard files, reset, force, guess, or bypass permissions.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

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

```bash
mkdir -p "$workspace_root/.tmp" &&
BODY_FILE=$(mktemp "$workspace_root/.tmp/ce-pr-body.XXXXXX") && cat >> "$BODY_FILE" <<'__CE_PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__CE_PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr create --repo "<base-repo>" --base "<base>" --head "<verified-head-selector>" --title "<TITLE>" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr edit "<pr-url>" --title "<TITLE>" --body-file "$BODY_FILE")
```

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/ce-pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
