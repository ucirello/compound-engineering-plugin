# Grounding the POV (Phase 1 machinery)

Read this before dispatching scouts. It defines how the Ground step (SKILL.md Phase 1) runs: which model each scout uses, where scratch files go, what each scout receives, which scouts run at each tier, and how grounded facts are kept apart from unconfirmed ones.

## Model Tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the project-grounding scout and the precedent-&-activity scout: search-and-quote work. Use the platform's cheapest capable model when the harness exposes a known override; otherwise inherit.
- **Generation tier** — the external-evidence researcher: web/docs retrieval and entailment checking. Use the platform's mid-tier model when a known override exists; otherwise inherit.
- **Ceiling tier** — the final assessment stays with the agent running `ce-pov`, even when another agent delegated the task to it. That agent checks whether the evidence is sufficient, weighs skeptical findings, and produces the required result. Research subagents gather evidence; they do not make this final assessment.

An explicit user model choice or active project model instruction takes precedence over the default tier as intent. Otherwise use the role's configured model and tier from `.rocketclaw/config.yaml`, `.rocketclaw/config.local.yaml`, or the applicable `config.example.yml` defaults. Check installed provider/model choices with `opencode.models` and dispatch through the native subagent tool.

**Check permissions and depth independently.** These instructions explicitly request scout delegation; under a user-or-loaded-skill rule that is sufficient. Respect an unconditional prohibition, unavailable tool, or actual denial. Model selection is separate: if only an explicit user model request permits a `model` override, omit it for a role or tier configured by the skill or project. Use the inherited model for capable scouts, retain their read budgets, and report an unmet fixed-model requirement. Never count an inherited-model scout as different-model coverage.

Verify the workspace's configured nesting limit using the OpenCode configuration discovery and precedence procedure in `cross-model-panel.md` Section 3; it does not establish remaining capacity on its own. When native dispatch cannot start, use the actual error to distinguish missing tooling, delegation denial, rejected model arguments, and depth or capacity. Confirm no scout launched before correcting a bad argument once. Respect native queueing within the run budget if available. Never retry a denial or route around nesting limits. Gather bounded scout evidence inline if dispatch is unavailable; state any ground left uncovered and lower confidence where warranted. Inline grounding cannot replace an independent panel pass.

Create the scratch dir once, and reuse the echoed path for every scout this run:

```bash
PROJECT_ROOT="<absolute path to the active project or workspace>"
LOCAL_ROOT=$(cd "$PROJECT_ROOT" && jj workspace root 2>/dev/null) || LOCAL_ROOT="$PROJECT_ROOT"
[ ! -L "$LOCAL_ROOT/.tmp" ] && mkdir -p "$LOCAL_ROOT/.tmp" || exit 1
SCRATCH_ROOT="$LOCAL_ROOT/.tmp/rocketclaw-$(id -u)"
SCOUT_ROOT="$SCRATCH_ROOT/ce-pov"
for dir in "$SCRATCH_ROOT" "$SCOUT_ROOT"; do
  [ ! -L "$dir" ] && (umask 077; mkdir -p "$dir") || exit 1
  [ ! -L "$dir" ] && [ -O "$dir" ] && [ -w "$dir" ] || exit 1
  chmod 700 "$dir" || exit 1
done
SCRATCH_DIR=$(umask 077; mktemp -d "$SCOUT_ROOT/run-XXXXXXXX") || exit 1
printf '%s\n' "$SCRATCH_DIR"
```

**Scoping applies on both paths.** Use the project's active instructions already in context. If the candidate cannot be scoped from the frame and existing context, allow one targeted root or workspace probe. This holds whether this phase dispatches scouts or resolves the facts with bounded inline reads.

**Every scout prompt carries the same context.** A fresh subagent does not inherit this conversation, so fill the persona files' `{subject}` / `{scratch-dir}` placeholders at dispatch. Pass each scout the framed question (subject + intent), the named incumbent and reversibility tier, the absolute project or workspace root, the resolved artifact root when applicable, and the private `<scratch-dir>` path, plus any user-supplied links for the external researcher. A scout seeded with only its generic persona grounds "some external thing" and can produce an empty or unfocused dossier.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

**Which scouts run depends on the tier.** For **Tier 1** (reversible), run a single combined grounding pass: seed one subagent with `references/agents/project-grounding-scout.md` covering the candidate-specific project facts (incumbent, call-sites) at a tight read budget, and one with `references/agents/external-evidence-researcher.md`. Skip the standalone precedent scout; on this tier the project-grounding scout's **prior-decision scan** (`<root>/solutions/`, ADRs, design docs) is the precedent check, so it must run. For **Tier 2/3**, dispatch all three scouts in parallel:

- **project-grounding scout** (extraction tier) — read `references/agents/project-grounding-scout.md` and seed a generic subagent with it. Run the **candidate-specific** slice fresh: the named incumbent for *this* candidate, its call-sites/footprint, incumbent-pain, exact runtime or framework constraints that materially affect compatibility, and the project/candidate/dependency license check. Do not start with generic shape discovery; the project floor (the minimum verified project evidence a verdict needs, defined in `references/method.md`) still requires a freshly verified call-site and current compatibility evidence.
- **precedent-&-activity scout** (extraction tier) — read `references/agents/precedent-activity-scout.md` and seed a generic subagent with it. Always run its **local-doc precedent pass** (`<root>/solutions/`, ADRs, design docs — file reads, no tools needed); only its tracker/PR portion depends on a reachable tracker and is skipped, with a note, when those interfaces aren't reachable. Do **not** skip the whole scout for missing tracker access; that would drop the only path that finds a prior local adopt/reject decision.
- **external-evidence researcher** (generation tier) — read `references/agents/external-evidence-researcher.md` and seed a generic subagent with it; it runs only when web tools are reachable. **Scale its brief to the tier so Tier 3's deeper workup is real, not nominal.** At **Tier 3**, seed it with a deeper brief: a wider source net, a larger read budget, and *mandatory* two-source corroboration on every claim the verdict depends on (at Tier 3 a single-source claim cannot anchor the verdict). **Tier 2** uses the persona's standard budget and its prefer-two-sources default.

**Skip work only when nothing can reach it.** Skip a scout, or a portion of one, only when it has **no reachable interface at all**. The project-grounding scout and the precedent scout's local-doc pass are file reads and always run; the tracker/PR reads and the external researcher need tools and are skipped when those tools are absent. Let a scout that loses a tool mid-run report "unavailable" itself. Never block on a missing interface. Record it and let it lower the verdict's stated confidence, or fail the external floor in Phase 2 (Verify Grounding) when the external leg is entirely absent.

**Sort every fact by where it came from** using the returned dossiers and your own bounded inline-read observations, and keep the groups separate for Phase 2 (Verify Grounding): *observed-project-facts* and *verified-external-facts* count as grounding; *conversation-claims* and *unconfirmed-assumptions* from a warm invocation do not count until a scout or a bounded inline read of the authoritative source corroborates them. Read dossiers from their paths on demand; do not pull their bulk into this context.
