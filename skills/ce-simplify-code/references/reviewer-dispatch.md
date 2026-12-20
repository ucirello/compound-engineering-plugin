# Reviewer Dispatch

Read this before dispatching any reviewer, including the combined or structure reviewer.

**Delegation permission.** This skill explicitly requests reviewer dispatch. If the host allows delegation when the user or an applicable loaded skill requests it, proceed without separate approval. Respect an unconditional higher-priority prohibition or actual permission denial; do not retry a denial or shift dispatch to shell or another harness.

**Model selection.** Resolve the intended model from the user's or project's active instructions or live prompt, then an applicable role configuration, then the balanced mid-tier default. Separately check whether the host permits model overrides: if it requires an explicit user model request, a configured route or tier does not grant permission. When permitted, resolve the model ID through `opencode.models` and pass it to the native subagent tool. Otherwise omit the override and inherit the parent model where suitable, disclosing any unmet route or tier. Task wording alone does not select a different model. Same-model reviewers are separate reviewers; they cannot satisfy a required cross-model pass. If a fixed route or required cross-model pass cannot be met, report that coverage as incomplete.

A generic subagent is one whose whole brief is the prompt you send it. Use the native OpenCode subagent tool and choose a generic agent from the agents it lists, without a specialist role prompt, output format, or tool limits that would replace or narrow your prompt.

**Depth and bounded dispatch.** Verify the applicable OpenCode configuration sources for the workspace (`opencode api get '/api/config?location%5Bdirectory%5D=<encoded-absolute-root>'`). Resolve `experimental.subagent_depth` by source precedence; a package setting alone is not the consuming project's effective limit. Check remaining nesting capacity separately from permission. Each reviewer starts with only its own rubric and inputs. The combined reviewer chosen by `references/single-pass.md` is one reviewer; otherwise do not combine rubrics or reuse an agent for another pass. Queue reviewers when a concurrency or active-agent limit is reached, and resume as slots free. Distinguish a nesting-limit error, model-argument rejection, missing tool, or permission denial from a full queue using the actual tool result.

**Inline fallback.** If dispatch is unavailable or cannot recover through active work, supported release, or a permitted correction, run the pass inline with the same prompt asset only where the review contract allows it. Disclose the substitution and the actual blocker; report any unmet independent, fixed-route, or cross-model coverage. Do not run an inline pass merely because a queue is temporarily full.

**Agent lifecycle.** Collect terminal outcomes, including failures, before cleanup. Close or release review-owned agents when the harness provides caller-owned cleanup, before refilling slots, advancing stages, or returning. Do not message completed agents with no remaining work. Do not infer released capacity from completion or interruption, or invent cleanup operations.

**Permission mode.** Omit the `mode` parameter on the dispatch call so the user's configured permission settings apply.
