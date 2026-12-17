# Check native model route readiness

Offer this once when setup finds a configured distinct model route or the user asks about one. Explain what they get: a check of whether their exact review, planning, or implementation model is advertised by the active OpenCode session. With approval, inspect the native model catalog and any variant information it exposes. Catalog discovery may contact the configured provider. It does not run a model, submit repository content, change configuration, or install anything.

Ask with the blocking question tool. If the user declines, or the run is non-interactive, do not query the catalog as an extra diagnostic; report that readiness was not checked. If the user expressly requested the readiness check, that request is authorization to inspect the catalog. Do not ask for a second approval for the same check.

On approval:

1. Resolve only the configured or requested routes from live instructions and the appropriate `.rocketclaw/config.local.yaml` and `config.yaml` layers. Check exact native identities and requested variants; a similar name does not satisfy a configured pin.
2. Use OpenCode's native model discovery tool or catalog. If only part of the catalog is available, report that limitation. Keep catalog discovery separate from the observed delegation depth sources and from actual host permission to spawn or set a model.
3. For each requested route, report whether the exact model and requested variant were advertised, unavailable, or unverified. Name a specific discovery failure if one occurred. Advertised models are not proof that a first task can authenticate, that overrides are allowed, or that there is depth/capacity left. A missing or denied model tool does not authorize a shell workaround or another harness. Do not try a substitute or call a model to warm it.
