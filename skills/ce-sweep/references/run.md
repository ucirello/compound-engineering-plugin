# Sweep run phases (2a-2i)

Required read before Phase 2 of `ce-sweep`. The body carries the ordering invariant, the boundaries, and the stop classes. This file carries the full detail of each phase.

## Interaction method

Default to the host's blocking question tool already in the current tool list (match by capability, not by a host-specific name). Presence in the current tool list is proof the tool exists; never call a user-facing question tool to discover whether it exists. If a matching tool is listed but unloaded, use the host's tool-discovery primitive to load that capability. Do not search for another host's tool name. Never silently skip a question you owe the user. If no blocking tool exists in the harness, the run is non-interactive. Ask one question at a time. The decision round (2h) may group by category but still asks one blocking question per category.

## Config keys

- `feedback_sources` is the list of source entries. Each carries a `type` (`slack`, `github-issues`, `email`), its target, the standing-approved ack action, an optional close-out action, and an optional `sensitive: true`. Presence of this key means the skill is configured.
- `sweep_state_path` is the path to the state file, established at setup; fallback `<root>/feedback-sweep/state.yml`. An in-workspace path outside `.tmp/` means committed mode: the state file must not be ignored. A path under the workspace's ignored `.tmp/` or an existing configured path outside the workspace means machine-local mode: only the plan is committed. Resolve relative paths against the absolute workspace root and classify by the real path.
- `sweep_lease_ttl_minutes` is the single-writer lease staleness threshold; default `60`. Passed to `lease-acquire` in 2a.
- `sweep_shared_branch` is `true` when the state file lives on a shared branch that multiple checkouts push to (see 2a topology); default `false`.
- `sweep_ack_cap` is the integer circuit-breaker threshold; default `25`.

## Run identity

Resolve once and reuse for the entire run:
- `<state>` = `sweep_state_path` from config (fallback `<root>/feedback-sweep/state.yml`).
- `<writer>` = a run-unique lease identity, e.g. `sweep-<host>-<session>-<YYYY-MM-DD>`. Use the same string for every state-engine call this run.
- `<run-id>` = a short unique token for scratch paths, e.g. the date plus a random suffix.

## Engine invocation

Every Bash call that runs the bundled engine sets `SKILL_DIR` inline (shell state does not persist between calls):

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/sweep-state.py" <subcommand> --state <state> ...
```

Run every repository-scoped JJ command from the absolute workspace root, e.g. `(cd "$workspace_root" && jj status)`. For each repository-scoped `gh` call use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && GIT_DIR="$GIT_DIR" gh ...)` in the target workspace. Pass that same root to any worker doing repository work. Treat a failure to resolve the backing repository as an unavailable read or write, as appropriate.

## Change descriptions and scoped commits

