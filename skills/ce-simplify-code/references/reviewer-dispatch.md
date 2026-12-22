# Reviewer Dispatch

Read this before dispatching the Step 2 reviewers. It covers the reviewers' model, what happens when the harness is full, how review agents are released, and the permission mode.

**Delegation permission.** This skill explicitly requests reviewer subagents. That satisfies a host rule permitting delegation when the user or a loaded skill requests it. Honor an unconditional prohibition, unavailable tool, or actual denial; do not seek another harness or shell route.

**Model selection.** The balanced mid-tier is the OpenCode default intent; a configured role model or explicit request takes precedence. Use `opencode.models` and the native selector only when the host permits model overrides. If the host requires an explicit user request and there is none, omit `model`; use an inherited-model reviewer if suitable. Separate inherited-model reviewers are independent contexts, not evidence of different models. Disclose unmet fixed-route or different-model coverage.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

**Bounded dispatch.** Each reviewer starts in a fresh native subagent whose context holds only its own rubric and inputs. The combined reviewer in `references/single-pass.md` is one reviewer. Queue reviewers when actual concurrency is full; refill slots when available. Check configured depth through OpenCode configuration discovery and identify nesting exhaustion, concurrency, permission denial, model argument rejection, and missing tooling by their actual errors. A freed slot does not remedy exhausted nesting or denial. When the workflow permits an inline pass, use the same rubric and disclose the substitution and any missing independence. Never report an unmet required review as complete.

**Agent lifecycle.** Collect terminal outcomes, including failures, before cleanup. Close or release review-owned agents when the harness provides caller-owned cleanup, before refilling slots, advancing stages, or returning. Do not message completed agents with no remaining work. Do not infer released capacity from completion or interruption, or invent cleanup operations.

**Permission mode.** Omit the `mode` parameter on the dispatch call so the user's configured permission settings apply.
