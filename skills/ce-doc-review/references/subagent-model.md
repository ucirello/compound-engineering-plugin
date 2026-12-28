# Choosing the model for a spawned subagent

Keep the orchestrator's session model. For local reviewers, the live model request wins over the active project's instructions, then the configured role model, then the tier in `references/dispatch.md`. Resolve models and variants from the native host catalog. These preferences apply only when the host authorizes choosing a model for this dispatch.

Read `review_subagents` from `<workspace-root>/.rocketclaw/config.local.yaml` then `config.yaml`, using the absolute JJ workspace root. Skip missing files. A present map, including an empty map, replaces the entire key. Use only the `opencode` entry, whose `model` and `effort` fields are optional strings. Missing fields retain defaults. Do not pass effort through an unsupported parameter.

Permission to delegate and permission to pick a model are separate. This skill asks for delegation; follow the host policy on whether a skill request is sufficient. If model selection requires the user to request a specific model, a skill preference or a checkout pin does not authorize the override. Omit model and effort and use a suitable inherited model for local coverage. Record any unmet configured or requested pin in Coverage. Inheritance is still a separate review context when a native child actually ran.

When a supported local override is refused as unavailable, retry once with the inherited model if the review permits that fallback. Record the observed reason and any offered choices. Never treat capacity, a nesting limit, or a permission denial as model refusal. Cross-model fixed routes use their own rules; inherited local coverage cannot fill an unmet route or verify cross-model independence.
