# Applying the PR, reporting, and the babysit handoff

Run from the absolute target workspace root. All repository-scoped GitHub CLI operations in this reference use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`, with the verified repo/PR explicitly identified.

**Description-only mode** — print the title and body as a draft. Do not edit the PR.

**New PR** (full workflow) — stack mode follows the Submit section of `references/stack-submit.md`. For a single PR, immediately re-run the exact Step 1 lookup in `context.md`, including fork owner, repository, and bookmark selection. An exit-0 `[]` permits creation; a verified matching PR takes the existing-PR path. Unknown/unverified results block the write. Open as a draft only when the user or project asks; report unavailable verification in the body. Verify the resulting PR head and base; report the URL.

**Existing PR** (full workflow) — stack mode still runs its Submit section for the intended layers. In single-PR mode, report the URL after checking that GitHub sees the exact pushed head. When the user explicitly asked to apply an update, do so without reapproval. Otherwise offer an optional rewrite only in interactive mode. Compose its preview under Step 4 and ask whether to apply it. Declining, skipping, or not having approval for a rewrite keeps existing prose and never blocks an otherwise authorized babysit handoff.

**Description update mode or optional rewrite** — compare the proposed title and body with the current PR. If identical, do not edit. For an optional edit without apply intent, ask once with the proposed title, lead summary, body length, and any material changes outside the summary. If declined, leave it in place. Before any authorized edit, re-read the current title and body and verify the open PR, head repository, bookmark, remote, and commit. Preserve unrelated user-authored text and existing issue links and their close-vs-link semantics. If the head or body changed since review, recompute against the fresh evidence and stop for a new decision only when the approved scope materially changes or the target is uncertain.

**Already-authorized babysitting maintenance** follows `ce-babysit-pr`, not the standalone rewrite path above. A factual refresh of stale text from verified run results requires no additional preview/approval; preserve unrelated user-authored text, existing issue links, and their close-vs-link semantics. An optional rewrite outside that narrow maintenance remains a separate decision.

**Explainer archival** — runs only in the full workflow with `pr_teaching_archive` on, a `## New concepts` section, and an authorized create or edit. A declined rewrite skips archival. Resolve paths from the workspace root gathered in Context. With two taught concepts, write one file per concept and commit both together. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Verify that `@` is a mutable working-copy change directly above the exact published feature tip. Confirm the prospective `<root>/explainers/YYYY-MM-DD-<concept-slug>.md` paths are not ignored (evaluate applicable JJ ignore sources and rules, including parent directory rules). If ignored or uncertain, warn and skip archival without writing. Never force-track ignored files.
2. Write the file (create its directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. Reuse or update a file from an earlier run only when it is verified as the same archived concept and contains no unrelated edits. Recheck each exact path with `jj file list -r @`; do not include unexpected paths or ignored content.
3. Before composing the archive commit description, follow the full Go source and verified history procedure in `commit-and-push.md`. Describe archival of the named concept(s) for this PR. Commit only those exact paths with the scoped procedure there. Re-apply the **Project publishing gate** and use the same verified bookmark push flow. If the same content is already committed at the verified tip, reuse it.
4. Add a blob URL for each committed file under `## New concepts`, using the actual verified head repository web URL and published commit ID as in `pr-description-writing.md`.

If optional archival fails, warn and preserve the local work. Continue without the archive link only if the prior publishable head is still verified on the remote and all publishing gates and permissions for the PR write still hold. Report any local-only archive commit.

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

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, this run is not done until `ce-babysit-pr` owns follow-on or an explicit skip below applies. Announce the handoff in one non-blocking line, load `ce-babysit-pr` through the native OpenCode skill tool, and follow its monitoring contract. Passing the PR URL alone is not success. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

Before handoff, verify the PR head repository, bookmark, push remote and exact commit, then let `ce-babysit-pr` own clean workspace alignment. An empty `@` directly above that head is already aligned. Aligning a verified clean workspace and starting or re-arming authorized monitoring require no new approval. Preserve unrelated tracked and ignored files. If state is dirty or conflicted, the target or push authority is unknown, or a permission is denied, stop that action through the safe decision path; never reset, discard, or guess. Keep merge and scope-expansion decisions separate. An optional rewrite or its decline is independent of alignment and monitoring.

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
cd "$workspace_root" || exit
mkdir -p .tmp || exit
BODY_FILE=$(mktemp "$workspace_root/.tmp/ce-pr-body.XXXXXX") || exit
cat > "$BODY_FILE" <<'__CE_PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__CE_PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

Pass the title as a single literal argument (`$title` below). Keep the body file under local `.tmp/`; for a draft-only request without an available JJ workspace, use a `.tmp/` directory under the chosen local working directory if a scratch file is needed.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create -R "$base_repo" --base "$base_branch" --head "$head_ref" --title "$title" --body-file "$BODY_FILE")
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr edit "$pr_url" --title "$title" --body-file "$BODY_FILE")
```

For create, use the verified bookmark as `head_ref` for same-repository work, or the verified fork owner's `<owner>:<bookmark>` as needed by `gh pr create`. When the user or project asks for a new draft add `--draft`. For a body-only authorized edit omit `--title` rather than rewriting the current title.

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory under the workspace's `.tmp/` so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "$images_dir/ce-pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. So whatever the exit status, do not run `gh pr create` a second time. Find the PR from the printed URL, or the way the new-PR re-check above does when none was printed, and read its body with `gh pr view "<pr-url>" --json body`. If any image reference there still points at a local path, edit that PR's body on GitHub to remove those references and keep everything else. If the create or edit did not apply, apply the body again without the images that failed. Either way, report which images did not upload.