Before composing either the lease change in 2a or the final sweep change in 2i, read the full [Go commit-message guide](https://go.dev/wiki/CommitMessage) and compare several recent complete subjects and bodies from the verified history head for the current sweep (the shared bookmark head for a shared-branch commit, or the working-copy parent for a local commit). For example, from the absolute workspace root, use `jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"'` with the verified revision ID. Compare prefixes, casing, verb tense, subject/body separation, wrapping, and issue-reference placement; use project instructions and the observed repository syntax first. Apply compatible Go guidance for clarity and structure. With no history, use explicit project/user instructions and compatible Go guidance without inventing a precedent.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Go source guidance (illustrative, repository-local syntax takes precedence):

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
>
> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Before writing to the plan or committed state, capture the parent and inspect `jj diff --summary` on those paths. If an existing edit or conflict makes ownership unclear, stop before modifying that path and report it. Recheck the scope before committing. Run `jj commit -m "<message composed from the standards above>" -- <exact-workspace-relative-filesets>` with literal `file:"..."` filesets, one per allowed path, and only when those paths have sweep changes. Verify the resulting parent and its diff. Never use a broad fileset or include raw media, scratch, state locks, or unrelated paths.

#### 2a. Acquire lease + validate

**Shared-branch preparation** (`sweep_shared_branch: true`): before acquiring, resolve the already-authorized shared bookmark and remote from the actual workspace; do not infer a target from the default branch. Fetch just that bookmark with `jj git fetch --remote "<remote>" --branch "<bookmark>"`. Verify the working change is based on that remote head, the bookmark being pushed is dedicated to this shared branch, and no unrelated commits would reach it. If the state base or push target is uncertain, stop before touching a source.

`lease-acquire --state <state> --writer <writer> --ttl-minutes <sweep_lease_ttl_minutes>`:
- `LOCKED` means another live writer holds it. Record the outcome and stop: `run-record --state <state> --writer <writer> --outcome aborted-locked --counts '{}' --timestamp <ISO now>`, report that a concurrent sweep is running, and exit. This record is safe against the mid-sweep holder: the engine serializes every state write with an OS advisory lock, so it cannot clobber the holder's concurrent upserts (see `references/state-schema.md`).
- `STALE-RECLAIMED` means an expired lease was taken over. Proceed, and note the takeover in the final summary.
- `OK` means proceed.

**Shared-branch publication:** use the scoped-commit procedure above, selecting `<state>` alone and describing the lease acquisition. Move only the verified shared bookmark to that exact commit with `jj bookmark set "<bookmark>" --revision "<lease-commit>"`, then `jj git push --remote "<remote>" --bookmark "<bookmark>"`. Fetch that bookmark back and verify the remote revision's state file with `jj file show -r "<bookmark>@<remote>" "<state>"`; only proceed when the published lease belongs to this writer. On a non-fast-forward race, fetch the winner and preserve the failed attempt by its commit ID. If the working change is empty and sweep-owned, rebase only that change with `jj rebase -r @ -d "<verified-fetched-head>"`, leaving the failed lease commit out of the retry's ancestry. If there is unrelated work, stop and report rather than moving it. Re-run `lease-acquire` against the fetched state and try publication once more only if the engine grants the lease. If another writer holds it, record `aborted-locked` and stop; on unresolved conflicts, auth/transport failure, or unconfirmed publication, report the failure and stop before touching a source. Never force a push.

Then run `validate --state <state>`. This is a lease-agnostic repair. Note in the summary any ids it downgrades from `closed` to `fix_pending`.

#### 2b. Fetch each source

Use OpenCode's native subagent tool with the available general-purpose agent. Discover the tool and agent list if they are not already visible. Give each worker the persona as its brief; a specialist with a conflicting role, output format, or tool limits is unsuitable. Apply `references/model-tiers.md` for model selection, delegation authorization, and receipt/failure handling.

For each entry in `feedback_sources`, dispatch a generic subagent at the **extraction tier** (`references/model-tiers.md`) seeded with:
- the matching persona file contents (`references/sources/<type>.md`),
- the source's config entry verbatim,
- the current cursor from `cursor-get --state <state> --source <source-id>`.
- the absolute workspace root for repository-scoped commands.

The persona returns mapped items (`id`, `origin`, `author_class`, `body`, `media`, identity-scoped `existing_ack`, `existing_closeout`) or one of its degrade/skip sentences. Personas report facts and never advance cursors.
- **Skipped source** (read tools unavailable): drop it this run and note that in the summary.
- **Write-degraded source** (read works, no ack-write tool): upsert its items as `ack_deferred` and do NOT advance the cursor past them. They get acked on a later run once write capability returns.
- **Reopened item:** an id the fetch returns whose status in state is `source_closed` was reopened at the source. Treat it as new in 2d. Its upsert must set `status: acknowledged`, or `ack_deferred` when 2d defers the ack, and set `source_closed_at`, `source_close_reason`, `fix_ref`, `verified_merge_sha`, and `verified_at` to null. `upsert-item` merges into the old record, so it would otherwise keep those values.

#### 2c. Circuit breaker (before any acknowledgment batch)

Count new unacknowledged items per source. If the count exceeds `sweep_ack_cap`:
- interactive -> ask whether to proceed with acking that many;
- non-interactive -> upsert the whole batch as `ack_deferred`, do NOT ack, and flag it prominently in the summary.

#### 2d. Acknowledge each item — correctness core

Process each new item in cursor order. This ordering is an invariant. Do not reorder it or batch across the read-back:

1. If the source's config entry has `approved: false` (the user declined standing approval for source-side writes), skip the ack write entirely and upsert the item as `ack_deferred`. Never write to a source the user did not approve, even when the write tool is available. Otherwise: if the item's `existing_ack` (own identity) is true, skip the ack write; else perform the source's configured ack action at the source.
2. Read back and confirm the ack is visible at the source before trusting it.
3. `upsert-item --state <state> --id <id> --source <source-id> --json <item-json> --writer <writer>`. Include `"sensitive": true` in the item JSON when the source's config entry is marked sensitive, so the engine drops `body`/`quote` before writing.
4. `cursor-advance --state <state> --source <source-id> --to <item's own cursor value> --past-item <id> --writer <writer>`, only after the item is durably in state. Never advance past an item not yet upserted.

A failed ack write -> upsert the item as `ack_deferred` and hold the cursor (do not advance past it). A `LEASE-LOST` from any engine call means another writer took over. Stop writing, record `partial` at wrap-up, and exit.

#### 2e. Media

Create `$MEDIA_DIR` as the absolute `<repo-root>/.tmp/rocketclaw/ce-sweep/media/<run-id>` using the private-directory rules in `references/interview.md` section 4. Confirm `.tmp/` is ignored before writing. Use a run-generated single path component for the run id, and never use a name supplied by a feedback item as a path component.

Pass absolute artifact paths beneath `$MEDIA_DIR` to subagents. If setup fails, upsert every item carrying `media` as `needs_download` (counting the attempt), note the scratch failure in the summary, and continue the run at 2f. State is still writable, so the run does not stop.

For each new item carrying `media`:
- Download attachments into `$MEDIA_DIR`; raw media is never committed. A download failure -> set the item `needs_download` and continue.
- Dispatch one generic subagent per recording, in parallel, at the **generation tier**, using `references/subagent-template.md` filled from `references/agents/media-analyzer.md`. Fill `{skill_dir}` with your absolute `SKILL_DIR` and `{workspace_root}` with the target's absolute workspace root; a fresh worker does not inherit shell state. Pass the absolute media paths, an individual scratch artifact path, and the item's `sensitive` flag. Collect the compact 1–2 line summary and verify the returned artifact at its assigned path. If analysis remains unsuccessful after any authorized fallback, mark the item `needs_analysis`, retain the media, and continue.
- Track attempts on the item (a `media_attempts` count upserted on each try). After 3 failed attempts across runs (`needs_download`/`needs_analysis`), set the item `manual_stuck` and list it separately, out of the routine nag.

#### 2f. Fix verification

A fix can close an item only when its merge evidence belongs to the checkout repository. Repository identity is the full hostname, owner, and repository name, compared case-insensitively; matching `owner/repo` alone is insufficient. Resolve the checkout once with `gh repo view --json nameWithOwner,defaultBranchRef,url`, and each GitHub Issues source with `gh repo view "<source-target>" --json nameWithOwner,url`. Use each returned URL's hostname and `nameWithOwner` as its identity. Leave affected items unchanged when an identity cannot be resolved, and report the failure; never substitute the checkout for an unknown source.

Check every nonterminal item from a readable `github-issues` source by id, since the fetch returns only open issues. Skip sources skipped this run and statuses `closed`, `source_closed`, and `source_gone`. Run `gh issue view "<number>" --repo "<source-host>/<source-repo>" --json state,stateReason,closedAt,closedByPullRequestsReferences`. The number must be all digits and the repository in the item's `id` must match the resolved source repository. Any stored issue URL must also identify that source; a mismatch leaves the item unchanged and is reported.
- `OPEN` -> no change.
- `CLOSED` with `stateReason` `COMPLETED` -> the item is closed as completed. Verify its fix below.
- `CLOSED` with any other `stateReason` -> `upsert-item` with `status: source_closed`, `source_closed_at` (from `closedAt`), and `source_close_reason` (from `stateReason`). Set `fix_ref`, `verified_merge_sha`, and `verified_at` to null. Do not verify a fix or perform a close-out action, because the source did not close it as done.
- `Could not resolve to an issue` -> set `source_gone`.
- Any other failure (rate limit, auth, transport, a repository that does not resolve) -> leave the item unchanged, stop checking this source, and note it in the summary. The next run checks again.

For each eligible `fix_pending` item and each item closed as completed, verify the claimed fix against the checkout's default branch. **Validate its shape before it reaches any revision or GitHub command:** accept only a bare PR number (`#?\d+`) or a commit SHA (`[0-9a-f]{7,40}`); anything else is an unverified claim. Strip a number's leading `#` and quote the substituted value.

PR numbers are repository-scoped. For GitHub Issues items, a stored bare number belongs to the resolved source identity; a `closedByPullRequestsReferences` number belongs to the identity in that PR's URL. For other source types, retain the existing convention that bare fix numbers refer to the checkout. Try the eligible stored ref first, then eligible closing PRs, and retain the first verified candidate as `fix_ref`.

Bind verification commands to the resolved checkout, never to an implicit CLI default:
- PR: verify only a candidate whose full host/owner/repository identity equals the checkout’s. Skip a known foreign candidate. If its identity is unknown, leave the item unchanged unless another candidate verifies. For an eligible candidate, run `gh pr view "<validated-number>" --repo "<checkout-host>/<checkout-repo>" --json mergedAt,baseRefName,mergeCommit`; it must be merged with the default branch as its base.
- SHA: `gh api --hostname "<checkout-host>" "repos/<checkout-repo>/compare/<default-branch>...<validated-sha>" --jq .status`. `behind` or `identical` verifies ancestry. Use the same host and repository for the control compare below. GitHub answers these comparisons, so stale or shallow local history cannot change the result.
- A ref is unverified only when a read succeeded and showed no merge to the default branch. That means an unmerged PR, a PR with another base, `Could not resolve to a PullRequest`, a compare status of `ahead` or `diverged`, or a compare `Not Found` for the SHA. A bad repository or branch gives the same `Not Found`, so trust it only after a control compare of `<default-branch>...<default-branch>`, run once per run, returned `identical`. Any other `gh` failure in this step, including a failed control, tells you nothing about the merge. Unless another ref verifies, leave the item unchanged for the next run and note it in the summary.
- The same `approved: false` rule as 2d applies. A source the user did not approve for writes, or a write-degraded source, receives no close-out action. Advance its verified item's status in state only.
- Verified -> perform the source's configured close-out action against its resolved source identity (same write -> read-back -> confirm discipline as 2d), then `upsert-item` with `status: closed` carrying all three evidence fields: `fix_ref`, `verified_merge_sha`, `verified_at`. Close-out is terminal.
- When every candidate read succeeded and none verified, or there is no fix ref -> if the item is not known to be closed as completed, it stays open: record the claim on the item, but do not close. If it is closed as completed, write the same `source_closed` record as above, with no close-out action, because no fix was verified.
- Item deleted at source -> set `source_gone`.

#### 2g. Plan reconciliation

Read `references/plan-template.md` and follow it. Target the stable path `<root>/plans/feedback-sweep-plan.md`.

**Rotation check first.** If the file exists and it is not a `product_contract_source: ce-sweep` artifact containing only requirements, with no implementation planning, archive it untouched to a dated sibling `<root>/plans/feedback-sweep-plan-YYYY-MM-DD.md` and write a fresh plan from the template. Never overwrite an unrelated plan in place.

Rewrite ONLY the machine-written region: the `date` frontmatter key, `### Summary`, the `<!-- sweep-items:start -->` / `<!-- sweep-items:end -->` marker region, and `### Outstanding Questions` (matching the template's reconciliation rules), and never read or write inside the human-owned notes region. Append new actionable items with their state ids, drain items that are now `closed`, `source_closed`, or `source_gone`, and land any non-interactive-deferred decisions in the Outstanding Questions section.

#### 2h. Decision round

Interactive only. For items needing a product call, ask the user, grouped by category with one blocking question per category, and fold the answers into the plan. Non-interactive skips this; the deferrals are already in the plan's Outstanding Questions.

#### 2i. Wrap-up

Render the handoff invocation exactly as the skill body's 2i section states.

- **Record the run.** `run-record --state <state> --writer <writer> --outcome <completed|partial|failed> --counts '<per-source JSON>' --timestamp <ISO now>`.
- **Release.** `lease-release --state <state> --writer <writer>`.
- **Commit.** Use the scoped-commit procedure above for `<root>/plans/feedback-sweep-plan.md` plus `<state>` in committed mode; describe the feedback sweep and its date. The final state includes the run record and lease release. A commit failure is reported and does not suppress the summary. In local-commit mode, never push. In shared-branch mode, fetch the same bookmark again, confirm the remote state still shows this run's lease, and rebase only sweep-owned changes if the head advanced. Stop and report if remote ownership changed or a conflict cannot be reconciled without overwriting another writer. Update and push only the same authorized bookmark as in 2a, and confirm the final remote revision. Preserve failed work for recovery; never force a push.
- **Summary** (always emit): new items by source; recordings analyzed, each with its one-line finding; closed items with their fix evidence; `source_closed` items with their close reason; the `ack_deferred` / `manual_stuck` / needs-attention list; any circuit-breaker or stale-reclaim note; and always the plan path with the handoff line:

