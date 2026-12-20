# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run picks its own depth. Default to **Full**. When context pressure prevents local Full, delegate Full as below.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

## Delegate Full under interactive context pressure

1. Use the shell tool to read `printf '%s\n' "$OPENCODE_SESSION_ID"` from this session; never guess the ID or reuse it from memory. Resolve the absolute workspace root with `jj workspace root`. If either prerequisite cannot be verified, report the blocker.
2. Dispatch one fresh native OpenCode subagent to load `ce-compound` with `mode:non-interactive depth:full`. This skill requests delegation; inherit the model when suitable. Pass only the verified source session ID, its title when known, the absolute workspace root, the path of any learning doc already written by this run (or none), and one sentence naming the problem topic. Do not pre-digest the conversation.
3. The child works from that absolute root, loads primary evidence as in `references/session-history.md`, and treats the existing run doc as the update candidate for the same lesson rather than creating a duplicate. It returns its report and doc path.
4. Relay the report and path, then offer any reported discoverability instruction-file edit or eligible Compound Pack destination with the usual consent. Follow `references/report.md`; do not run Full again or re-edit the learning in the parent.

Fall back to Lightweight only when the native delegate tool is unavailable, the actual dispatch is denied, or dispatch reports exhausted nesting depth. Say which. Correct an argument error once and leave capacity-limited work queued; other failures, including an already-launched child's failure, are reported rather than treated as unavailable delegation. Do not route around permissions or depth.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
