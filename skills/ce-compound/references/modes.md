# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run defaults to **Full**. If context pressure would otherwise select Lightweight, dispatch one fresh native OpenCode subagent to load `ce-compound` with `mode:non-interactive depth:full` and run the capture there.

Use the shell tool to read the source ID directly with `printf '%s\n' "$OPENCODE_SESSION_ID"` and the absolute workspace root with `jj workspace root`. Pass the exact ID, the session title if known, that absolute workspace root, the path of any learning doc this run already wrote, and a one-sentence topic. Do not pre-digest the conversation. The worker reads the source session as primary evidence before assessing eligibility, follows the supplied doc path when updating the same learning, and returns its terminal report and doc path.

This skill explicitly requests delegation where host policy permits skill-requested subagents. Use the inherited model unless the user explicitly authorizes a model override and the host permits it. An actual denial, absent native tool, or exhausted nesting depth is a Lightweight fallback; report the specific reason from the available tool/policy or actual dispatch error. Do not disguise a model-selection rejection or a worker failure as a nesting limit. If the source ID or workspace root cannot be resolved, or the worker starts but cannot complete Full, report that blocker and preserve any written output. Do not start a second Full pass or use a different harness.

After a successful delegation, follow the parent handoff in `report.md`.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
