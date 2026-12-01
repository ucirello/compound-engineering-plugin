# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

An interactive run picks its own depth rather than asking the user. Default to **Full**. Near the context limit, delegate Full to one fresh OpenCode subagent and wait for its terminal report.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Both are decisions the agent is better positioned to make than the user. Depth depends on the context budget the agent can observe and the user cannot. A cheap probe decides whether supplementary prior-session history is relevant without a question to the user. In delegated Full, the passed source session is primary evidence and always read separately from that probe.

### Context-pressure handoff (interactive capture)

1. Read the source session ID using the shell tool (`printf '%s\n' "${OPENCODE_SESSION_ID:?missing source session ID}"`); never guess it or recall it from memory. Resolve the absolute workspace root with `jj workspace root`. If either value cannot be verified, report the missing input and preserve the current session for retry.
2. Ask one fresh native OpenCode subagent to load `ce-compound` with `mode:non-interactive depth:full`. Pass the source session ID, session title when known, absolute workspace root, the path of any learning doc this run already wrote, and one sentence identifying the problem topic. Do not pre-digest or paste the conversation. The delegated run follows the source export procedure in `references/session-history.md` before judging the preconditions and treats any passed learning path as an existing update candidate, avoiding duplicates.
3. Relay the child's report and doc path. Keep the interactive steps in the parent: offer any unapplied discoverability instruction-file edit or Compound Pack destination reported by the child, with the usual consent and eligibility checks, per `references/report.md`. Do not start a second Full pass or re-edit the child's learning doc.

The handoff explicitly requests native delegation when the host allows skill-requested subagents. Delegation permission, model-selection permission, and nesting capacity are separate. Preserve configured routes and tiers; resolve an allowed override through `opencode.models`, or omit the model argument when overrides are forbidden and the inherited model satisfies the task. Separate same-model reviewers do not establish different-model coverage; report unmet fixed routes or independence requirements. Check the effective nesting limit by inspecting `experimental.subagent_depth` and precedence in the source entries from `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-workspace-root>'`; a setting in a single document is not proof that it wins or that depth remains. Distinguish a rejected argument from missing tooling, a permission denial, or exhausted nesting depth using the actual tool result. Correct a pre-launch argument error once when permitted. Do not retry a denied action or use shell or another harness to bypass a missing or blocked subagent tool.

Fall back to Lightweight only when the handoff cannot launch because the subagent tool is unavailable, delegation is denied, or nesting depth is exhausted. State which case occurred and advise re-running `ce-compound` from this same session once native delegation is available. A launched child's failure or missing source evidence is reported as such; do not replace it with a second capture.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
