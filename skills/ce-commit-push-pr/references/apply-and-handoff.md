# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1, resolve branch and PR state) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` instead of `gh pr create`; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, **always** re-run `gh pr list --head <branch> --state open --json number,url,isDraft,headRefName,headRepositoryOwner` (branch name only; target the base repo on a fork, per Context). This catches a PR that appeared since Step 1, or one the Step 1 check missed because it came back **unknown**, so you do not open a duplicate. If the list now shows a PR whose `headRepositoryOwner` and `headRefName` match the current head, switch to the existing-PR path. When several forks match, pick by head owner as in Step 1 rather than assuming index 0. If this re-check itself exits non-zero, resolve `gh auth status` or connectivity before creating; do not assume no PR exists. Otherwise apply per "Applying via gh" below using `gh pr create`. Open it as a draft only when the user or the project asks for one; verification this run could not do belongs in the body, not in draft status. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` so the remaining layers submit or sync. Report the bottom open non-draft PR URL and continue to handoff with the posture below. Otherwise report the PR URL after Step 3 verifies whether a push was needed. If the invocation asks to apply a factual update, apply it under the scope rule below and continue to handoff. Otherwise offer the optional rewrite in interactive mode.

- **No** — skip the description rewrite and continue to the babysit handoff rule below.
- **Yes** — run Step 4 (compose the PR title and body) if not already done, then preview and apply (see below).

**Apply scope and approval.** An explicit request to apply factual maintenance authorizes the smallest verified correction (for example a stale test result, link, or factual statement). Preserve unrelated content and apply without an extra approval prompt. An optional rewrite of an existing title or body still requires approval of the proposed title and body before applying; pipeline mode skips optional rewrites. For an explicitly requested description update in pipeline mode, the request supplies apply intent within its stated scope. Re-read current content and PR identity immediately before the edit; if the body or head changed, recompute and re-check scope or stop. No difference means no edit. Declining an optional rewrite or its preview skips only that rewrite and archival; continue to eligible monitoring.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply was confirmed (a new-PR create, or an existing-PR rewrite the user accepted). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the repo root gathered in Context, never from the CWD. With two taught concepts, write one file per concept and stage both in the single commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = verified `jj root`). Do not read it from `config.local.yaml`. Unset means `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the workspace and is neither the workspace root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Inspect the destination and applicable ignore rules (ancestor `.gitignore` files, colocated `info/exclude`, and configured global excludes) before writing. If ignored or the ignore decision is uncertain, warn and skip archival without writing. Never force tracking. Treat existing unrelated or dirty destinations as collisions.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. Read `references/message-composition.md` and compose from the verified feature history. Commit only the explainer paths using the exact-fileset procedure in `references/commit-and-push.md`. Re-apply its **Project publishing gate** to the resulting exact tip, then push only the verified feature bookmark. If files already match at the published tip, keep their links without another commit.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Build the URL for the repo's actual host — for example `gh browse -n -b <head-branch> -- <path>` prints the link on whatever host `gh` targets, GitHub Enterprise included. Do not hardcode `github.com`, or the link 404s on GHE.

If archival fails, warn and omit unverified links. Continue only when the previously verified published state and workspace safety can still be established; otherwise report the partial state and stop. Do not silently discard local work.

**User-runnable invocation rendering.** Use `/ce-explain <name>` in OpenCode, as one inline invocation.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two workspace files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` from the verified `jj root`. Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say in one line that babysit was skipped by standing config, and stop.

**Babysit handoff — default on; completion gate.** Check the skips below before changing workspace state. For a newly created PR, a successful stack submit, or an existing open PR in a full workflow (including an unchanged PR), verify the live PR head repository, branch and OID using scoped `gh pr view`. Confirm the fetched head bookmark and intended local feature bookmark resolve to that exact OID. Run `jj status` with snapshotting enabled. The workspace must be conflict-free with `@` empty directly above the single head parent; that state is already aligned and needs no move. If `@` is the exact published commit with no additional edits, or the verified task workspace is clean elsewhere, align with `jj new <head-id>` only when it leaves all existing bookmarks and work intact. Inspect for ignored path collisions before switching, and re-run the exact-head and clean-workspace checks afterward. Dirty work, conflicts, a mismatch that cannot be safely resolved, uncertainty, or denied permissions stop the handoff with the concrete blocker.

After successful verification, announce automatic handoff and load `ce-babysit-pr` through OpenCode's skill mechanism with the explicit PR URL and workspace. Neither clean exact-head alignment nor eligible monitoring needs an extra approval. A request for the link, a report back, or no merge is not a skip.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- Description-only or description-update mode.
- A non-GitHub host.
- A **draft-only** outcome. Report the draft and preserve its status; do not mark it ready or start the normal monitoring handoff.
- **A head branch you cannot push to.** **Fork PRs are drivable — not a hard-off** when you can push the head (common for a branch this skill just pushed): babysit reads state on the **base** repo and pushes fixes to the **head** repo. Hard-off only when the head is not pushable.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

Write the composed body verbatim to a unique file in ignored local `.tmp/rocketclaw/` scratch. Pass the title as one literal argument. Run the commands from the verified workspace with `GIT_DIR` set as in Context.

```bash
gh pr create -R <base-repo> --base <base> --head <verified-head-branch> --title <title> --body-file <body-file>
gh pr edit <pr-url> -R <base-repo> --title <title> --body-file <body-file>
```

For forks use the verified `owner:branch` head form on **create** only. Add `--draft` where explicitly required. For body-only factual edits omit `--title`. For screenshots, put the body file in the ignored images directory and add one `--attach "<images-dir>/<name>.png#<alt text>"` per image.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So whatever the exit status, do not run `gh pr create` a second time. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again without the images that failed. Either way, report which images did not upload.
