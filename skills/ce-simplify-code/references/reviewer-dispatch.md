# Reviewer Dispatch

Read this before dispatching the Step 2 reviewers with OpenCode's native subagent tool.

**Delegation permission.** Step 2 explicitly requests subagents, satisfying a host rule that accepts a user or applicable skill request. Do not ask for permission again under that rule. Respect unconditional prohibitions, actual denials, and tool permissions; never bypass them with shell or another harness.

**Model selection.** Preserve any explicit route from active instructions, then any configured reviewer-role route, then the balanced mid-tier default. If model overrides are permitted, discover available models with `opencode.models` and use the native tool's model selector. If an override is prohibited or unsupported, omit it and inherit the parent model when it meets the review requirements. A persona or skill request does not grant model-override permission. Disclose unmet model intent; if a required fixed model or a different-model pass cannot run, report incomplete coverage. Fresh reviewers inheriting the same model do not establish cross-model independence.

A generic subagent is one whose whole brief is the prompt you send it. When the native tool requires an agent name, use a listed generic agent with no role that would replace or narrow the prompt.

**Bounded dispatch.** Each reviewer starts fresh with only its rubric and inputs. The combined pass in `references/single-pass.md` is one reviewer; otherwise do not combine rubrics or reuse an agent that ran another pass. Queue reviewers and run only as many as the host accepts. On a concurrency limit, wait for an active reviewer to finish and release its slot through supported lifecycle operations before retrying. Distinguish concurrency from remaining nesting depth, denied delegation, rejected model overrides, and an unavailable tool. A permitted dispatch can still hit the nesting limit.

For depth diagnostics, use `opencode debug paths` (or `opencode debug paths config`) to locate configuration. When authorized, query the target workspace with the authenticated CLI: `opencode api get '/api/config?location%5Bdirectory%5D=%2Fabsolute%2Fworkspace'`, replacing `%2Fabsolute%2Fworkspace` with the percent-encoded absolute target workspace path. The response is a top-level array of configuration sources. Find the `type: "document"` entry with the exact config document path, read its `info.experimental.subagent_depth`, and check the other sources using OpenCode V2 configuration precedence. This shows discovered configuration; it does not report effective or remaining nesting capacity. Use the actual dispatch error to identify the runtime constraint.

If a pass cannot recover through existing active work, supported release, or correcting the invocation, run its rubric inline only when allowed and when it can meet that pass's requirements. Disclose the substitution. Do not retry denied operations or bypass a nesting limit; report any pass that cannot be completed, including any unmet reviewer-independence requirement.

**Agent lifecycle.** Collect terminal outcomes, including failures, before cleanup. Close or release review-owned agents when the harness provides caller-owned cleanup, before refilling slots, advancing stages, or returning. Do not message completed agents with no remaining work. Do not infer released capacity from completion or interruption, or invent cleanup operations.

**Permissions.** Use the host's configured permissions without widening them.
