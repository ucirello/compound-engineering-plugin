# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run picks its own depth rather than asking the user. Default to **Full** in the current session. When the session is near its context limit, hand Full capture to one fresh native OpenCode subagent before doing Full research, drafting, or edits.

## Context-pressure handoff (interactive only)

1. Read the source ID with the shell (`printf '%s\n' "$OPENCODE_SESSION_ID"`). Resolve the absolute JJ workspace root as in `SKILL.md`. Use the source session title if known, and the absolute prior learning path if already known; explicitly mark absent optional fields. Never guess the ID or use an unqualified export.
2. Use OpenCode's native generic subagent tool to launch one fresh agent. This skill requests delegation when host policy permits it. Inherit the model when suitable; model override is not required. Give the child only the source ID, known title, absolute workspace root, prior doc path, and one sentence naming the topic. Do not export, summarize, or pre-digest the transcript in the parent.
3. Tell the child to load `ce-compound` and run capture with `mode:non-interactive depth:full` using the source-export procedure in `references/session-history.md`. The child owns the complete Full run, including its writes and validation. Ask it to return the report and resulting paths, plus any eligible interactive-only offers as described in `references/report.md`.
4. Relay the child's result. The parent does not run a second Full pass or edit the returned learning. Only the interactive parent may surface the discoverability and Compound Pack offers; neither offer authorizes an edit without specific consent. Do not silently rewrite or relocate the returned learning as part of the handoff.

Use interactive Lightweight only when delegation is actually unavailable (no native tool), denied by policy/permission, or blocked by an exhausted nesting limit. Report the specific class and tell the user to rerun from this same source session when delegation is available. A model-override restriction alone is not a nesting or delegation failure; inherit instead. A failed export or a child that already launched and returned an error is an incomplete Full run to report, not a reason to run Lightweight or launch a second child.

## Non-interactive depth

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the default for documented learnings.** Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
