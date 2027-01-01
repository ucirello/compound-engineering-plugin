# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run defaults to **Full**. When context pressure would otherwise force Lightweight, hand off Full to one fresh native OpenCode general subagent:

1. Use the shell to read the exact source ID (`printf '%s\n' "$OPENCODE_SESSION_ID"`) and absolute workspace root (`jj workspace root`). Include the title when known. Pass the absolute path of any learning this run already wrote (or explicitly say none) and one sentence identifying the problem. Do not summarize or excerpt the conversation for the child.
2. Ask the child to load `ce-compound` with `mode:non-interactive depth:full`, work from that workspace, and recover the source ID with `references/recover-session.md` before testing eligibility. It uses the existing learning path for a same-lesson update when applicable. Start a fresh native subagent session; the skill explicitly requests delegation where user-or-skill delegation is allowed. Omit a model override unless the host permits that override. The child owns capture, validation, and its terminal report.
3. Retain the child session ID as the launch receipt and wait for its report. Classify pre-launch failures using the actual error. Correct malformed arguments once; permission denial, missing native delegation, and exhausted nesting depth are distinct. Do not retry a denial, bypass depth, or duplicate an already-launched child. If the child ran but could not recover evidence or complete Full, relay its actual result and any known writes; do not downgrade or start a second pass.
4. Relay the child's report and document path, then follow the interactive handoff in `references/report.md`. Only when native delegation is unavailable, denied, or blocked by an actual nesting-depth limit may you run interactive Lightweight. State which occurred, and advise `/ce-compound` from this same session once delegation is available. A missing source ID, export failure, invalid model override, or temporary queue delay is not a nesting-depth error.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight skips prior-session research. Recovery of required evidence from the source session is separate from that research. Non-interactive Full still runs the automatic prior-session probe without asking questions.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation, so it is for real context pressure only. If Lightweight turns out to be the wrong call for the user's taste, re-running is a rare, cheap correction. It is cheaper than taxing every run with a question.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
