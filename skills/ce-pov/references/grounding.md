# Grounding the POV (Phase 1 machinery)

Read this before dispatching scouts. It defines how the Ground step (SKILL.md Phase 1) runs: which model each scout uses, where scratch files go, what each scout receives, which scouts run at each tier, and how grounded facts are kept apart from unconfirmed ones.

## Model Tiers

Use native OpenCode subagents for scout passes requested by this skill, subject to active delegation instructions. The desired tier depends on the task:

- **Extraction tier** — the project-grounding scout and the precedent-&-activity scout: search-and-quote work. Prefer a configured capable low-cost model.
- **Generation tier** — the external-evidence researcher: web/docs retrieval and entailment checking. Prefer a configured mid-tier model.
- **Ceiling tier** — the final assessment stays with the agent running `ce-pov`, even when another agent delegated the task to it. That agent checks whether the evidence is sufficient, weighs skeptical findings, and produces the required result. Research subagents gather evidence; they do not make this final assessment.

An explicitly named model or configured role model takes precedence over the editorial tier. Discover exact eligible chat model IDs with OpenCode's model catalog. A preference in skill or project configuration does not grant permission to set the subagent tool's model parameter: override only when explicitly user-authorized and supported by the tool. Follow any stricter requirement in the tool's schema.

**When per-agent models cannot be chosen.** Inherit a suitable model and keep the read budgets. If an exact requested scout model cannot be used, record that gap; inherited work may cover evidence, but it does not fulfill the exact-model request.

When a scout launch is rejected, first check whether an agent launched and recover that session if it did. Correct a known bad argument once before launch; queue within available capacity rather than duplicating work. On a nesting error or persistent failure, record the actual constraint, gather the bounded evidence inline and lower confidence for any remaining gap. Never bypass a limit or a denial by launching a separate agent process.

Create the private scratch directory once beneath `.tmp/rocketclaw/ce-pov` in the absolute workspace or project directory. Validate each path component before creating or using it: reject symlinks, directories owned by another user, and a resolved path outside the target; the scratch parent must be writable. Confirm `.tmp/` is ignored in a JJ workspace before writing, and stop scratch-dependent work if that cannot be established. Non-JJ projects still use their local `.tmp/`; do not create an external fallback. From the absolute target root, with the verified absolute scratch parent:

```bash
SCRATCH_DIR=$(umask 077; mktemp -d "$scratch_parent/run-XXXXXXXX") || exit 1
printf '%s\n' "$SCRATCH_DIR"
```

**Scoping applies on both paths.** Use the project's active instructions already in context. If the candidate cannot be scoped from the frame and existing context, allow one targeted root or workspace probe. This holds whether this phase dispatches scouts or resolves the facts with bounded inline reads.

**Every scout prompt carries the same context.** A fresh subagent does not inherit this conversation, so fill the persona files' `{subject}` / `{scratch-dir}` placeholders at dispatch. Pass each scout the framed question (subject + intent), the named incumbent and the reversibility tier, and the resolved `<scratch-dir>` path, plus any user-supplied links for the external researcher. A scout seeded with only its generic persona grounds "some external thing" and can produce an empty or unfocused dossier.

Choose the plain general OpenCode subagent from the available agent list and supply the persona as its brief. Give it the absolute target directory and resolved artifact root when applicable. Restrict its writes to the assigned dossier under the run's scratch directory.

**Which scouts run depends on the tier.** For **Tier 1** (reversible), run a single combined grounding pass: seed one subagent with `references/agents/project-grounding-scout.md` covering the candidate-specific project facts (incumbent, call-sites) at a tight read budget, and one with `references/agents/external-evidence-researcher.md`. Skip the standalone precedent scout; on this tier the project-grounding scout's **prior-decision scan** (`<root>/solutions/`, ADRs, design docs) is the precedent check, so it must run. For **Tier 2/3**, dispatch all three scouts in parallel:

- **project-grounding scout** (extraction tier) — read `references/agents/project-grounding-scout.md` and seed a generic subagent with it. Run the **candidate-specific** slice fresh: the named incumbent for *this* candidate, its call-sites/footprint, incumbent-pain, exact runtime or framework constraints that materially affect compatibility, and the project/candidate/dependency license check. Do not start with generic shape discovery; the project floor (the minimum verified project evidence a verdict needs, defined in `references/method.md`) still requires a freshly verified call-site and current compatibility evidence.
- **precedent-&-activity scout** (extraction tier) — read `references/agents/precedent-activity-scout.md` and seed a generic subagent with it. Always run its **local-doc precedent pass** (`<root>/solutions/`, ADRs, design docs — file reads, no tools needed); only its tracker/PR portion depends on a reachable tracker and is skipped, with a note, when those interfaces aren't reachable. Do **not** skip the whole scout for missing tracker access; that would drop the only path that finds a prior local adopt/reject decision.
- **external-evidence researcher** (generation tier) — read `references/agents/external-evidence-researcher.md` and seed a generic subagent with it; it runs only when web tools are reachable. **Scale its brief to the tier so Tier 3's deeper workup is real, not nominal.** At **Tier 3**, seed it with a deeper brief: a wider source net, a larger read budget, and *mandatory* two-source corroboration on every claim the verdict depends on (at Tier 3 a single-source claim cannot anchor the verdict). **Tier 2** uses the persona's standard budget and its prefer-two-sources default.

**Skip work only when nothing can reach it.** Skip a scout, or a portion of one, only when it has **no reachable interface at all**. The project-grounding scout and the precedent scout's local-doc pass are file reads and always run; the tracker/PR reads and the external researcher need tools and are skipped when those tools are absent. Let a scout that loses a tool mid-run report "unavailable" itself. Never block on a missing interface. Record it and let it lower the verdict's stated confidence, or fail the external floor in Phase 2 (Verify Grounding) when the external leg is entirely absent.

**Sort every fact by where it came from** using the returned dossiers and your own bounded inline-read observations, and keep the groups separate for Phase 2 (Verify Grounding): *observed-project-facts* and *verified-external-facts* count as grounding; *conversation-claims* and *unconfirmed-assumptions* from a warm invocation do not count until a scout or a bounded inline read of the authoritative source corroborates them. Read dossiers from their paths on demand; do not pull their bulk into this context.
