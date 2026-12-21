# Depth and session-history: why neither is a question

```bash
/ce-compound [brief context]
/ce-compound mode:non-interactive depth:lightweight [context]
/ce-compound mode:non-interactive depth:full [context]
```

Tokens starting with `mode:` or `depth:` are flags, not context: strip them before treating the remainder as the brief context hint.

An interactive run defaults to **Full**. When context pressure would prevent an inline Full run, dispatch exactly one fresh native OpenCode subagent and have it load and run `ce-compound mode:non-interactive depth:full`. Pass:

- The exact source session ID read with the shell tool (`printf '%s\n' "$OPENCODE_SESSION_ID"`); never guess it.
- The source title when known, the absolute root from `jj workspace root` (absolute current directory outside JJ), and the path of any learning already written by this capture.
- One sentence naming the problem topic. Do not pre-digest or paste the conversation.

Use the child as the sole Full capture orchestrator. Await its report and doc path, then follow `references/report.md` for the parent's relay and consent steps. A missing source ID or an unreadable export is a source-evidence blocker; report it rather than claiming Full coverage or substituting Lightweight. For a launch failure, correct a distinct pre-launch argument error once when permitted. Use **Lightweight** only if the subagent tool is missing, delegation is denied, or the runtime reports exhausted nesting depth. Report the actual reason and advise retrying `/ce-compound` in this same session once delegation is available. A launched child's failure does not authorize another Full pass.

**Delegation, model selection, and depth are separate.** This skill explicitly requests the native dispatches it describes; that satisfies a host rule allowing user- or skill-requested delegation. Honor any higher-priority prohibition, tool denial, or runtime nesting limit. Use OpenCode's configured models and model discovery to understand requested routes, but omit the subagent tool's `model` argument when overrides require an explicit user model request and there is none. Use the inherited model when suitable and report any unmet fixed route or independence requirement. The `depth:full` skill token selects capture research depth; it does not grant runtime nesting capacity. For nested Full capture, follow `ce-setup`'s user-level OpenCode configuration prerequisite (`experimental.subagent_depth` at least `3`); distinguish actual depth errors from permission, tool, and model-argument errors. Never retry a denial or bypass it through another harness.

A non-interactive run takes its depth only from an explicit token, and at most one depth token is accepted. `depth:lightweight` routes directly to Lightweight Mode. `depth:full` or no depth token enters Full Mode, including its automatic session-history probe. A non-interactive call carrying no depth token therefore behaves as it always has. Non-interactive lightweight asks no blocking questions and launches no subagents. If the invocation carries an unknown `depth:` token, multiple `depth:` tokens, or a `depth:` token without non-interactive intent, do not guess: emit the non-interactive failure report with the reason and end with `Documentation skipped`.

Lightweight mode skips session history entirely; non-interactive Full runs the same automatic probe, which asks nothing and so preserves the non-interactive contract.

Depth routing depends on context pressure the agent can observe. Prior-session research uses a cheap relevance probe; the delegated capture additionally loads its primary source before judging the lesson.

**Full is the default for interactive captures.** Lightweight saves context at the cost of cross-referencing, overlap detection, and semantic grounding validation. Interactive context pressure routes to delegated Full whenever available.

**The session-history probe is near-free on wall-clock** because it runs alongside the Related Docs Finder and your drafting, and it escalates to the expensive extraction and synthesis only when genuinely relevant candidate sessions turn up (`references/session-history.md`). This support exists only inside the compounding workflow; there is no standalone session-history feature for users.

## Auto-Invoke

Completion phrases such as "that worked", "it's fixed", "working now", and "problem solved" identify the completion checkpoint; they do not establish that a lesson qualifies. The Preconditions in `SKILL.md` decide that on every run, automatic or explicit, and a run where nothing qualifies writes nothing.

An explicit invocation with optional context requests immediate evaluation without waiting for auto-detection. It does not waive the solved, verified, and durable-learning preconditions.
