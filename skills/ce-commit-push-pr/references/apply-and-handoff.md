# Applying the PR, reporting, and the babysit handoff

Use the absolute workspace cwd and `GIT_DIR=$(jj git root)` setup in `context.md` for all repository-scoped `gh` calls below.

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1) — if **Stack mode** is active, follow the Submit section of `references/stack-submit.md` instead of `gh pr create`; then report the bottom open non-draft PR URL and continue to the babysit handoff. Otherwise, immediately before creating, rerun the explicit base-repo `gh pr list` query from Context with the branch name only. If an exact head repository, owner and branch match appears, switch to the existing-PR path. Stop on ambiguity; never take index 0. If the recheck exits non-zero, resolve auth or connectivity before creating. With verified absence, apply per "Applying via gh" below. Open it as a draft only when the user or project asks for one; verification this run could not do belongs in the body. Report the URL.

**Existing PR** (full workflow, found in Step 1) — if **Stack mode** is active, still follow the Submit section of `references/stack-submit.md` so the remaining stack layers submit or sync; then report the bottom open non-draft PR URL and continue to the babysit handoff with the posture derived below. Otherwise the new commits are already on the PR from Step 3. Report the PR URL. A rewrite is optional; if the user has not explicitly requested one, present the proposed change and ask before applying it. Pipeline mode defaults to keeping the current description.

- **No** — skip the description rewrite and continue to the babysit handoff rule below.
- **Yes** — apply the approved proposal (see below). Do not ask a second time.

**Description update mode, or existing-PR rewrite authorized** — compare the proposed title and body with the live PR first. If identical, keep them without an edit. For an optional rewrite, the approval preview includes the new title, opening sentences and body line count. If declined, keep the current body and proceed to any otherwise authorized handoff; never bundle approval for the rewrite with alignment or monitoring. If explicitly requested or approved, apply via `gh pr edit` and report the URL.

**Authorized babysitting maintenance** — the running `ce-babysit-pr` owns factual updates for verified results of its run. It applies those updates directly, preserving unrelated user-authored content and existing issue links. Do not route those updates through the optional rewrite or standalone description-update approval path.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply was authorized (a new-PR create, or an existing-PR rewrite the user requested or accepted). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the workspace root gathered in Context. With two taught concepts, write one file per concept and include both in the single path-scoped commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = absolute `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.git/`, `.jj/` or the local `.tmp/` tree. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Using a local gitignore-compatible matcher, evaluate each proposed pathname before writing, even if it doesn't exist yet. Match the target workspace's effective JJ ignore rules (ancestor `.gitignore` files with precedence, negation and excluded parents; repository excludes and configured global ignore rules as applicable). Already tracked paths are not excluded by ignore rules. If any target is ignored or its status cannot be resolved reliably, print a one-line warning and skip archival entirely, writing nothing. Never force-track it.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. Verify the work is on the exact feature tip and the only paths selected are the explainer files. Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Read and follow **Message standards for every commit** and the path-scoped `jj commit` procedure in `commit-and-push.md`; the message explains which concept(s) the archive teaches and why that material belongs in the repository. Re-apply the **Project publishing gate** to the resulting exact tip, then advance only the intended bookmark and push it as described there. If all files are already committed at the feature tip from a prior run, keep the links and continue without a new commit.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Target the verified **head** repository and host, including a fork. For example `gh browse --repo <head-repo> -n -b <head-branch> -- <path>` prints the link on the actual host, GitHub Enterprise included. Do not hardcode `github.com`.

If the doc write, commit, or push fails, warn and continue to PR creation without the link. Never leave the flow stopped between the commit and the PR.

**User-runnable invocation rendering.** For OpenCode, render the invocation as `/ce-explain <name>` in inline code.

**Concept trailer** — when a body applied by this run contains a `## New concepts` section, print one line after the PR URL in every mode: `New concepts: <name>[, <name>]`. In interactive full-workflow runs follow it with one line per taught concept telling the user to invoke `ce-explain <name>` using the rendering rule above. Print no trailer when this run applied no body — including a rewrite that was declined or that pipeline mode defaulted to no — or when no PR exists.

**Resolve the standing opt-out before applying the handoff rule below.** Read `auto_babysit` by the rule here, at the handoff. A config read from an earlier step does not carry over: a run that reaches the handoff without having read the key hands off against the user's standing choice, and a compacted run is the ordinary way that happens.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = absolute `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say in one line that babysit was skipped by standing config, and stop.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then load `ce-babysit-pr` in OpenCode. A request for the PR link, a report back, or no merge is not a skip. Stack landing requires explicit land intent and the final merge approval in the babysit skill.

Verify the exact pushed PR head repository, remote, bookmark and commit. An empty `@` directly above that head is already aligned. If the workspace is clean and conflict-free but elsewhere, aligning to the verified head and starting or re-arming authorized monitoring need no additional approval. Before `jj new <verified-head-oid>`, verify that neither the switch nor any path transition would overwrite ignored or unsnapshotted files. If dirty, conflicted, ambiguous, denied, or push authority is unknown, preserve the work and report the blocker through the needs-human path. Do not reset, guess, or discard files.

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

The body **must** be written to a temp file under the target workspace's `.tmp/` and passed via `--body-file <path>`. Outside a repository use local `.tmp/` for drafts. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
mkdir -p "$workspace_root/.tmp/rocketclaw" &&
BODY_FILE=$(mktemp "$workspace_root/.tmp/rocketclaw/pr-body.XXXXXX") && cat > "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
# Set <head-selector> to the verified branch, or <fork-owner>:<branch> for a fork.
gh pr create -R <base-repo> --head <head-selector> --base <base-branch> --title "<TITLE>" --body-file "$BODY_FILE"
gh pr edit "<pr-url>" --title "<TITLE>" --body-file "$BODY_FILE"
```

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory under workspace-local `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

**When the host's own PR tool creates or edits the PR.** Some hosts tell you to use their own PR tool instead of `gh`. Use that tool to create or edit the PR as they say. Such a tool usually cannot upload files, so upload the images with `gh` right after it applies the body. Write the body file in the images' directory as above, then run `gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with one `--attach` per image. Use `gh` here even though the host prefers its own tool, because that tool cannot do the upload. This applies to the image upload only; every other PR action still goes through the host's tool. Skip the upload only when the user or the host's instructions explicitly forbid `gh`, and report that reason. Never report that screenshots are unsupported just because the host's tool does not accept files.

**Verify the upload.** Whichever tool applied the body, and whatever its exit status, the run is not done with screenshots until every image reference in the published body is either a GitHub URL or removed and reported. A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So do not create the PR a second time with either tool. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again, with the same tool, without the images that failed. Either way, report which images did not upload.
