# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run picks its own depth rather than asking the user. Default to **Full**. Near the session's context limit, use the interactive handoff below before choosing Lightweight. Non-interactive runs do not take this route.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

## Interactive Full capture under context pressure

Read the source session's ID in the shell (`printenv OPENCODE_SESSION_ID`). Launch a fresh native OpenCode general subagent and tell it to load `ce-compound` with `mode:non-interactive depth:full`. Pass only the source ID, title if known, absolute JJ workspace root, existing learning path if known, and a one-sentence topic. Do not pre-digest the conversation, paste a transcript, or pass a proposed solution. These handoff values are inputs to the loaded skill; the worker retrieves the evidence itself through `references/session-history.md` before judging eligibility. A worker receiving this handoff owns Full capture and must not hand off the whole capture again. It may dispatch the usual Full research roles if native permissions and depth permit.

Use native OpenCode delegation and its configured model. Correct a pre-launch argument error once; never retry a permission denial. Wait for a dispatched worker or resume that same worker after interruption rather than starting a competing writer. Fall back to Lightweight only when the delegation capability is missing, permission is denied, or the nesting-depth limit prevents dispatch. Report the concrete reason. A generic launch failure or missing source evidence does not authorize a downgrade; report the blocker if Full cannot proceed. Preserve the original mode and depth tokens on any retry.

The worker is the sole capture writer. The parent follows `references/report.md` to relay the result and paths without a second capture, validation pass, or re-edit.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
