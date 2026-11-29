# Applying the PR, reporting, and the babysit handoff

Run from the absolute target JJ workspace root. Every repository `gh` command below, including prose shorthands, uses `GIT_DIR=$(jj git root)` per Context; use the verified base repo or explicit PR URL, never an implicit checked-out branch.

**Description-only mode** — print the title and body. Stop unless the user asks to apply.

**Authorized babysitting maintenance** — the babysitter applies factual stale-description refreshes with this run's verified results without another preview or yes/no approval. Preserve unrelated user-authored content and existing issue links. Do not route this through standalone description update or widen it into an optional rewrite.

**Explicit pipeline factual apply** — `lfg` or `ce-setup` may explicitly direct a scoped edit on an existing PR. Require the exact PR and the facts or sections authorized for update (for example, LFG's verified run context or setup's preview and Recommended section). Generic shipping, `mode:pipeline` alone, and a bare PR ref do not authorize edits. If this accompanies shipping, apply after verifying the pushed head; for an apply-only invocation, do not commit or push. Read the latest body and exact head, verify the facts belong to that run and head, and change only the authorized text. Keep the title, all unaffected user-authored text, and existing issue links unchanged. If the body or head moved, reconcile and re-verify before editing; if the scope, target, or facts cannot be verified, or the edit is denied, leave the body unchanged and report the blocker. Apply a changed body without another preview or approval using `GIT_DIR=$(jj git root) gh pr edit "<pr-url>" --body-file "$BODY_FILE"` with the workspace-local body file below. Do not pass `--title`, regenerate the description, create archival commits, or infer monitoring authorization from this edit.

**New PR** (full workflow, no existing PR from Step 1) — in **Stack mode**, follow Submit in `references/stack-submit.md`, report the bottom open non-draft PR URL, then hand off. Otherwise, immediately before creating, always repeat the scoped PR presence query from Context. A verified matching PR takes the existing-PR path; only a successful empty result authorizes create, while errors and ambiguous results block. Re-verify that the pushed bookmark still identifies the exact intended commit. Apply per "Applying via gh" below. Open a draft only when the user or project asks for one; missing verification belongs in the body, not draft status. Report the URL.

**Existing PR** (full workflow) — if **Stack mode** is active, follow Submit in `references/stack-submit.md`, report the bottom open non-draft PR URL, and continue to the handoff. Otherwise report the PR URL after Step 3. Route an expressly scoped factual update to the body-only path above, not to a replacement proposal. An optional interactive rewrite requires approval; pipeline defaults to keeping the existing body unless there is explicit apply intent. Never couple the rewrite question to alignment or monitoring.

**Description update or optional rewrite** — compare Step 4's proposal with the existing title and body; if identical, keep them without an edit. If the user explicitly requested apply, apply without asking again. Otherwise, for an optional interactive rewrite ask once with the proposal: "New title: `<title>` (`<N>` chars). Summary leads with: `<first two sentences>`. Total body: `<L>` lines. Apply?" No keeps the description and continues any otherwise authorized monitoring. Yes applies per "Applying via gh" and reports the URL. An explicit description-only request never enters this apply path by itself.

**Explainer archival** — runs only in the full workflow, when all of these hold: `pr_teaching_archive` is on, the composed body has a `## New concepts` section, and the apply was confirmed (a new-PR create, or an existing-PR rewrite the user accepted). A declined rewrite skips archival entirely, so no unlinked doc commit is left behind. Resolve every path from the repo root gathered in Context, never from the CWD. With two taught concepts, write one file per concept and stage both in the single commit. Resolve `<root>` first:

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the repo and is neither the repo root nor under `.git/` or `.jj/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

Then run these steps, in order, immediately before the `gh` call:

1. Check candidate paths before writing, including nonexistent paths: use equivalent local ignore matching against the workspace's effective ignore rules (root and ancestor `.gitignore` files, backend `info/exclude`, and configured global excludes, with ordered negation and ignored-parent handling). If any target is ignored or the result is uncertain, warn and skip archival without writing or force-tracking anything.
2. Write the file (create the directory if needed) with YAML frontmatter `title`, `date`, `input_shape: concept`, `subject`, and the teaching content. If the file already exists from a prior run, overwrite it.
3. If the verified head already contains the same docs, keep the links without committing. Otherwise, read and apply the full message standards in `references/commit-and-push.md` with the verified feature tip as history anchor; describe the explainer concepts being archived. Commit only the doc paths, using `jj commit -m "<message composed from the standards above>" -- "file:<explainer-path>"` (pass each doc explicitly). Re-apply the **Project publishing gate** to the resulting commit state, then move and push only the intended feature bookmark per that reference.
4. Add a head-branch blob URL for each doc into the `## New concepts` section before applying. Use the actual head host and repo, for example `GIT_DIR=$(jj git root) gh browse -R <head-owner>/<repo> -n -b <head-branch> -- <path>`; do not hardcode `github.com`.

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

The winning active `auto_babysit: false` opts out of automatic handoff; a missing key or any other value leaves the default **on**. Honor any other standing or run-specific monitoring opt-out that covers this handoff. A handoff the user opted out of is a **successful terminal for this run**, not a blocked one — report the PR URL, say monitoring was skipped, and do not start or re-arm it.

**Babysit handoff — default on; completion gate.** After a newly-created PR, a successful stack submit, or new commits on an existing open PR, check opt-outs above and eligibility below before alignment or handoff. For an eligible run, reporting the PR URL alone is not success: announce the automatic handoff in one non-blocking line, then invoke `ce-babysit-pr` through the host's normal skill-invocation mechanism without another yes/no. A request for the PR link, a report back, or no merge is not a skip: `ce-babysit-pr` never merges unless asked to land a stack.

