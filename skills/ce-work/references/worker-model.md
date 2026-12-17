# Choosing the model for a native worker

Read this before dispatching the first implementation worker. The orchestrator and inline units use the session model. A qualified binding in `references/execution-engines.md` takes precedence over the default tiers below.

**Pick the tier per unit, from the unit itself.** Decide it while you plan the wave and record it with the unit in the task list, so each dispatch passes the tier you chose for that unit.

- **Mid-tier** when the unit's plan section settles what to build: its Files, Approach, and test scenarios leave no design choice open, and the plan lists every file the change touches. Pass the balanced mid-tier model: the host's general-purpose model one tier below its most capable one, not its smallest or fastest.
- **Session model** (no override) for every other unit: one that leaves the approach open, changes a contract other code depends on, needs debugging or investigation to find the change, or spans several subsystems. When you cannot tell which kind a unit is, it gets the session model.

Do not use a model cheaper than mid-tier. Cheaper models take more turns on multi-step work and end up costing more. When the session model is itself mid-tier or cheaper, every worker gets the session model with no override.

**Take the model name from OpenCode's native catalog.** Use model discovery and the subagent tool's supported selectors. Pass a model override only when host permission allows it; where explicit user selection is required, omit the selector and disclose any unmet pinned or configured lane. Configured role models remain authoritative over the default tier.

When the dispatch tool takes a reasoning effort, pass one together with the model. A model passed without an effort runs at that model's default effort, which can be much lower than the session's. Pass the session's own effort.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**No model selector.** On a host whose subagent tool takes no model or custom-agent selector, omit the override and let every worker inherit the session model. Naming a model in the worker's prompt does not change the model it runs on.

**Refused model.** For a genuine pre-launch model/effort argument rejection, one dispatch with no override is allowed only when the eligible native fallback preserves the unit's requirements and any required independence. Report the requested and actual models separately. No retry bypasses a permission denial; a real agent-limit error follows the separate depth/capacity rule. Same-model independence cannot fulfill a distinct-model requirement.

**Escalate once on reasoning, not on environment.** Escalate when a mid-tier worker reports it could not work out how to build the unit, or when its change fails verification and the failure is not caused by a missing credential, tool, service, or other fact outside the code. Retire that worker without sending it a correction, and give the unit to one fresh worker on the session model. That worker starts from the first worker's changes in the workspace and gets the unit packet plus what the first worker reported. It may undo those changes within the unit's files. A step the first worker held because the environment blocked it is not a reason to escalate.
