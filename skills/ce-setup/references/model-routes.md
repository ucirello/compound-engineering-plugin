# Check native OpenCode model routes

Resolve the applicable settings from `.rocketclaw/config.local.yaml`, `.rocketclaw/config.yaml`, and the skill defaults in their documented order; `config.example.yaml` documents available settings. Preserve configured model IDs, tiers, effort, and candidate order. Legacy provider or harness labels identify the intended model family and effort; they are never instructions to launch another harness.

For each resolved route, follow [the OpenCode peer readiness check](acpx-cache-warm.md). Use its catalog results to explain available and unresolved routes in the setup summary.

At execution, use OpenCode's native subagents. Evaluate the host's actual delegation rule: an applicable skill explicitly requesting delegation satisfies a user-or-skill permission rule, but a prohibition, missing tool, or denial still applies. Separately check permission to override the model and the runtime's remaining nesting depth. If an override is prohibited, use the inherited model only where the workflow allows it and that model meets the requirements. Same-model reviewers do not fulfill a cross-model requirement. Report incomplete coverage or an unavailable fixed route rather than changing the configuration or substituting silently.
