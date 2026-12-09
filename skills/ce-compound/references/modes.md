# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive capture picks its own route without asking. Default to **Full** in this session. Near the context limit, delegate **Full** as described below. Choose **Lightweight** only if that delegation is unavailable.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

## Interactive handoff under context pressure

1. Check the native tool and delegation permission first; if unavailable, use step 4. Read the source session ID with the shell tool (`printf '%s\n' "${OPENCODE_SESSION_ID:-}"`); never guess it or recover it from memory. Resolve the absolute source workspace with `jj workspace root`. If either is missing, report that the Full handoff is blocked and stop without guessing the source.
2. Tell one fresh native OpenCode `general` subagent to load `ce-compound` with `mode:non-interactive depth:full`. Pass the source session ID, title when known, absolute workspace root, path of any learning already written by this run, and a one-sentence problem topic. Do not digest the conversation for it. The child starts with the source export in `references/session-history.md`, uses it as primary evidence before preconditions or drafting, and checks the passed learning path before deciding whether to update or create a doc.
3. This skill explicitly requests delegation when the host permits user- or skill-requested subagents. Use OpenCode's native subagent tool and follow the actual permission rule. Inherit the current model unless a model override is authorized; when authorized, resolve the requested/configured model through `opencode.models`. Classify actual launch errors: correct a rejected argument once, queue transient capacity limits, and respect a prohibition, denial or exhausted nesting depth without retrying through shell or another harness.
4. If delegation is unavailable because the native tool is missing, permission is denied or prohibited, or nesting depth is exhausted, name the cause and use Lightweight. A child that launched and could not export or verify the source reports that failure; its failure is not a signal to run a second capture.
5. Relay the child's report and learning path, then offer only the eligible interactive steps it reported as unapplied, with the usual consent: a discoverability instruction-file edit and a Compound Pack destination. Follow `references/refresh-and-discoverability.md` and `references/assembly.md`. Reuse the child's verified guidance for a consented pack rule and do not re-edit the learning or repeat Full capture.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. Neither party can know in advance whether session history will pay off, because the payoff is an unrelated earlier session the current agent was never in. So a cheap probe decides it instead of a question to the user.

**Full is the right choice for essentially every documented learning.** Its token cost is small next to the engineering work that produced the learning, and it is dwarfed by the value of a doc that compounds. Lightweight buys back context at the cost of cross-referencing, overlap detection, and semantic grounding validation, so it is for real context pressure only. If Lightweight turns out to be the wrong call for the user's taste, re-running is a rare, cheap correction. It is cheaper than taxing every run with a question.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
