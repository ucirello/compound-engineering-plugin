# Choosing the model for a native reviewer

Check three separate controls before dispatch:

1. **Delegation permission.** Use the OpenCode native `subagent` tool only when the parent's effective `subagent` permission allows the chosen agent ID. If a grant is needed, follow the native approval flow. The child uses its own permissions.
2. **Nesting depth.** Users must merge `"experimental": { "subagent_depth": 3 }` into their user-level OpenCode configuration, preserving unrelated settings and any higher existing value. The package's config does not configure a consuming project. This limit governs how far native delegation can nest from the current session. It is independent of the document's lite/full review and reviewer reasoning effort.
3. **Model override permission and capability.** Use only override fields exposed and permitted by the native tool. Resolve requested `provider/model` and reasoning variant against the OpenCode model catalog. A delegation grant does not authorize a model override. An already configured neutral OpenCode subagent with exactly the requested `agents.<id>.model` (`provider/model#variant`) can provide the route when no per-call override is available. If an ordinary reviewer cannot obtain its requested override, report that precisely and use the inherited session model if delegation is still allowed. A cross-model reviewer requires its resolved route and never falls back to inheritance.

Use the live user instruction, then active project instructions, then the checkout's `review_subagents.opencode` entry. Its optional `model` and `effort` fields apply to every ordinary reviewer, including lite and focused verification. An unspecified field inherits the configured native default. The dispatch tier is a preference only when a configured model is available for that role; never invent model IDs or hardcode replacements. If a requested override is refused, one ordinary-review attempt may omit it and inherit; name the refused override and resulting coverage. Capacity rejection is handled by the queue.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two workspace files.**

- Read `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml`. Locate the root with `jj root` from the absolute target workspace or document directory. Skip missing files; a document outside a workspace can still be reviewed using native defaults.
- Use the first active value. For scalars, empty is unset and an invalid value continues to the next layer, then the default. A present list or map, including an empty one, replaces the whole key. Ignore non-string `model` and `effort` fields.
- Read `docs_root` from `config.yaml` only. Packs have their own concatenation rule.
<!-- ce-config-layers:end -->