Pass the exact PR URL and verified head repository, remote, bookmark, and commit to `ce-babysit-pr`. Aligning a clean workspace to that exact pushed head and starting or re-arming authorized monitoring do not require another yes/no. An empty `@` directly above the verified head is already aligned. Let the callee own alignment and monitoring; dirty or conflicted state, unrelated tracked or ignored work at risk, uncertain targets, denied permissions, or unknown push authority take the safe stop/decision path, never a reset or a guessed target. Watch boundaries and final-merge, scope-expansion, and genuine needs-human decisions remain in force.

After a stack submit, hand off the bottom open non-draft PR with the derived `posture:stack-ready`, or `posture:stack-land` when the user explicitly asked to land, plus stack-wide scope when a pipeline submitted the stack. Report that ownership transfer so an outer orchestrator does not start a second bare babysit on the current branch.

**Success** = `ce-babysit-pr` owns the monitoring lifecycle. Load and follow its instructions before choosing the monitoring mode. If you are running it in this session, continue until its stop condition permits a final report, ending the turn only while its armed wake source will bring this agent back. In `mode:pipeline`, wait for its pipeline stop and return the structured result. Before reporting success, render every returned typed `needs-human` residual unchanged under `## Needs your decision` and pass the same objects up to the top-level coordinator. `babysit:off` disables only new monitoring; it does not suppress a typed residual already known to this run or supplied by its caller.

In `mode:pipeline`, the last thing this skill writes is its return to the caller. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the return. That return is the structured result after this run waited for `ce-babysit-pr`, or the report already written when the handoff does not fire.

Never start babysit mechanics yourself: do not run `pr-snapshot`, arm a watcher, or reconstruct the loop. Never substitute `ci-watcher`, checks-watch, a host's own PR-watch tool on its own, ad-hoc polls, or a promise to babysit later. `ce-babysit-pr` decides how it gets woken, including through a host's tool when host instructions dictate PR waits. **Handoff blocked:** if the skill cannot be loaded or started, stop and report the failure. Do not invent a parallel or narrower watch.

Resolve eligibility and all opt-outs before choosing a mode. `babysit:off` skips monitoring for this run. `babysit:continuous` and `babysit:checkpoint` select the mode only when monitoring is otherwise authorized; neither overrides an opt-out or a "Do not fire" case.

A draft-only stack submit is a hard residual before babysit when babysit is on.

**Do not fire (auto-detected, no flag needed):** the automatic handoff does not start in any of these cases.
- `mode:pipeline` **except** when this run completed a stack-mode submit (then hand off with the derived posture as above).
- Description-only, description-update, or factual apply without shipping.
- No PR created or updated this run.
- A non-GitHub host.
- A **draft PR** this run created or updated. A draft is the author's not-ready signal: skip automatic handoff and say `ce-babysit-pr` can start once the PR is ready. A mode token is not authorization to monitor a draft.
- **A head branch you cannot push to.** **Fork PRs are drivable — not a hard-off** when you can push the head (common for a branch this skill just pushed): babysit reads state on the **base** repo and pushes fixes to the **head** repo. Hard-off only when the head is not pushable.
**Soft-degrade (after successful handoff only):** `ce-babysit-pr` decides whether checkpoint mode applies and owns its report and resume invocation. Checkpoint is not a substitute for a failed handoff.

## Applying via gh

The body **must** be written to a temp file and passed via `--body-file <path>`. Never use `--body-file -`, stdin pipes, heredoc-to-stdin, or `--body "$(cat ...)"` — wrappers and stdin handling can silently produce an empty PR body while `gh` still exits 0 and returns a URL.

```bash
ROOT=$(jj workspace root) || exit
mkdir -p "$ROOT/.tmp" || exit
BODY_FILE=$(mktemp "$ROOT/.tmp/pr-body.XXXXXX") || exit
cat >> "$BODY_FILE" <<'__PR_BODY_END__'
<the composed body markdown goes here, verbatim>
__PR_BODY_END__
```

The quoted sentinel keeps `$VAR`, backticks, and any literal `EOF` inside the body from being expanded.

For `<TITLE>`: substitute verbatim. If it contains `"`, `` ` ``, `$`, or `\`, escape them or switch to single quotes.

```bash
GIT_DIR=$(jj git root) gh pr create -R "<base-owner>/<repo>" --base "<base>" --head "<verified-head-selector>" --title "<TITLE>" --body-file "$BODY_FILE"
GIT_DIR=$(jj git root) gh pr edit "<pr-url>" --title "<TITLE>" --body-file "$BODY_FILE"
```

For create, use the bookmark name as the head selector for same-repo work, or the verified `owner:bookmark` for a fork; this is distinct from the branch-name-only list filter. If the CLI cannot target the verified fork head, report the blocker rather than falling back to a different head.

**Screenshots.** When the body references local images from `references/visual-evidence.md`, create the body file in the images' directory under the workspace's `.tmp`, so each `./<name>.png` reference resolves: `BODY_FILE=$(mktemp "<images-dir>/pr-body.XXXXXX")`. Add one `--attach "<images-dir>/<name>.png#<alt text>"` per image to the create or edit command. `gh` uploads each file and rewrites the matching reference to its GitHub URL.

A file `gh` rejects before uploading, such as a missing file or an image over 10 MB, makes it exit non-zero without creating or editing the PR; stderr names the file. An upload that fails after others succeeded can still leave the PR created or updated, and `gh` then still prints its URL. Do not retry create without first proving there is no PR. Find the PR from the printed URL or repeat the scoped presence query above, and read its body with `GIT_DIR=$(jj git root) gh pr view "<pr-url>" --json body`. If an image reference still points at a local path, edit only to remove failed references. If the body did not apply, retry without the failed images after determining whether to edit the exact existing PR or create once verified absent. Report which images did not upload.
