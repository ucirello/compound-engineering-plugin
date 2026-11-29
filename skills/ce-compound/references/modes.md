# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive run picks its own depth rather than asking the user. Default to **Full**. When context pressure would otherwise force Lightweight, explicitly dispatch **one fresh native OpenCode subagent** to load `ce-compound` with `mode:non-interactive depth:full`. Read `$OPENCODE_SESSION_ID` with the shell tool (never guess or recall it from memory) and pass that source session ID, its title if known, the absolute root from `jj workspace root`, the path of any learning doc this run already wrote, and a one-sentence problem topic. Do not pre-digest the conversation. The child uses the supplied workspace, not a new workspace, and imports the source evidence before evaluating the preconditions (`references/session-history.md`). If a learning was already written, inspect that exact path for continuity instead of creating a duplicate.

Apply the host's actual delegation rule: if it permits user- **or** skill-requested delegation, the explicit request above is enough. Separate delegation permission, model-selection permission, and available nesting depth. Follow the effective depth checks in the OpenCode setup instructions; classify failures from the actual tool response. Where model selection is permitted, use native `opencode.models` to resolve configured routes or tiers; otherwise omit the optional model argument and use the inherited model when suitable. Do not equate same-model reviewers with cross-model coverage. Apply these rules to Full's internal subagents too; use an inline fallback only where the step allows it and report unmet coverage.

Fall back to **Lightweight** only if native delegation is unavailable: missing subagent tool, actual permission denial, or exhausted nesting depth. State which; do not retry a denial or route through a shell or different harness. A model argument rejection is not itself a denial of delegation; omit an unauthorized override when the inherited model can do the job. A launched child that cannot verify its source reports the blocker, not a completed Full pass or a silent Lightweight retry. After the child returns, follow the interactive handoff in `references/report.md`; do not run Full again.

If the source ID or workspace root cannot be verified before launch, report the missing handoff input and stop instead of guessing or treating it as a delegation denial.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation. For an interactive fallback, re-run from the same work session once native delegation becomes available so Full can recover that conversation.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
