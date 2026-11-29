# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive run picks its own depth rather than asking the user. Default to **Full**. If context pressure would prevent inline Full, delegate Full as described below.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

## Interactive Full delegation under context pressure

1. With the shell tool, read the source session ID using `printf '%s\n' "$OPENCODE_SESSION_ID"` and resolve the absolute workspace root with `jj workspace root`. Do not guess an ID or use one from memory. Identify the session title if known and the exact path of any learning this run already wrote.
2. Launch one fresh native OpenCode subagent and ask it to load `ce-compound` with `mode:non-interactive depth:full` in that workspace. Give it the source session ID, title when known, absolute workspace root, existing learning path (or `none`), and a one-sentence problem topic. Do not pre-digest or paste the conversation. The child retrieves its own evidence per `references/session-history.md`.
3. Wait for the child. Relay its report and learning path, then offer only the interactive-only actions it reported as applicable and left unapplied, following the consent and write limits in `references/report.md`. Do not run Full again or edit the learning in the parent.

This skill explicitly requests delegation. If the host permits it on user or skill request, no second approval is required; a higher-priority prohibition or actual permission denial still controls. Delegation permission, permission to override a model, and effective nesting depth are separate. Inherit the model for this handoff. Where other Full roles have model preferences, pass an override only when authorized. Use `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'` for the active location's configuration sources and check `experimental.subagent_depth` by source precedence; this is not a remaining-depth readout. Classify a failed call using its actual error. Correct an invalid call argument once, including removing a model override rejected by policy when inheritance is suitable. Never retry a delegation denial or route around a depth limit through shell, another session launcher, or another harness.

Only fall back to Lightweight when the native subagent tool is actually unavailable, delegation is denied or prohibited, or the run has exhausted nesting depth. State which prevented delegation and advise re-running `ce-compound` **from the same session** once delegation is available. A missing source ID, failed export, or failed child is not a delegation-unavailable fallback: report the actual blocker or relay the child's skipped report.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
