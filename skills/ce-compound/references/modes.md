# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive run picks its own depth rather than asking the user. Default to **Full**. When context pressure would otherwise force Lightweight, delegate Full to one fresh native OpenCode subagent.

1. With the shell tool, read `printf '%s\n' "$OPENCODE_SESSION_ID"` and resolve the absolute root with `jj workspace root`. Never guess the session ID. Dispatch a fresh subagent to load `ce-compound` with `mode:non-interactive depth:full`. Pass the source session ID, its title if known, the absolute workspace root, the path of any learning doc already written this run, and a one-sentence problem topic. Do not pre-digest the conversation. The delegate reads the source via `references/session-history.md` before deciding whether the lesson qualifies; it must reconcile any already-written doc rather than create a duplicate.
2. Use native OpenCode subagents and `opencode.models` where model selection is permitted. These explicit dispatch instructions satisfy a user-or-skill delegation rule, but do not override higher-priority prohibitions. Inspect `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded absolute workspace root>'`; it lists discovered configuration sources. Resolve `experimental.subagent_depth` by precedence, including project overrides, and compare it with the current nesting level when known. Use the actual dispatch error to distinguish exhausted nesting from permission denial, a rejected model argument, or a missing tool. If a model override is forbidden or rejected, use the inherited model when suitable; do not misreport rejection as unavailable delegation. Never bypass a denial or depth limit with shell or another harness.
3. After the delegate returns, use `references/report.md` to relay its report and doc path and handle the interactive offers. Do not run Full again or re-edit the doc in the parent.
4. Use Lightweight only if native delegation is unavailable: the tool is missing, delegation is prohibited or denied, or nesting is exhausted. Report which. If the delegate started but source evidence or execution failed, relay that failure accurately; do not silently turn it into Lightweight or claim Full coverage. If the source ID or root cannot be verified, report that handoff blocker rather than guessing.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Interactive depth depends on the observed context budget. Prior-session discovery uses a cheap relevance probe instead of a user question; the delegated source export is separate and required.

**Full is the right choice for essentially every documented learning.** Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation. An interactive Lightweight fallback should point the user back to this same session once delegation is available.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
