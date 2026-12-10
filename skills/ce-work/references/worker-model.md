# Choosing the model for a native worker

Read this before dispatching the first native implementation worker. It decides the model each worker runs on. The orchestrator keeps the session model, and so does every unit that runs inline. A cross-model unit takes its model from its route, not from this file.

**Pick the intended tier per unit.** Record it in the task list. Pass a model override only when the host allows it. If override requires an explicit user model request and one is absent, omit `model` and use an inherited worker if it meets the requirement; report unmet requirements or coverage.

- **Mid-tier** when the unit's plan section settles what to build: its Files, Approach, and test scenarios leave no design choice open, and the plan lists every file the change touches. Pass the balanced mid-tier model: the host's general-purpose model one tier below its most capable one, not its smallest or fastest.
- **Session model** (no override) for every other unit: one that leaves the approach open, changes a contract other code depends on, needs debugging or investigation to find the change, or spans several subsystems. When you cannot tell which kind a unit is, it gets the session model.

Do not use a model cheaper than mid-tier. Cheaper models take more turns on multi-step work and end up costing more. When the session model is itself mid-tier or cheaper, every worker gets the session model with no override.

**Take the model name from the host, not from memory.** Use `opencode.models` and the models the native dispatch tool accepts. Use a tier alias only if the tool documents it; otherwise omit the override. An inherited worker may be a separate reviewer or author, but does not prove a different model ran.

When the tool and host allow a reasoning-effort override, request the session's effort together with the model. When unavailable, disclose any unmet required effort instead of assuming it carried over.

If the user's or project's active instructions or the live prompt name a model for this subagent, preserve it as the requested model instead of the default tier above. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. Both remain subject to host model-selection permissions.

**No model selector.** On a host whose subagent tool takes no model or custom-agent selector, omit the override and let every worker inherit the session model. Naming a model in the worker's prompt does not change the model it runs on.

**Rejected model argument.** When a model/effort argument is rejected before launch, the single correction in `execution-strategy.md` may omit the override only if delegation remains allowed and the inherited model satisfies the unit's requirements. Mention the rejection in the run summary. A delegation denial or depth/capacity limit is separate and cannot be corrected by changing models.

**Escalate once on reasoning, not on environment.** Escalate when a mid-tier worker reports it could not work out how to build the unit, or when its change fails verification and the failure is not caused by a missing credential, tool, service, or other fact outside the code. Retire that worker without sending it a correction, and give the unit to one fresh worker on the session model. That worker starts from the first worker's changes in the workspace and gets the unit packet plus what the first worker reported. It may undo those changes within the unit's files. A step the first worker held because the environment blocked it is not a reason to escalate.
