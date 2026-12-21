# Per-stage routing carriers

A carrier is the prefix string that passes a stage assignment (which model or harness should do that stage's work) to a child skill. LFG has two routable stages, each with its own carrier. This file defines how to detect an assignment, how to resolve its scope and strength, the carrier grammar, the ordered-fallback case, how to strip routing from the feature request, and how each carrier is passed when LFG invokes the child skill.

LFG is otherwise hands-off and never stops to ask. The single question it may ask is the one in scope rule 3 below, and only on an interactive host.

## What is routable

Interpret whether the invoking conversation expresses **semantic intent to assign a pipeline stage** — planning or implementation — to a specific model or harness. This is judgment, not keyword or prompt-token matching: an explicit instruction such as "plan with fable" or "use Codex for implementation" creates an assignment, while a plain mention of Codex, Composer, Fable, or another model/harness in feature content, quoted material, comparison text, or a filename does not. Two pipeline stages are routable, each with its own carrier:

- **Planning** routes to `ce-plan` as a `plan_model:<alias>` carrier. This names the **model** that authors the plan (model elevation) and nothing else. Example aliases: `fable`, `opus`. A directive requiring a different harness for planning cannot be served; stop rather than treating the harness as a model alias. Verify the requested model and read the planning return for actual coverage.
- **Implementation** routes to `ce-work` as an `implementation_model` object (grammar below). OpenCode owns execution. A request for another harness may express a model or provider preference; preserve any actual harness requirement separately in current-task intent. A required foreign harness is an unmet requirement, even when its model is available in OpenCode.

## Resolve each directive by scope

1. **Scoped directive** — the instruction names the stage ("plan with fable", "codex for implementation", "plan fable, codex work"). Route it to that stage's carrier. Multiple scoped directives may resolve at once, each to its own stage.
2. **Unscoped directive** — a bare model/harness assignment with no stage named ("use fable", "with codex"). Bind it to the **implementation stage only**; never broaden an unscoped directive to planning or to every stage. Disclose the resolved binding in LFG's opening line before step 1 (e.g. "Routing implementation to Codex; planning stays on the session model.").
3. **Unscoped and genuinely ambiguous, human present** — ask exactly **one** upfront question to bind the stage before step 1, then proceed hands-off. Ask only when all three hold: an unscoped directive could credibly belong to more than one stage, mis-binding would be materially costly, and the host is interactive (it exposes a blocking-question tool and is not a `disable-model-invocation`/headless run). In a `disable-model-invocation`/headless run, never ask; apply the implementation default and disclose it. The default path is mandatory: LFG runs from schedulers, loops, and nested orchestrators with no user to answer, so an unresolved directive must always fall to the disclosed default rather than block.

Requirement strength is inferred from the whole instruction, not one word: "use Codex for implementation" is preference-strength (`prefer`); "only use Composer for implementation" is requirement-strength (`require`) because its meaning rejects native fallback.

## Implementation carrier grammar

When implementation resolves to one candidate, retain one transient `implementation_model` object with exactly these three fields:

- `mode`: `prefer` or `require`
- `model`: an exact OpenCode model ID confirmed in the host catalog, or `null` when no model is requested
- `source`: a caller-visible string saying where the binding came from, identifying the current LFG instruction

Resolve a bare model alias (e.g. `fable`, `opus`, `sonnet`, `haiku`) against the live OpenCode catalog. Preserve functional provider names, including `codex`, `claude`, `grok`, `cursor`, `composer`, `opencode`, `antigravity`, and `pi`, as intent; do not guess that a provider/harness name is a model ID. For unresolved preferences, pass the original intent in context for `ce-work` to resolve or disclose as unavailable; for unmet requirements, block. Never encode a requested but unresolved model as `null`. Catalog availability is separate from delegation permission, model-override permission, and remaining depth/capacity. The child skills govern those checks and native dispatch; LFG never starts a separate harness or treats a requested model as proof of actual execution.

When the implementation instruction instead names an ordered fallback list, retain the whole ordered assignment as current-task implementation intent and pass no scalar carrier. When LFG invokes `ce-work`, that still-active current-task assignment outranks configuration, and `ce-work` normalizes and preflights the candidates in order. This is context scoped to implementation, separate from plan content. If the host cannot preserve it across the invocation, stop with a routing-carrier blocker rather than silently dropping later candidates. When intake selects a route without the requested stage or carrier (for example a defect implemented by `ce-debug`), disclose that constraint before the first child invocation; stop if a requirement would go unmet.

## Sanitize product input

Remove every routing directive from the feature request that enters planning, keeping the request otherwise unchanged. Never pass the `implementation_model` object or any removed directive to `ce-plan`, `ce-doc-review`, `ce-code-review`, the settled-decisions brief, or any planning or review **product** input. The carrier is a routing instruction for one stage, not product content or a settled product decision. The `plan_model:<alias>` carrier is the one exception: it is structured routing data handed to `ce-plan` *alongside* the sanitized request, never woven into it. Do not construct a carrier from standing configuration here: when no explicit binding exists for a stage, `ce-work` and `ce-plan` each decide for themselves how to apply still-applicable session/project intent and standing per-checkout configuration.

## Pass the planning carrier at step 1

When a planning-stage directive resolved, prefix the `ce-plan` invocation with its `plan_model:<alias>` carrier. It is structured routing data beside the request, never woven into it, so `ce-plan`'s model elevation authors the plan on the chosen model even in pipeline mode.

## Pass the implementation carrier at step 2

Use `mode:return-to-caller <plan-path-from-step-1>` when no scalar transient carrier exists, including when a retained ordered current-task assignment is still active in context. When the scalar carrier exists, use `mode:return-to-caller implementation_model:<compact-json> <plan-path-from-step-1>`.

Serialize `implementation_model.{mode,model,source}` as compact JSON immediately after the `implementation_model:` prefix (for example `implementation_model:{"mode":"prefer","model":"<verified-provider/model>","source":"lfg-current-turn"}`). Keep it separate from the plan path or implementation prompt and omit it when absent. `ce-work` resolves retained current-task assignments and applicable session/project intent or standing per-checkout configuration. LFG never prompts to weaken a requirement-strength route.

The optional `implementation_run:<safe-id>` carrier is recovery-only. Never include it on the initial step-2 call. On the one evidence-reconciliation recovery, place it after the same model carrier when one existed and before the unchanged plan path or statement: `mode:return-to-caller implementation_run:<safe-id> <plan-path-from-step-1>` or `mode:return-to-caller implementation_model:<compact-json> implementation_run:<safe-id> <plan-path-from-step-1>`. A safe id matches `^[A-Za-z0-9._-]{1,128}$` and contains at least one non-period character. Reject malformed or duplicate carriers instead of launching work.
