# Grounding the POV (Phase 1 machinery)

Read this before dispatching scouts. It defines how the Ground step (SKILL.md Phase 1) runs: which model each scout uses, where scratch files go, what each scout receives, which scouts run at each tier, and how grounded facts are kept apart from unconfirmed ones.

## Model Tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the project-grounding scout and the precedent-&-activity scout: search-and-quote work. Use the cheapest capable model when OpenCode allows model overrides; otherwise inherit.
- **Generation tier** — the external-evidence researcher: web/docs retrieval and entailment checking. Use a mid-tier model when OpenCode allows model overrides; otherwise inherit.
- **Ceiling tier** — the final assessment stays with the agent running `ce-pov`, even when another agent delegated the task to it. That agent checks whether the evidence is sufficient, weighs skeptical findings, and produces the required result. Research subagents gather evidence; they do not make this final assessment.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

Use `opencode.models` to resolve available overrides to exact provider/model IDs and supported variants. Delegation and model overrides are separate permissions: this skill explicitly requests the scouting calls below when OpenCode allows user- or skill-requested delegation. Where overrides are unavailable or disallowed, use the inherited model when sufficient and keep the read budgets. Disclose a fixed model requirement that inheritance cannot satisfy instead of silently replacing it.

When a scout dispatch fails, check whether an agent launched. Correct a pre-launch argument error once. Distinguish delegation denial, exhausted nesting depth, capacity, model rejection and missing tools using the observed diagnostic. Use the native queue where available for capacity. If dispatch cannot proceed, gather the scout's bounded evidence inline where authorized; identify any coverage still missing and apply the evidence floor. Never route around permission or depth limits through another harness, shell-launched agents, or direct provider calls.

For nested skill dispatch, RocketClaw's OpenCode V2 installation needs an effective `experimental.subagent_depth` of at least `3` in the consuming environment. When diagnosing a depth blocker, use `opencode debug paths` or `opencode debug paths config` to find the active user config. The installation prerequisite is to merge the depth field into the existing `~/.config/opencode/opencode.json` or `.jsonc`, preserving higher values, sibling fields and all unrelated settings. Do not create a competing config or lower the setting through a higher-precedence config. Package defaults do not set consumer depth. Do not edit settings as a dispatch retry.

Resolve the absolute JJ workspace root, or use the absolute project folder when there is no JJ workspace. Run commands with that absolute cwd. Create scratch once and reuse the echoed path for every scout. In a JJ workspace, keep the local `.tmp/` ignored; if scratch is unavailable, keep bounded evidence in context and report outputs you cannot write. Don't use a system temporary directory.

```bash
umask 077
workspace_root="$(pwd -P)" || exit 1
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$workspace_root/.tmp/rocketclaw/ce-pov"; do
  if [ -L "$dir" ]; then
    printf 'Unsafe scratch symlink: %s\n' "$dir" >&2
    exit 1
  fi
  mkdir -p "$dir" || exit 1
  if [ -L "$dir" ] || [ ! -O "$dir" ] || [ ! -w "$dir" ]; then
    printf 'Scratch is not a writable directory owned by the current user: %s\n' "$dir" >&2
    exit 1
  fi
done
mktemp -d "$workspace_root/.tmp/rocketclaw/ce-pov/run-XXXXXXXX"
```

**Scoping applies on both paths.** Use the project's active instructions already in context. If the candidate cannot be scoped from the frame and existing context, allow one targeted root or workspace probe. This holds whether this phase dispatches scouts or resolves the facts with bounded inline reads.

**Every scout prompt carries the same context.** A fresh subagent does not inherit this conversation, so fill the persona files' `{subject}` / `{scratch-dir}` placeholders at dispatch. Pass each scout the absolute workspace or project root and allowed read scope, the framed question (subject + intent), the named incumbent and the reversibility tier, and the resolved `<scratch-dir>` path, plus any user-supplied links for the external researcher. When there is no safe scratch directory, ask for a bounded return instead of a dossier path. A scout seeded with only its generic persona grounds "some external thing" and can produce an empty or unfocused dossier.

Use OpenCode's native subagent tool. A fresh generic subagent takes its brief from the filled persona prompt. If the tool requires an agent name, use the available generic agent; never choose a specialist whose role, format, or tool limits would replace or narrow the brief.

**Which scouts run depends on the tier.** For **Tier 1** (reversible), run a single combined grounding pass: seed one subagent with `references/agents/project-grounding-scout.md` covering the candidate-specific project facts (incumbent, call-sites) at a tight read budget, and one with `references/agents/external-evidence-researcher.md`. Skip the standalone precedent scout; on this tier the project-grounding scout's **prior-decision scan** (`<root>/solutions/`, ADRs, design docs) is the precedent check, so it must run. For **Tier 2/3**, dispatch all three scouts in parallel:

- **project-grounding scout** (extraction tier) — read `references/agents/project-grounding-scout.md` and seed a generic subagent with it. Run the **candidate-specific** slice fresh: the named incumbent for *this* candidate, its call-sites/footprint, incumbent-pain, exact runtime or framework constraints that materially affect compatibility, and the project/candidate/dependency license check. Do not start with generic shape discovery; the project floor (the minimum verified project evidence a verdict needs, defined in `references/method.md`) still requires a freshly verified call-site and current compatibility evidence.
- **precedent-&-activity scout** (extraction tier) — read `references/agents/precedent-activity-scout.md` and seed a generic subagent with it. Always run its **local-doc precedent pass** (`<root>/solutions/`, ADRs, design docs — file reads, no tools needed); only its tracker/PR portion depends on a reachable tracker and is skipped, with a note, when those interfaces aren't reachable. Do **not** skip the whole scout for missing tracker access; that would drop the only path that finds a prior local adopt/reject decision.
- **external-evidence researcher** (generation tier) — read `references/agents/external-evidence-researcher.md` and seed a generic subagent with it; it runs only when web tools are reachable. **Scale its brief to the tier so Tier 3's deeper workup is real, not nominal.** At **Tier 3**, seed it with a deeper brief: a wider source net, a larger read budget, and *mandatory* two-source corroboration on every claim the verdict depends on (at Tier 3 a single-source claim cannot anchor the verdict). **Tier 2** uses the persona's standard budget and its prefer-two-sources default.

**Skip work only when nothing can reach it.** Skip a scout, or a portion of one, only when it has **no reachable interface at all**. The project-grounding scout and the precedent scout's local-doc pass are file reads and always run; the tracker/PR reads and the external researcher need tools and are skipped when those tools are absent. Let a scout that loses a tool mid-run report "unavailable" itself. Never block on a missing interface. Record it and let it lower the verdict's stated confidence, or fail the external floor in Phase 2 (Verify Grounding) when the external leg is entirely absent.

**Sort every fact by where it came from** using the returned dossiers and your own bounded inline-read observations, and keep the groups separate for Phase 2 (Verify Grounding): *observed-project-facts* and *verified-external-facts* count as grounding; *conversation-claims* and *unconfirmed-assumptions* from a warm invocation do not count until a scout or a bounded inline read of the authoritative source corroborates them. Read dossiers from their paths on demand; do not pull their bulk into this context.
