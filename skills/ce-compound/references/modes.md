# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run picks its own depth rather than asking the user. Default to **Full**. Near the context limit, dispatch exactly one fresh native OpenCode subagent to load `ce-compound` with `mode:non-interactive depth:full`. With shell, read the actual source session ID via `printf '%s\n' "$OPENCODE_SESSION_ID"` and resolve the absolute workspace root with `jj workspace root`. Pass the ID, the source title when known, that root, any learning doc path already written by this run, and a one-sentence problem topic. Do not guess the ID or summarize the conversation for the child.

This skill explicitly requests dispatch where the host allows user- or skill-requested delegation. Use the inherited model. Respect actual permissions and classify missing tool, denied delegation and exhausted nesting separately from the actual tool availability or error. Only those delegation blockers route to Lightweight; report which and advise re-running `ce-compound` from this same session once delegation is available. Missing source ID or failed export is an evidence failure: report it without guessing.

The child follows `references/session-history.md` to recover primary evidence before evaluating eligibility. It is the sole Full orchestrator. After it returns, follow `references/report.md` for the interactive handoff.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. A cheap probe determines whether supplementary earlier sessions add useful evidence; the delegated run's explicitly supplied source is always primary.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning. Interactive Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation; reserve it for real context pressure when Full delegation is unavailable.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
