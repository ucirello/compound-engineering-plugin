# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run picks its own depth rather than asking the user. Default to **Full**. When nearing the context limit, delegate Full rather than starting Lightweight:

1. Use the shell tool to read the source session ID (`printf '%s\n' "$OPENCODE_SESSION_ID"`); never guess it or recall it from memory. Resolve the absolute workspace root with `jj workspace root`.
2. Dispatch one fresh native OpenCode subagent in that workspace. Instruct it to load `ce-compound` with `mode:non-interactive depth:full`. Pass the source session ID, session title when known, absolute workspace root, path of any learning doc this run already wrote, and a one-sentence problem topic. Do not pre-digest the conversation. The worker follows the source-session workflow in `session-history.md` and uses the passed learning path to avoid writing a duplicate.
3. Keep user interaction in the parent; follow `report.md` when the worker returns. Do not run a second Full pass.

This skill explicitly requests the dispatch when the host allows user- or skill-requested delegation. Actual denial or higher-priority prohibition still applies. Use the inherited model; permission to delegate does not imply permission to override the model. Nesting capacity is separate from both. Verify effective depth from the active OpenCode configuration sources and use the actual dispatch failure to distinguish exhausted depth from denial, a missing tool, or an argument rejection. Correct a pre-launch argument rejection once. Never bypass denial or depth via another harness.

Use Lightweight for interactive context pressure only when delegation is unavailable (missing subagent tool, permission denial, or exhausted nesting depth). State which reason applies. If the worker started but failed, or the session ID or export is unavailable, report the specific failure and any work already written; do not silently run another pass.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation. If delegation was unavailable, advise re-running `ce-compound` from this same session once delegation is available.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
