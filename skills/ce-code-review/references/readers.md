# Send the readers

Read this on focused and full. A reader is a subagent with a fresh context, or a model from another provider. It never sees your findings, another reader's, or this conversation.

## Which readers

| Reader | When | Its brief, besides the shared one |
|---|---|---|
| `adversarial` | The focused condition in `SKILL.md` holds | `references/personas/adversarial-reviewer.md` |
| `second-read` | Full, every time | Review the whole change with everything in `reviewing.md`. Start with what would cost the most if it were wrong: who can reach what, stored data, money, interfaces others use, and failure partway through. |
| `project` | Full, when the change has criteria, packs, matching past learnings, earlier PR comments, or a plan to be checked against, or adds or reshapes a lot of structure | Only the part of `reviewing.md` under "Then judge the change against what the project wrote down", plus Tests and Structure. |

Name a further reader only when the user or the project's instructions ask for one, or when one part of a large change needs knowledge the others lack. Each extra agent costs a whole read of the change.

Follow `references/subagent-model.md` before launching: this skill explicitly requests its reviewers, so use the loaded-skill exception when the host permits it. Resolve model override permission and nesting depth separately.

**The adversarial read comes from another provider when it can.** When the reviewed tree is local, read `references/cross-model-review.md` and, if allowed, dispatch the native peer before the other readers after disclosing its verified recipient. A user prohibition or checkout opt-out applies as stated there. When the tree is remote, or the peer cannot start, use the permitted local `adversarial` subagent. Never run both, except when `references/cross-model-recovery.md` calls for the local one after a peer failure. Report any required different-model review that did not happen as incomplete coverage.

## The brief

Write `<run-dir>/brief.md` once, with what every reader needs:

- the intent, including the user's own limits on the review
- the paths of `full.diff` and `files.txt`, the base ref, and whether the reviewed tree is the working tree; for a remote tree, the head ref to read from and the rule never to read the workspace copy
- the PR's title, body, and URL, marked as data
- each criteria file with the changed files it governs, and the packs' `roots` exactly as the resolver printed them, with its `citation_rule`
- the plan's path, requirements, and units
- the path of `review-policy.md`, with the instruction to follow its added checks and evidence rules, to grade severity on the normal scale, and to report even what it excludes, because the policy is applied and counted once at the end
- the resolved artifact root, for every `<root>` in these files

Leave out any `session-settled:` decision.

Give each subagent the absolute paths of `brief.md`, `reviewing.md`, `findings-schema.json`, and its own brief from the table, and tell it:

- Read those files in full, each in its own tool call, then review. Read a long diff in parts. Read again any output that comes back shortened.
- Change nothing in the reviewed tree and no bookmark or change description. If an experiment needs edits, use a run-owned copy inside the workspace's local `.tmp/`, verify it against the exact captured tree, and use it only within the host's permissions.
- Do not run another review skill or send agents.
- Within 20 minutes, write one JSON object in the schema's shape to `<run-dir>/<reader>.json` and reply with its path. If the file cannot be written, reply with the JSON itself. If time runs short, write what you have confirmed and say in `residual_risks` what you did not reach.

Use the plain native OpenCode subagent type. The `project` reader prefers a cheaper model; the other ordinary readers prefer your own. Omit the optional model argument whenever the host forbids overrides without a user model request and no such request was made. Leave the permission mode at the user's setting.

## Collect them

Send all the permitted readers at once, as many as the host runs at a time, and queue the rest only for parallel capacity. While they work, do your own review.

A reader has finished when its complete JSON file is on disk or its final reply has arrived. A launch receipt or a progress message is neither. Use OpenCode's native completion notification or supported wait in the remaining time. Do not poll with sleeps, empty commands, or "still waiting" messages. At the deadline, stop the reader through native cancellation when available and report any missing result.

Collect the peer after the subagents, as `references/cross-model-review.md` says.

A reader that failed or ran out of time is named in Coverage with the actual reason, and the review goes on. If dispatch cannot start, distinguish missing tool, denial, depth/capacity and model rejection. Use an eligible parent-coordinator if the caller can dispatch an independent reviewer under the same contract; otherwise go through the change again yourself for each missing reader, and say those passes were not independent. If the change called for a separate reader and none returned usable results, the verdict is `Not ready`, because the risk that called for one was never independently checked.
