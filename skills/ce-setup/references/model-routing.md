# Check native model routes

Read `.rocketclaw/config.yaml` and `.rocketclaw/config.local.yaml` using each consuming skill's precedence rules. Apply task/session overrides where the consuming skill accepts them. Keep the configured choices and order:

- For `plan_model` and `brainstorm_model`, match the alias or exact ID in OpenCode. Match the associated `*_effort` against that model's native variant when available.
- For optional cross-model review, honor `cross_model_review_mode` first. When enabled, use `cross_model_peer` as selection intent, and resolve `cross_model_model` and `cross_model_effort` in that family. A separate worker on the same model does not establish cross-model independence. Use `review_subagents.opencode` for ordinary reviewers and preserve compatible project/user overrides.
- For `ce-work`, keep `work_engine_mode`, the ordered `work_engine_preferences`, and `work_engine_effort` for each selected label. Prefer an exact `provider/model` ID when the user is configuring a new preference. Preserve existing harness labels as family intent; they are never commands to run a different harness.

Use a native OpenCode subagent only when the consuming skill requests one and delegation is allowed. A loaded skill's explicit dispatch request suffices under a user-or-skill delegation rule. Model selection permission and remaining nesting depth are separate. If delegation is allowed but model overrides are forbidden, suitable workers may inherit the session model where the consuming workflow permits it. Disclose unmet fixed-model, tier, or cross-model requirements. Distinguish actual permission denial, a rejected model argument, an unavailable tool, and exhausted nesting depth from the returned error. Respect the consuming skill's fallback and coverage rules.

Setup diagnoses and proposes repairs; it does not dispatch workers to test a route or launch another harness to satisfy one.
