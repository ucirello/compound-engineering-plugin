# Choosing the model for a native worker

Read this before dispatching the first native implementation worker. It decides the model each worker runs on. The orchestrator keeps the session model, and so does every unit that runs inline. A cross-model unit takes its model from its route, not from this file.

**Pick the intended tier per unit, from the unit itself.** Record it in the task list and pass a selector only when the host permits it.

- **Mid-tier** when the unit's plan section settles what to build: its Files, Approach, and test scenarios leave no design choice open, and the plan lists every file the change touches. Prefer the host's general-purpose model one tier below its most capable one.
- **Session model** (no override) for every other unit: one that leaves the approach open, changes a contract other code depends on, needs debugging or investigation to find the change, or spans several subsystems. When you cannot tell which kind a unit is, it gets the session model.

Do not use a model cheaper than mid-tier. Cheaper models take more turns on multi-step work and end up costing more. When the session model is itself mid-tier or cheaper, every worker gets the session model with no override.

**Take the model name from OpenCode.** Check the model inventory (`opencode.models` when exposed or `opencode models`) and the native dispatch tool's accepted selectors. Delegation permission does not authorize a model override. When the host requires explicit user model authorization, configuration and project tiers express intent only; omit the selector without that authorization and use suitable inheritance. Disclose unmet intent instead of claiming a different model ran.

When a permitted override supports a reasoning variant, prefer the session's own effort at that model's supported variant. If the tool takes no variant, report the model default rather than claiming the session effort.

Resolve a requested model from user, project and active task instructions before the configured role model or default tier. Apply that choice only with actual model-selection permission and an available selector.

**No model selector.** On a host whose subagent tool takes no model or custom-agent selector, omit the override and let every worker inherit the session model. Naming a model in the worker's prompt does not change the model it runs on.

**Refused model.** For a model/effort argument rejected before launch, correct once with inheritance if it satisfies the unit contract, and report the rejection. An actual permission denial, exhausted nesting depth, capacity limit, and missing tool are different outcomes; use the execution strategy's permitted remedies and never bypass the host.

**Escalate once on reasoning, not on environment.** Escalate when a mid-tier worker reports it could not work out how to build the unit, or when its change fails verification and the failure is not caused by a missing credential, tool, service, or other fact outside the code. Retire that worker without sending it a correction, and give the unit to one fresh worker on the session model. That worker starts from the first worker's changes in the workspace and gets the unit packet plus what the first worker reported. It may undo those changes within the unit's files. A step the first worker held because the environment blocked it is not a reason to escalate.
