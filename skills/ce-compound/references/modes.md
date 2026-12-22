# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run defaults to **Full**. When context pressure would otherwise require Lightweight, explicitly dispatch one fresh native OpenCode subagent to load `ce-compound` with `mode:non-interactive depth:full`. Read the source ID with the shell tool from `$OPENCODE_SESSION_ID` (never guess or recall it), and pass that ID, the title when known, the absolute root from `jj workspace root`, the path of any learning doc already written in this run, and a one-sentence problem topic. Do not pre-digest the source conversation. The child reads it through the supported OpenCode export interface in `references/session-history.md`; this is its primary evidence. Treat an already-written learning as an existing update target if the evidence confirms it covers the same topic.

Follow the dispatch rules in `references/research.md`. Fall back to Lightweight only if delegation is unavailable because the native tool is missing, permission is denied, or nesting depth is exhausted; report which based on the available tools or actual error. A started child that fails to retrieve evidence or finish reports that failure; do not silently treat it as unavailable delegation or claim Full completion. After the child returns, follow the delegated handoff in `references/report.md`; the parent owns only the interactive decisions.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation. For an interactive context-pressure fallback, retry from this same session once delegation is available so Full can recover the evidence.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
