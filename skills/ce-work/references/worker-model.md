# Choosing the model for a native worker

Read this before dispatching the first native implementation worker. It decides the model each worker runs on. The orchestrator keeps the session model, and so does every unit that runs inline. A cross-model unit takes its model from its route, not from this file.

**Pick the tier per unit, from the unit itself.** Decide it while you plan the wave and record it with the unit in the task list, so each dispatch passes the tier you chose for that unit.

- **Mid-tier** when the unit's plan section settles what to build: its Files, Approach, and test scenarios leave no design choice open, and the plan lists every file the change touches. Pass the balanced mid-tier model: the host's general-purpose model one tier below its most capable one, not its smallest or fastest.
- **Session model** (no override) for every other unit: one that leaves the approach open, changes a contract other code depends on, needs debugging or investigation to find the change, or spans several subsystems. When you cannot tell which kind a unit is, it gets the session model.

Do not use a model cheaper than mid-tier. Cheaper models take more turns on multi-step work and end up costing more. When the session model is itself mid-tier or cheaper, every worker gets the session model with no override.

**Take the model name from the host, not from memory.** Use `opencode.models` to find the provider/model ID and available variants, then verify the native subagent supports and permits that selection. Do not infer permission from discovery or copy a model name from an earlier session. If the host requires an explicit user request for an override, honor it even when a project, skill, or configuration specifies a tier.

When permission and the native subagent's selector permit passing effort with the model, pass the session's own effort. An explicit override without effort can run at that model's default effort.

When model selection is permitted, a model explicitly requested for this subagent by applicable user or project instructions takes precedence over the default tier. Without such an instruction, a model configured for its role takes precedence over the default tier. If the host forbids the selector, retain the requested model as intent and omit the override; report any requirement the inherited model cannot meet.

**No model selector.** On a host whose subagent tool takes no model or custom-agent selector, omit the override and let every worker inherit the session model. Naming a model in the worker's prompt does not change the model it runs on.

**Refused model.** After a confirmed pre-launch model/effort rejection, make the one allowed correction by omitting the override only if inheritance can satisfy that unit's requirements. Mention the rejection in the run summary. A denial of delegation or a nesting/capacity limit is distinct and follows `references/execution-strategy.md`; never retry a denied action or treat same-model workers as cross-model evidence.

**Escalate once on reasoning, not on environment.** Escalate when a mid-tier worker reports it could not work out how to build the unit, or when its change fails verification and the failure is not caused by a missing credential, tool, service, or other fact outside the code. Retire that worker without sending it a correction, and give the unit to one fresh worker on the session model. That worker starts from the first worker's changes in the workspace and gets the unit packet plus what the first worker reported. It may undo those changes within the unit's files. A step the first worker held because the environment blocked it is not a reason to escalate.
