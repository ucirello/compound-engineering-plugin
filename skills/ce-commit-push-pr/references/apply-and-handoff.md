# Applying the PR, reporting, and the babysit handoff

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1) — in **Stack mode**, follow Submit in `references/stack-submit.md`; report the bottom open non-draft URL and continue to handoff. Otherwise immediately re-run Context's scoped open-PR query. A match on the exact head repository, bookmark and pushed commit switches to the existing-PR path. Multiple candidates, an unexpected commit, or a failed query require resolving the uncertainty before acting. Only exit-0 `[]` permits creation. Open as a draft only when the user or project asks; report the URL.

Use the verified workspace cwd and `GIT_DIR` preamble in `references/context.md` for each repository-scoped `gh` call below. For creation explicitly select the verified base repo, base bookmark and head bookmark (with the verified fork owner for cross-repo creation). For edits use the exact PR URL.

**Existing PR** (full workflow) — if **Stack mode** is active, submit or sync remaining layers per `references/stack-submit.md`; report the bottom open non-draft URL. Otherwise report the verified PR URL. Work on the exact PR named by the caller or verified in this workflow. If an optional rewrite is proposed, preview it and ask only whether to apply that rewrite. A decline or pipeline default skips the optional rewrite and proceeds with any independently authorized factual refresh and monitoring. Never bundle rewrite approval with alignment or monitoring, or make a rewrite a prerequisite.

**Explicitly authorized LFG factual update** (full pipeline, existing PR) — record the caller's apply intent and carry the verified findings, validation results, and supporting evidence into Step 5. Decide who owns this update before returning for any monitoring skip:

- **No authorized monitor will own the refresh** (including `babysit:off`, an applicable standing opt-out, or monitoring otherwise out of scope): apply the authorized factual update here, without a preview or another yes/no. From the verified workspace root and with the scoped `GIT_DIR`, re-read the exact PR's current body and head. Verify the PR URL, head repository, bookmark, push remote and commit as in Context; verify that the supplied facts apply to that head. Update only stale facts and insert the caller's verified findings or results verbatim where supplied. Preserve evidence links, existing issue links, the title, and all unrelated user-authored content. Use `gh pr edit "$pr_url" --body-file "$BODY_FILE"` with the body file under the workspace-local `.tmp/`; skip an identical edit. If the head or body changes during preparation, re-read and reconcile before applying; stop and report an unresolved mismatch, concurrent edit, denial, or uncertain evidence instead of overwriting or claiming success. Report whether the refresh was applied, already current, or blocked before reporting the monitoring skip.
- **Authorized babysitter owns the refresh:** give it the exact PR URL, verified head repository/bookmark/remote/commit, explicit apply intent, and the findings, validation outcomes, and evidence verbatim. Hand this context to `ce-babysit-pr` when loading and following it, with the chosen mode and posture. If the outer pipeline owns that actual invocation, return the same context intact as pending for that handoff; do not report it applied or start a duplicate monitor. A blocked handoff must surface that the refresh is still pending.

`mode:pipeline` alone does not authorize this edit. The factual update does not invoke the standalone update flow, add archive files, or authorize an optional title/body rewrite.

**Description update or optional rewrite** — compare the proposed title and body to the current PR; skip an identical edit. Apply without another question when the user explicitly asked to apply the update. Otherwise ask: "New title: `<title>` (`<N>` chars). Summary leads with: `<first two sentences>`. Total body: `<L>` lines. Apply?" If declined, keep the existing title and body. Preserve issue links. A description-only request stays draft-only.

**Already-authorized babysitting** — when this run verified new facts that make the description stale, the monitoring workflow refreshes those facts directly. Re-read the current body and exact PR head first; preserve unrelated user text and all existing issue links, including concurrent additions. No preview approval, standalone description-update workflow, or expansion to an optional rewrite. Keep watch-mode, scope-expansion, and final-merge decision boundaries.

