# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run picks its own depth rather than asking the user. Default to **Full**. Under real context pressure, hand off Full capture to one fresh native OpenCode general subagent. This skill requests that delegation wherever host policy accepts a loaded skill's request; respect actual prohibitions. Use the inherited model by default. A model override restriction is not a delegation restriction.

## Interactive Full handoff

1. Before starting capture, read the source ID with the shell (`printf '%s\n' "$OPENCODE_SESSION_ID"`), resolve the absolute `jj workspace root`, and obtain the session title if already known. Identify the absolute path of the already-written doc relevant to the problem, if any; supply `none` if absent. Do not write a doc just to populate this field.
2. Start one fresh native worker. Tell it to load `ce-compound` with `mode:non-interactive depth:full`. Pass only the source session ID and known title, absolute workspace root, already-written doc path (or `none`), and a one-sentence problem topic. Do not pass a digest. The worker recovers its evidence from the source session with `references/recover-session.md`; the paths and topic are pointers, not substitutes for the record. If that doc is already a learning from the source work, evaluate and update at that path if warranted; do not treat it as an independent recurrence.
3. Wait for the worker. Relay its report and doc path, then follow the consent-gated interactive discovery and pack-choice rules in `references/report.md`. Do not run another Full pass or independently edit the captured doc. If the worker returns an incomplete run, report the incomplete phase and any files it already wrote; do not guess from the topic or duplicate those writes.

Use Lightweight for interactive context pressure only when native delegation is actually unavailable due to tool availability, permission or nesting depth. Discover the native capability before concluding it is missing; distinguish permission and depth errors. Missing transcript access or a worker execution failure is a blocker or incomplete result, not a reason to silently downgrade. If delegation is unavailable, report the reason and advise retrying Full capture in **this same source session** when delegation is available.

## Explicit non-interactive depth

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation, so it is for real context pressure only. If Lightweight turns out to be the wrong call for the user's taste, re-running is a rare, cheap correction. It is cheaper than taxing every run with a question.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
