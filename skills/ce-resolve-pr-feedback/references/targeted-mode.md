# Targeted Mode

Read this reference when Mode Detection (in SKILL.md) routes to **Targeted Mode** — a specific comment or thread URL was provided. Targeted mode addresses only that thread.

## 1. Extract Thread Context

Parse the URL to extract HOST, OWNER, REPO, PR number, and comment REST ID:
```
https://HOST/OWNER/REPO/pull/NUMBER#discussion_rCOMMENT_ID
```

Use the URL's host as `pr_host` and its `OWNER/REPO` as `base_repo` on every API and helper call. Run the helper from the absolute target workspace root. Carry this identity into Full Mode's reply and resolve steps.

**Step 1** -- Get comment details and GraphQL node ID via REST (cheap, single comment):
```bash
gh api --hostname "$pr_host" "repos/$base_repo/pulls/comments/$comment_id" \
  --jq '{node_id, path, line, body}'
```

**Step 2** -- Map comment to its thread ID. Use [scripts/get-thread-for-comment](../scripts/get-thread-for-comment). Set `SKILL_DIR` to the absolute directory you loaded the ce-resolve-pr-feedback SKILL.md from — the Bash tool's CWD is the user's project, not the skill dir, and shell state does not persist between Bash calls, so set it inline. If the bundled script is missing, use Full Mode's fallback `gh` commands to inspect the PR comments:
```bash
SKILL_DIR="<absolute path of the directory containing the ce-resolve-pr-feedback SKILL.md>";
(cd "$workspace_root" && GH_HOST="$pr_host" bash "$SKILL_DIR/scripts/get-thread-for-comment" "$pr_number" "$comment_node_id" "$base_repo")
```

This fetches thread IDs and their first comment IDs (minimal fields, no bodies) and returns the matching thread with full comment details.

**Step 3** -- Check for your own unsubmitted review before doing any work. A reply posted while you hold one is absorbed into that draft: the call returns a comment ID and URL as if it succeeded, but the reviewer sees nothing until the draft is submitted. Full Mode gets this free from `get-pr-comments`; targeted mode never calls that script, so check directly (PENDING reviews are only visible to their author, so any hit is yours):
```bash
gh api --hostname "$pr_host" --paginate "repos/$base_repo/pulls/$pr_number/reviews" --jq '.[] | select(.state == "PENDING") | .id'
```
`--paginate` is required: this endpoint is chronological and pages at 30, so a draft can sort past page 1. Print IDs rather than a count — `--jq` runs per page, so a count emits one number per page, but IDs simply concatenate and stay empty when there is no draft. (`--slurp` is not an option; `gh` rejects it alongside `--jq`.)

If this prints anything, stop. Tell the user they have an unsubmitted review on the PR and that it must be submitted or discarded before this skill can reply. Do not submit or discard it yourself; a draft review is unsent human writing.

## 2. Judge, Fix, Reply, Resolve

Apply Full Mode step 7 (Reply and Resolve)'s completion check before judgment: check separately whether the thread already has a visible submitted reply and whether it is already resolved. When the thread is already `resolution-pending`, step 7 defines the only remaining work: skip judgment, fixing, validation, and commit, then complete the missing resolution without posting again.

**Judge first.** Apply the rubric in `references/evaluation-rubric.md` to this one thread in your own context. Account for `isOutdated` and the location fields (`line`, `originalLine`, `startLine`, `originalStartLine`). The rubric's read-depth and divert rules still apply: inspect callers, invariants, `jj file annotate` at the verified revision, and PR rationale before accepting a contestable finding or overriding deliberate code. Before editing a valid fix, verify the published head and capture pre-existing work as in Full Mode step 1.

**Then act on the verdict:**

- **`fixed` / `fixed-differently`** — follow the fixer brief in `references/agents/pr-comment-resolver.md` and return its per-item record (`files_changed`, `reply_text`). Use an OpenCode general subagent under Full Mode step 4's policy and fallback only if the fix reaches well beyond the existing read, such as a rename across callers. Pass the location fields (resolved location or anchor if outdated), comment text, and the note on what to change and why it is valid.
- **`replied` / `not-addressing` / `declined`** — no subagent. Compose the reply text per the rubric and proceed to reply/resolve.
- **`needs-human`** — compose `decision_context`, run the rubric's "Adjudicate before escalating" step (a judgment-bound item may come back as one of the verdicts above), and for what remains compose the acknowledgment and leave the thread open. Present the genuine decision as in Full Mode step 9 only in ordinary interactive mode; in caller modes return it without waiting. The shared reply step posts the reply once.

Then follow Full Mode steps 5-7 (in `references/full-mode.md`) under the selected execution mode. Ordinary and pipeline runs validate, commit, publish, and complete the conversation. Return-to-caller validates and commits a code fix, saves this thread's completion actions, and returns without pushing or remote completion writes. When no code changed, skip validate/commit and use the existing reply/resolve protocol, then save its actual completion or incomplete progress through `references/return-to-caller.md`. Its structured result replaces the interactive decision question.
