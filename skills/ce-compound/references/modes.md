# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive run picks its own depth rather than asking the user. Default to **Full**. If context pressure would otherwise force Lightweight, this skill explicitly requests one fresh OpenCode native subagent to run Full:

1. Use the shell tool to read `printf '%s\n' "$OPENCODE_SESSION_ID"` and resolve the absolute target root with `jj workspace root`. Never guess or recall the source session ID. If either value cannot be resolved, report the missing input rather than dispatching with a guess. Pass the exact ID, source session title when known, absolute workspace root, path of any learning doc this run already wrote (or none), and a one-sentence problem topic. Do not pre-digest the conversation.
2. Instruct the subagent to load `ce-compound` with `mode:non-interactive depth:full`, use the source session as primary evidence per `references/session-history.md`, and inspect any supplied doc before deciding whether to update it. Use the inherited model unless a permitted model override was explicitly requested. Permission to delegate, permission to override the model, and remaining nesting depth are separate.
3. Relay the resulting report and document path and handle only the consent-based follow-ups in `references/report.md`. Do not run Full again or re-edit the learning.

Use Lightweight only when native delegation cannot start: the tool is absent, permission is actually denied, or the effective nesting depth is exhausted. Classify the actual error; do not infer denial from a host rule allowing skill-requested delegation, treat a model-argument rejection as denial, or bypass a restriction through shell or another harness. Report the concrete reason. If the subagent starts but cannot obtain source evidence or complete Full, relay that outcome rather than running another capture in the parent.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation. After an interactive fallback, re-run from the same source session once delegation is available so Full can use the original evidence.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
