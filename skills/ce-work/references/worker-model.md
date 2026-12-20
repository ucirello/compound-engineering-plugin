# Choosing the model for a native worker

Read this before dispatching the first native implementation worker. It decides the model each worker runs on. The orchestrator keeps the session model, and so does every unit that runs inline. A cross-model unit takes its model from its route, not from this file.

**Pick the tier per unit, from the unit itself.** Decide it while you plan the wave and record it with the unit in the task list, so each dispatch passes the tier you chose for that unit.

- **Mid-tier** when the unit's plan section settles what to build: its Files, Approach, and test scenarios leave no design choice open, and the plan lists every file the change touches. Pass the balanced mid-tier model: the host's general-purpose model one tier below its most capable one, not its smallest or fastest.
- **Session model** (no override) for every other unit: one that leaves the approach open, changes a contract other code depends on, needs debugging or investigation to find the change, or spans several subsystems. When you cannot tell which kind a unit is, it gets the session model.

Do not use a model cheaper than mid-tier. Cheaper models take more turns on multi-step work and end up costing more. When the session model is itself mid-tier or cheaper, every worker gets the session model with no override.

**Take the model name from OpenCode.** Discover models through `opencode.models` or `opencode models`, and use only a selector the native subagent tool accepts. A discovered model is not permission to select it. If an explicit user model request is required by host policy, configured roles, project preferences, and this skill's default tier do not satisfy that requirement. Use a suitable inherited model and record an unmet tier or pin; inherited execution does not satisfy a fixed different-model route.

When an override is permitted and the dispatch tool supports it, preserve the session's reasoning effort for the selected tier. If the tool cannot preserve a required effort, report that instead of silently changing it.

If the user's or project's active instructions or the live prompt name a model, that is the intended model instead of the default tier. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. Resolve all of those choices within the actual override permission and supported selectors.

**No model selector.** On a host whose subagent tool takes no model or custom-agent selector, omit the override and let every worker inherit the session model. Naming a model in the worker's prompt does not change the model it runs on.

**Rejected model argument.** For a non-denial pre-launch argument rejection, correct the call at most once by omitting the override when suitable. Never retry a denied action or try a different override. Name unmet model/effort intent in the run summary and use the separate nesting/capacity handling in `references/execution-strategy.md`.

**Escalate once on reasoning, not on environment.** Escalate when a mid-tier worker reports it could not work out how to build the unit, or when its change fails verification and the failure is not caused by a missing credential, tool, service, or other fact outside the code. Retire that worker without sending it a correction, and give the unit to one fresh worker on the session model. That worker starts from the first worker's changes in the workspace and gets the unit packet plus what the first worker reported. It may undo those changes within the unit's files. A step the first worker held because the environment blocked it is not a reason to escalate.
