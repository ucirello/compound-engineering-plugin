# Branch currency (third stream)

Branch currency is consumption-only: a base-into-head update happens only for the exact `branch_currency` item the snapshot emitted, and this step never creates an item of its own. No item means no base-into-head mutation, whatever else moved.

**Who updates a `BEHIND` branch.** GitHub reports `BEHIND` only when the base requires branches to be up to date before merging, so each base move reports it again, and only the update made right before the merge counts. Under `target` and `stack-ready` this run never merges, so whoever merges updates the branch: pass `--defer-behind-to-merge` on every `snapshot` and `watch` while that posture holds. The snapshot then emits no `BEHIND` item and reports `update_branch_at_merge` instead; `references/settle.md` accepts that in place of `CLEAN` and `references/report.md` tells the user to update the branch when they merge. Omit the flag under `stack-land` or when the user asked to keep the branch current, so the `BEHIND` item is emitted and consumed below. A missing flag only costs an extra CI run, never a false ready. `DIRTY` is unaffected by the flag in every posture.

6. **Branch currency & conflicts (the third stream — after comments and CI).** Act on the exact current `branch_currency` item; never infer a new item from merge-state prose. `UNKNOWN` mergeability or any non-null `base_ref_blocker` yields no item and is only re-polled. Managed stacks and `probe-error` are excluded from this step. A `normal-base` item may be target-local for an independent PR or an eligible manual dependency; do not redirect a manual dependency to its parent. An open child dependent does not disqualify a root PR, but this step never rewrites, rebases, or mutates dependent heads.
   - **Inspection and claim lifecycle.** When the snapshot invalidates a grouped decision, the currency source still carries its ordinary mutation-safety facts; apply them as usual. If `attention == "decide"`, return the exact currency source as a typed `needs-human` residual through the shared `--residual-file` mark (the same record review and CI use) and do not claim it; only an exact matching recorded answer can authorize another mutation. If `attention == "inspect"`, first preview the current conflict and compute its semantic conflict fingerprint. Compare it with `parked_semantic_fingerprints`, then mark the exact item with `--currency-inspected-fingerprint <fingerprint>`. Unchanged evidence stays parked; changed evidence retires the old park and reopens the item. Do not claim before that inspection clears. For `attention == "claim"`, and only while fixed budget remains, atomically mark the exact item **before any external mutation or local merge starts**:

     ```bash
     SKILL_DIR="<absolute skill directory>"; STATE_DIR="<absolute state directory from bootstrap>"; RUN_INVOCATION_ID="<invocation_id>"; RUN_STARTED_AT="<invocation_started_at>"; RUN_BUDGET_SECONDS="<invocation_budget_seconds>";
     PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
     "$PY" "$SKILL_DIR/scripts/pr-snapshot" mark --state-dir "$STATE_DIR" --invocation-id "$RUN_INVOCATION_ID" --session-started-at "$RUN_STARTED_AT" --invocation-budget-seconds "$RUN_BUDGET_SECONDS" --currency-key <currency_key> --currency-disposition claimed
     ```

     A re-entry into `claimed` is reconciliation-only: inspect remote and local evidence, never directly resubmit. Record exactly one of `--currency-outcome mutation-observed`, `--currency-outcome proven-no-mutation`, or `--currency-outcome ambiguous`. Continue autonomously only through the recovery the recorded outcome leaves safe: reconcile an observed mutation toward confirmation. Exactly one retry is possible only after conclusive no-mutation proof and the engine's backoff. An ambiguous result never retries or resubmits. Confirm against the same `--currency-key`. Every terminal currency result with no safe autonomous continuation records one complete typed residual with source `{ id: <currency_key>, kind: "currency" }` in that same locked command through `--residual-file`. This creates the same decision record used by review and CI; currency has no separate parked or answered decision state. Take a human answer through the shared `--answer-decision <decision_id> --answer-file <path>` transition in `tick.md`, then act on the reactivated exact observation. A stale invocation, exhausted budget/`max-runtime`, or head/base movement between claim and mutation rejects or invalidates the action before it writes.
   - **`BEHIND`: host-owned update only.** Proceed only for `route == "normal-base"` with `host_branch_update_capability == true`; `false`/denied or `unknown` is a `needs-human` path, never inferred from Git or direct-push authority. After claim, immediately revalidate that remote head and base OIDs still equal the observation. Invoke the host update operation once through GitHub's `PUT /repos/{owner}/{repo}/pulls/{number}/update-branch` endpoint with `expected_head_sha` set to the claimed observation's head SHA; never use an update helper that cannot transmit that precondition. Treat an HTTP 422 head mismatch as a stale claim: re-snapshot and reconcile without resubmitting. Host acceptance is `mutation-observed`, not completion. Confirm the exact claimed observation only after a fresh snapshot and ancestry evidence prove the resulting head contains its observed base OID and no unrelated head/base movement or different current currency evidence invalidates that proof. The claimed item's own `branch_currency_blocker` remains until confirmation and need not be null beforehand. A moved head alone is not proof.
   - **`DIRTY`: exact-base local repair only.** `host_branch_update_capability` does not imply push access. Separately prove ordinary direct-push authority to the exact head ref; unknown or denied authority requires the shared typed decision. Use setup's clean exact-head gate and fetch the observed base OID. Preview without updating the workspace or bookmarks: use `jj --ignore-working-copy --no-integrate-operation new <head-oid> <base-oid>`, capture its unintegrated operation ID, and inspect `jj --at-operation <preview-operation> file list -r @` with a template selecting conflicted entries and rendering their `path`, `removed_values` and `added_values`. Do not integrate the preview operation. The semantic fingerprint is the sorted conflicted paths and their ordered stage identities, including absent stages, without the base commit OID. A resolution is mechanical only with **positive intent evidence** and **no reasonable alternative behavior**. Two plausible resolutions, a material behavior or user-intent choice, unbounded scope, stale OIDs, incomplete evidence, or missing authority means stop safely and pass `--semantic-conflict-fingerprint <fingerprint>` when available with the shared residual, concrete options, tradeoffs, and a lean.
   - **Apply and confirm a mechanical `DIRTY` repair.** Claim and revalidate the exact OIDs and clean workspace again, then use `jj new <head-oid> <base-oid>` to create the merge change and mark `--currency-outcome mutation-observed` as soon as it starts. Resolve only the previewed conflicts, validate proportionally and describe the merge per the guidance below. Confirm the candidate has the verified head and base as parents and is an ordinary forward move for the exact tracking bookmark; move only that local bookmark and push it with `jj git push --remote "$head_remote" --bookmark "exact:$head_bookmark"`. Never rebase or force-push. Reconcile an interrupted merge to its validated commit, or preserve recovery and safely abandon only the run-owned merge before parking; never layer a second attempt over it. Confirm only when remote evidence proves the head equals or contains the validated merge commit, a fresh snapshot clears the currency gate, and no unrelated movement invalidated the claim. **Remote head movement alone is not proof or confirmation.**
   - **Managed stack or probe uncertainty.** With `manager_status == "confirmed"`, manager currency outranks ordinary state: pre-existing target staleness becomes `stack-sync-needed`, never this route; Step 7 (managed upstack maintenance) alone performs post-push manager maintenance. With a manager or relationship `probe-error`, continue review/CI but perform no branch-currency mutation or ready declaration until classification succeeds.

