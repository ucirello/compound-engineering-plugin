# Native OpenCode delegation

Use fresh generic OpenCode subagents for the passes this skill explicitly requests. Under a host rule permitting user- or skill-requested delegation, the dispatch instructions in this skill satisfy that rule without further approval. Do not bypass an unconditional prohibition, a missing tool or an actual denial.

Model choice is a separate permission. Preserve explicit model choices, configured role routes and tiers as intent; look up exact supported models with `opencode.models` when available or the supported `opencode models` command. Omit the optional model argument when the host does not authorize an override. A suitable inherited model can still perform a delegated pass. Report a fixed route that cannot be served or an unsatisfied different-model requirement as incomplete. Separate same-model reviewers do not establish cross-model independence.

Check the actual dispatch result for nesting-depth or capacity exhaustion separately from missing tools, permission denials and model-argument rejections. Correct a pre-launch argument error once if allowed. Queue work for temporary capacity limits; do not retry denied work or bypass exhausted nesting through shell or another harness. Use inline or coordinator fallback only where the calling step permits it, identify missing passes and never claim independent coverage for inline work.
