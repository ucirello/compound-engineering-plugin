# Applying the PR, reporting, and the babysit handoff

Run each repository-scoped `gh` command below using the verified `GIT_DIR=$(jj git root)` context from `references/context.md` and each JJ command from the target workspace's absolute root.

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**New PR** (full workflow, no existing PR from Step 1) — if **Stack mode** is active, follow Submit in `references/stack-submit.md`, then report the bottom open non-draft PR URL and continue to handoff. Otherwise, immediately before creating, re-verify the pushed head and repeat the exact Step 1 open-PR query from Context, even if Step 1 reported none or unknown. If a unique match exists, use the existing-PR path. If the check is ambiguous or fails, resolve it before creating. Once the check establishes absence, apply per "Applying via gh" below. Open it as a draft only when the user or the project asks for one; verification this run could not do belongs in the body. Report the URL.

**Existing PR** (full workflow) — if **Stack mode** is active, follow Submit in `references/stack-submit.md`, then continue to the babysit handoff with the derived posture. Otherwise any new commits are already on the PR from Step 3. Report the PR URL. If the invocation explicitly requested applying a rewrite, follow the apply path below. Otherwise an optional rewrite is an independent interactive decision; in pipeline mode, skip it.

- For an optional interactive rewrite, show the proposed title and a short preview, then ask only whether to apply that rewrite.
- If declined, keep the current description and continue any otherwise authorized alignment and monitoring. Never bundle those actions into the rewrite question or make the rewrite a handoff prerequisite.

**Authorized description update** — Compare with the current title and body, and skip identical updates. When the user explicitly asks to apply an update or approves the optional rewrite, apply per "Applying via gh" below and report the URL. Recheck the exact PR and its latest body before editing; do not overwrite edits made after the preview. A draft-only request prints the result and stops. If an optional preview is declined, focus text from the user can trigger another draft without applying it.

**Factual refresh during authorized babysitting** — This is part of the active babysit run. Work from the current body on the verified PR and update only facts made stale by this run, using verified results for that head. Preserve unrelated user-authored text and existing issue links. Use a body-only `gh pr edit <pr-url> --body-file <path>` when there is a verified change. If the head or body changed since reading it, re-read and re-evaluate; skip the edit if the target or factual update is uncertain. Do not route through the standalone rewrite preview, re-ask for permission, archive an explainer, or launch another watcher. The active babysit run retains monitoring ownership.

**Explainer archival** — runs only in the full workflow, when `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply is authorized (new PR creation, explicit rewrite intent, or accepted optional rewrite). A declined rewrite skips archival entirely. Resolve every path from the absolute workspace root gathered in Context. With two taught concepts, write one file per concept and commit both together. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. For each prospective untracked path, check the workspace's [effective ignore rules](https://docs.jj-vcs.dev/latest/working-copy/#ignored-files) before writing, including ancestor `.gitignore` files and configured or backend excludes; evaluate rules with their ordering, negations, and parent-directory exclusions. If a path is ignored or tracking eligibility cannot be verified, warn and skip archival entirely without writing or forcing tracking. Make sure archival paths do not overlap unrelated working-copy changes or `exclude:<paths>`.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. Overwrite a file from a prior archival run only if it has no unrelated edits.
3. Read and apply **Compose every change description** in `references/commit-and-push.md`, including the full Go guide and relevant recent JJ subjects and bodies. Describe the concepts archived and why the explainers are useful. Use the explicit-path `jj commit` flow there with only the explainer paths, and advance only the verified publishing bookmark. If the files are unchanged and already in the verified push tip, keep their links. Otherwise re-apply the **Project publishing gate** to the resulting commit and push that exact bookmark as in Step 3. Keep any unrelated changes out of the commit.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. For example, `gh browse -R <head-repo> -n -b <head-branch> -- <path>` targets the repo's actual host, GitHub Enterprise included. Do not hardcode `github.com`.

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

With no `babysit:` token, babysit is off only when the winning active value is exactly `false`; a missing key or any other value leaves the default **on**. Resolve this and the eligibility rules below before aligning or starting anything. A user opt-out is a **successful terminal for this run**: report the PR URL and say monitoring was skipped by request or standing config.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Reporting the PR URL alone is not success. Announce the automatic handoff in one non-blocking line, then load `ce-babysit-pr` with OpenCode's native skill tool and follow it with the verified PR identity; never ask yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

Before starting or re-arming, verify the PR URL, head repository, bookmark, corresponding push remote, and full pushed commit ID using current PR metadata and the freshly fetched remote bookmark. `@` on that exact commit or an empty `@` with that commit as its only parent is already aligned. With a verified clean workspace, if alignment is needed start an empty working change with `jj new <verified-head-id>` from that workspace's absolute root and verify the result. Neither clean alignment nor starting or re-arming authorized monitoring needs another question. Preserve unrelated tracked and ignored content: if the state is dirty or conflicted, ignored/untracked data could be affected, the target or push authority is uncertain, or an actual permission is denied, stop through the existing safe decision path; never reset, discard, or guess.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Pass the verified GitHub stack identity and ordered member PR URLs; do not assume local stack registration. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current bookmark.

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
mkdir -p "$workspace_root/.tmp/rocketclaw/ce-commit-push-pr"
BODY_FILE=$(mktemp "$workspace_root/.tmp/rocketclaw/ce-commit-push-pr/pr-body.XXXXXX") && cat >> "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

Pass the title as one literal argument (`title` below); do not evaluate substitutions in title text.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && GIT_DIR="$GIT_DIR" gh pr create -R "$base_repo" --base "$base" --head "$pr_head" --title "$title" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && GIT_DIR="$GIT_DIR" gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE")
```

Use the verified branch name for `pr_head` on the base repo or the verified `owner:branch` for a fork; `gh pr create --head` accepts that form even though `gh pr list --head` does not.

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory under the workspace's `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "$images_dir/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So whatever the exit status, do not run `gh pr create` a second time. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again without the images that failed. Either way, report which images did not upload.
