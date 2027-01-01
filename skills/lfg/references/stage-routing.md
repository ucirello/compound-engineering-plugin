# Routing a stage to a named model

Read this when the conversation assigns planning or implementation to a specific model or harness. It defines what counts as an assignment, which stage it binds to, and how each stage receives it.

LFG is otherwise hands-off and never stops to ask. The single question it may ask is the one under **Which stage it binds to**, and only on an interactive host.

## What counts as an assignment

An explicit instruction such as "plan with fable" or "use Codex for implementation" is an assignment. A mention of Codex, Composer, Fable, or another model or harness in feature content, quoted material, comparison text, or a filename is not. Judge what the user means, not whether a keyword appears. Resolve a named model or configured alias against OpenCode's native model inventory (`opencode.models`). If a name refers to an external harness rather than an available model, report the unsupported route and follow only the user's explicit fallback. Do not send work through another harness.

## Which stage it binds to

- **The instruction names the stage.** It binds to that stage. One request may assign both stages, each to its own model.
- **It names no stage** ("use fable", "with codex"). It binds to implementation only. Say so in LFG's opening line, for example "Implementation uses the requested model; planning stays on the session model."
- **It names no stage, and guessing wrong would be costly.** When a person can answer and the instruction could credibly mean either stage, ask one question before step 1, then proceed hands-off. In a headless or `disable-model-invocation` run, never ask; bind it to implementation and say so.

## How each stage receives it

- **Planning** takes a model, passed to `ce-plan` as a `plan_model:<alias>` token beside the request, such as `plan_model:fable`. Preserve the user's explicit fallback order as routing context.
- **Implementation** needs no token. Invoke `ce-work` or, on the defect route, `ce-debug` in this session so it sees the original instruction and any fallback order. The child owns native model dispatch and the evidenced return; LFG does not run a second implementation. If the required route cannot run and the user allowed no fallback, stop.

When a child needs native subagents to honor a model assignment, delegation permission, model override permission, and remaining nesting depth are separate constraints. Leave dispatch and configured defaults to the child. Preserve the child's specific blocker or disclosed fallback; do not turn a denial, unavailable model, or exhausted depth into permission to use a different harness.

Remove every assignment from the feature request that enters planning, and otherwise leave the request unchanged. An assignment is not product content or a settled product decision, so no planning or review input carries it. Do not create an assignment from standing configuration here; each skill applies its own.
