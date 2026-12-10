# Applying the PR, reporting, and the babysit handoff

Run each JJ and scoped `gh` command from the verified absolute workspace root using the preamble in `references/context.md`.

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1, resolve branch and PR state) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` instead of `gh pr create`; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, **always** re-run `gh pr list --head <branch> --state open --json number,url,isDraft,headRefName,headRepository,headRepositoryOwner` (branch name only; target the base repo on a fork, per Context). This catches a PR that appeared since Step 1, or one the Step 1 check missed because it came back **unknown**, so you do not open a duplicate. If the list now shows a PR whose `headRepository`, `headRepositoryOwner`, and `headRefName` match the verified head, switch to the existing-PR path. When several forks share the bookmark name, require a unique head-repository match as in Step 1; stop if the result is ambiguous. If this re-check itself exits non-zero, resolve `gh auth status` or connectivity before creating; do not assume no PR exists. Otherwise apply per "Applying via gh" below using `gh pr create`. Open it as a draft only when the user or the project asks for one; verification this run could not do belongs in the body, not in draft status. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so the remaining stack layers submit or sync (shipping from the middle of a stack is normal); then report the bottom open non-draft PR URL and continue to the babysit handoff with the posture derived below. Otherwise the new commits are already on the PR from Step 3 (commit and push). Report the PR URL. If the user explicitly asked to apply a rewrite, compose it and apply it without another confirmation. Otherwise, an optional interactive rewrite requires approval: show a draft or summarize its proposed title and opening, then ask whether to apply that proposal. If declined, unavailable, or suppressed in pipeline mode, retain the current description and continue to any otherwise authorized babysit handoff. Do not bundle rewrite approval with workspace alignment or monitoring.

**Description update mode** uses the exact existing PR URL. If the user explicitly requested an edit, compare and apply via `gh pr edit` without asking again. A draft-only request only returns the draft. Skip the edit when the proposed title and body are identical. Factual refreshes during already-authorized babysitting are owned by `ce-babysit-pr`: apply verified results of that run without a standalone preview/approval prompt, preserving unrelated user-authored content and issue links.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply is authorized (a new-PR create or an approved or explicitly requested rewrite). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the repo root gathered in Context, never from the CWD. With two taught concepts, write one file per concept and commit only those files in one change. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Verify each exact destination is contained within the resolved root. Before writing, check current ignore rules for all planned paths, including paths not yet created: evaluate the workspace's effective JJ ignore sources in precedence order (configured global excludes, repository excludes, and applicable root and nested `.gitignore` rules, including excluded parent directories and negation). If any path is ignored, warn and skip the entire archive before writing. If the ignore status cannot be established safely, report that and skip archival. Never force-track ignored files.
2. Write each file with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. Replace an existing file only if it is the matching archive from a prior run and has no unrelated modifications. Check that JJ sees the intended paths; use `jj file track` with exact paths only if ordinary auto-tracking has not included them. Refuse if either destination remains untracked.
3. Read and apply **Change descriptions** in `references/commit-and-push.md`, using the verified pushed tip as the history anchor and describing which concepts the archival change documents. Verify `@` is a working child of that exact tip and contains no changes to those paths other than the intended explainer edits. Commit only the explainer paths using `jj commit -m "<message composed from the standards above>" -- <explainer-filesets>`. Verify the result, apply the **Project publishing gate**, and advance and push only the verified feature bookmark as in Step 3. If the files are already committed and present on the pushed head, keep the links without another commit.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Build the URL for the repo's actual host — for example `gh browse -n -b <head-branch> -- <path>` prints the link on whatever host `gh` targets, GitHub Enterprise included. Do not hardcode `github.com`, or the link 404s on GHE.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say in one line that babysit was skipped by standing config, and stop.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then invoke the skill through the host's normal skill-invocation mechanism; never ask yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack and the final merge decision is satisfied.

Before an authorized handoff, read back the PR by exact URL and verify `headRepository`, `headRepositoryOwner`, `headRefName`, and `headRefOid`. Match the head repository to the configured push remote, fetch the exact bookmark, and require that the remote bookmark and intended local bookmark agree with that OID. Verify push authority and inspect the fresh working snapshot for conflicts and unrelated edits. An empty `@` directly above that OID, or `@` exactly at it, is already aligned. Otherwise, require an empty working change with no description or needed local state that would be left behind and compare the current tree to the target for ignored or untracked path collisions, including parent directories. If safe, align with `jj new <verified-head-oid>` from the workspace root and verify the resulting empty `@` and single parent. Clean verified alignment and starting or re-arming authorized monitoring need no extra approval. Dirty or conflicted state, a collision, an ambiguous target, denied permissions, or unknown push authority blocks this handoff: preserve the workspace and report the blocker through the existing decision path. Never reset or discard edits. Apply standing opt-outs and the watch-mode boundaries below before alignment.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, `gh pr checks --watch`, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

A `babysit:` token on this invocation decides this run whatever the config says — `off` skips, `continuous` and `checkpoint` force that mode and run even under a standing opt-out. With no such token, the resolved `auto_babysit` above decides.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only or description-update mode.
- No PR created or updated this run (an accepted push to an existing PR counts; declining the description rewrite does not undo that update).
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: announce the skip, and say `ce-babysit-pr` can start once the PR is ready. An explicit `babysit:continuous` or `babysit:checkpoint` still forces the watch — pass `watch` or `checkpoint` into the invocation so its draft boundary arms.
- **A head branch you cannot push to.** **Fork PRs are drivable — not a hard-off** when you can push the head (common for a branch this skill just pushed): babysit reads state on the **base** repo and pushes fixes to the **head** repo. Hard-off only when the head is not pushable.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp"
BODY_FILE=$(mktemp "$workspace_root/.tmp/pr-body.XXXXXX") && cat > "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

Pass the title verbatim as a single argument. Set `pr_head` to the verified bookmark name, or `<head-owner>:<head-bookmark>` for a fork; this owner prefix belongs on `pr create --head`, never on `pr list --head`. Add `--draft` only when the current user or project asks for a draft.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create -R "$base_repo" --base "$base_bookmark" --head "$pr_head" --title "$title" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE")
```

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the run-owned images directory under the workspace’s `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So whatever the exit status, do not run `gh pr create` a second time. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again without the images that failed. Either way, report which images did not upload.
