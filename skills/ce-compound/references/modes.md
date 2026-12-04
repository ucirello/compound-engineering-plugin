# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive run picks its own depth rather than asking the user. Default to **Full**. Near the context limit, delegate **Full** instead of trying to fit it into the parent session:

1. Check native delegation availability as specified below. When available, use the shell tool to read the exact ID with `printf '%s\n' "$OPENCODE_SESSION_ID"` and the absolute workspace root with `jj workspace root`. Do not guess the ID or recall it from memory. If either value is unavailable, report the missing handoff input; do not claim a delegation denial or substitute a different session.
2. Dispatch one fresh native OpenCode subagent to load `ce-compound` with `mode:non-interactive depth:full`, passing the source session ID, its title when known, the absolute workspace root, the path of any learning this run already wrote, and a one-sentence problem topic. Do not pre-digest the conversation. The child follows `references/session-history.md` to obtain primary evidence before applying the skill's preconditions.
3. The parent keeps the interactive workflow: relay the returned report and doc path, then offer the unapplied discoverability and Compound Pack choices with normal consent (`references/report.md`). Do not run a second Full pass or re-edit the learning in the parent.

Only fall back to **Lightweight** when native delegation is unavailable: the tool is absent, the actual permission rules or denial prevent dispatch, or the dispatch reports exhausted nesting depth. Name the concrete reason. Follow the skill's native delegation rules for model-argument rejections or busy capacity; these do not establish exhausted depth. If a child starts but cannot read its source or finish, report its actual result and any path already written rather than silently substituting a Lightweight pass.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation, so it is for real context pressure only. If Lightweight turns out to be the wrong call for the user's taste, re-running is a rare, cheap correction. It is cheaper than taxing every run with a question.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