For the preview fingerprint, the following template emits the conflicted path and its ordered removed/added object IDs. Sort records by path before hashing; `-` denotes an absent stage:

```bash
jj --at-operation "$preview_operation" file list -r @ -T '
  if(conflict, json(path) ++ "\t" ++
    removed_values.map(|v| if(v, v.object_id(), "-")).join(",") ++ "\t" ++
    added_values.map(|v| if(v, v.object_id(), "-")).join(",") ++ "\n")
'
```

## `unrequested_base_merge` (defect detector)

The snapshot flags a head that is a two-parent merge of the base tip when no claimed currency item produced it (`unrequested_base_merge: {head, base_parent}`; wake reason `unrequested-base-merge`). That is the incident shape — main moved, someone merged it into a CLEAN PR, green CI restarted — not maintenance. Report it in the tick summary as a defect residual, name who pushed it if the commit tells you, and keep watching. Never undo it with a rebase or force-push, and never treat the resulting `BLOCKED`-while-checks-rerun as a new blocker. It clears itself on the next head.

## Describing a mechanical merge

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and recent complete subjects and bodies at the verified head from the absolute target workspace root (`jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`). Compare several descriptions for prefixes, casing, verb tense, subject/body separation, wrapping, and issue references. Local project instructions and established repository syntax win; use compatible Go guidance for clarity and structure. If no history exists, use user/project instructions and the Go guide. Explain the exact base integration and relevant mechanical resolution in the merge change's description.

Go source guidance (illustrative, not a repository template):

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