**Explainer archival** — runs only in the full workflow, when `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and a new PR or existing-PR rewrite is authorized. A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the verified workspace root. With two taught concepts, write one file per concept and select both in a single commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the RocketClaw artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only, using the JJ workspace root. Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the workspace and is neither the workspace root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Check each candidate, including paths that do not yet exist, against JJ's effective ignore rules before writing. Inspect applicable `.gitignore` files from workspace root to the containing directory and configured excludes, using ignore-pattern precedence, directory exclusions and negations. If the path is ignored or cannot be verified as eligible, print a one-line warning and skip archival without writing or force-tracking it.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and teaching content. Refresh an existing archive file only when it is from a prior run for that concept and has no unrelated edits.
3. Select only those files in `jj commit -m "$composed_message" -- <paths>` from the workspace root. Read and apply the full Go-source and repository-history composition instructions in `references/commit-and-push.md`, anchoring the history at the verified feature tip; describe the concepts archived. Verify the archive commit directly extends the intended tip without unrelated work, advance the verified feature bookmark and re-apply the **Project publishing gate** before pushing it. If the exact docs already exist unchanged in the pushed tip, keep their links without creating a commit.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Build the URL for the repo's actual host — for example `gh browse -n -b <head-branch> -- <path>` prints the link on whatever host `gh` targets, GitHub Enterprise included. Do not hardcode `github.com`, or the link 404s on GHE.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** For the output handoffs below, default to `/ce-explain <name>`. Use `$ce-explain <name>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `.rocketclaw/config.yaml` under the same JJ workspace root. Skip missing files. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. Apply an explicitly authorized LFG factual update above before returning for a monitoring opt-out. The opt-out itself is a successful monitoring skip: report the PR URL, the factual update's outcome if applicable, and that babysit was skipped. Still report any update blocker.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then load `ce-babysit-pr` through OpenCode's native skill tool and follow it; never ask yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

**Verify and align before handing off.** Read the exact PR URL in its base repo (`gh pr view` with `headRepository`, `headRepositoryOwner`, `headRefName`, `headRefOid`, state and draft status). Match the head repository to the verified push remote, the exact head branch to its local and remote bookmark, and the PR commit to the fetched remote bookmark and intended pushed commit. Confirm push authority. Inspect `jj status`, the snapped `@`, its parents, and local tracked/untracked/ignored files. An `@` at the exact verified head, or a conflict-free empty `@` whose sole parent is that head, is aligned. If the workspace is on a different clean revision, compare the current tree to the target and inspect file/directory and symlink collisions before using `(cd "$workspace_root" && jj new "$verified_head_id")`. Do so only when unrelated tracked and ignored state will be preserved; then recheck the single parent, status and PR head. Clean verified alignment and starting or re-arming authorized monitoring need no extra approval. For dirty or conflicted state, uncertain identity or alignment, denied permissions, or unknown push authority, preserve state and report the blocker through the existing decision path; never reset or guess. An explicit opt-out skips monitoring and its alignment.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. Include the structured babysitting result when this skill started it, or the monitoring skip and factual-update outcome when no monitoring starts. If the caller will start authorized babysitting, include the pending refresh context above in the return so it reaches the actual invocation.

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

## Commit message composition

Use this only for the optional archive commit, anchored at the verified feature tip. This does not govern PR title or body prose.

Read https://go.dev/wiki/CommitMessage in full and inspect several recent **full subjects and bodies**, anchored at the verified history relevant to these paths (the feature tip's existing committed history or the resolved base for new feature work):

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head_id" -n 10 -T 'description ++ "\n"')
```

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

The project's instructions and actual history control case, tense, separator, wrapping and issue syntax. If no history exists, use explicit project/user instructions and compatible Go guidance without inventing precedent. Go's package style and its `Fixes`/`For` conventions are source guidance, not a mandatory repository template. From the Go wiki:

> Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

```text
net/http: handle foo when bar

[longer description here in the body]

Fixes #12345
```

> Notably, for the subject (the first line of description):
> - the name of the package affected by the change goes before the colon
> - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
> - the verb after the colon is lowercase
> - there is no trailing period
> - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).

> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Explain what changed and why. Retain an already-known implementation unit ID when the commit belongs to that unit, using the repo's style; omit it when spanning units, uncertain, or no plan is already in hand. Preserve human contributor credit for imported work that will otherwise lose its authorship; copy exact identities from the source commits, human trailers, or patch, using the repo's credit convention. If an email is missing, credit by name, never guess. Preserve authorship and trailers of existing commits by leaving those commits intact.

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
gh pr create -R "$base_repo" --base "$base_branch" --head "$verified_pr_head" --title "$title" --body-file "$BODY_FILE"
gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE"
```

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in their workspace-local `.tmp/` directory so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "$images_dir/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
