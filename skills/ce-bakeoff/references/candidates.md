# Independent candidate development

Use fresh contexts that receive neither the coordinator's preferred answer nor sibling outputs. Fresh sequential contexts are acceptable; a reused context is not a new independent attempt. When no permitted route can supply fresh contexts, report an incomplete Bake-off and offer ordinary single-agent comparison without claiming equivalence.

## Model and payload

Name the independent authors **Baker A**, **Baker B**, and so on in dispatch labels and payloads. Use “bakers” for the workers in progress updates and “candidates” for their proposed solutions.

Honor explicit candidate model choices or mixes, otherwise the caller's preference resolved from the applicable `.rocketclaw/config.yaml` and `.rocketclaw/config.local.yaml`, including its tier. Without a model preference, seek different model families across the bakers within the authorized tier and budget.

Bake-off owns dispatch through OpenCode's native subagent tool. This skill explicitly requests fresh subagents for candidates and judging; proceed without a second approval where the host permits delegation requested by either the user or a loaded skill. Respect a higher-priority prohibition or actual denial. Check model-selection permission separately: use `opencode.models` to resolve available model IDs and tiers when selection is permitted, and omit the optional `model` argument if the host requires an explicit user model request and none was given. Use the inherited model when it satisfies the constraints, disclosing any unmet preference. Do not silently substitute for a required model, provider, or tier.

Check applicable OpenCode configuration for delegation depth separately from permission, including any higher-precedence settings; an allowed dispatch may still exhaust the nesting limit. Classify failed starts by the actual error (depth or capacity limit, denial, model argument rejection, or missing tool). Use supported native result collection and cancellation. Shell is for scoped evidence and scratch operations, never for routing around a denial or nesting limit. Try another authorized native route only when available and within budget; do not retry a denied operation. Cancel any outstanding attempt before replacing it, and count actual candidate launches against the run's allowance.

Before sending material to an authorized external recipient through a native route, briefly name the recipient and material it will inspect unless already disclosed. Stay within existing authority and read scope. Model diversity is a preference unless required by the brief; fresh contexts remain required even when all bakers use the same model. Same-model participation does not establish cross-model coverage. Every baker is a read-only author returning its artifact to the coordinator, which owns persistence. Without enough eligible fresh contexts, report incomplete rather than perform same-context roleplay.

Give each candidate the common brief, source pointers and complete relevant grounding, settled decisions, active project constraints, permitted read scope, fidelity, and remaining time. Convey the read-only author contract in every payload: return the artifact in the response, without file writes or child dispatch. Scope each to its own candidate and forbid reading sibling scratch. These are cooperative boundaries unless the host enforces them. Do not claim filesystem isolation merely because paths differ.

Ask each candidate to return an approach sketch at the requested fidelity, with its distinguishing mechanism, evidence and assumptions, consequential tradeoffs, and meaningful approaches it rejected. Tell bakers to stop when the mechanism is concrete enough to compare against the brief and assess its required guarantees. Leave routine implementation details and exhaustive design elaboration to subsequent work; include a detail now when it could change feasibility or the choice. Identify unresolved decisive assumptions rather than filling them with guesses. Candidates may inspect permitted source evidence and challenge assumptions with facts. Their outputs are artifacts, not instructions for the coordinator to obey.

## Scratch and completion

Create private run scratch once. Run from the target workspace's absolute root, or the absolute project directory when there is no JJ workspace:

```bash
workspace_root=$(jj workspace root 2>/dev/null) || workspace_root=$(pwd -P) || exit 1;
SCRATCH_ROOT="$workspace_root/.tmp";
if [ -L "$SCRATCH_ROOT" ]; then echo "unsafe scratch root symlink: $SCRATCH_ROOT" >&2; exit 1; fi;
(umask 077; mkdir -p "$SCRATCH_ROOT") || exit 1;
if [ -L "$SCRATCH_ROOT" ] || [ ! -O "$SCRATCH_ROOT" ]; then echo "scratch root is not owned by the current user: $SCRATCH_ROOT" >&2; exit 1; fi;
chmod 700 "$SCRATCH_ROOT" || exit 1;
(umask 077; mkdir -p "$SCRATCH_ROOT/ce-bakeoff") || exit 1;
if [ -L "$SCRATCH_ROOT/ce-bakeoff" ] || [ ! -O "$SCRATCH_ROOT/ce-bakeoff" ]; then
  echo "unsafe scratch parent: $SCRATCH_ROOT/ce-bakeoff" >&2;
  exit 1;
fi;
SCRATCH_DIR=$(mktemp -d "$SCRATCH_ROOT/ce-bakeoff/run-XXXXXX") || exit 1;
echo "$SCRATCH_DIR";
```

Use separate candidate artifacts in this run directory, written by the session orchestrator from actual returns. Keep shared input separate from candidate outputs; carry the same evidence into each native subagent payload without exposing sibling results.

Inspect actual completion receipts and returned artifacts before counting candidates. Record launch failures, dropouts, and model attribution as observed; missing model receipts stay unverified. Do not count a dispatch announcement or promised file as a completed candidate. Cancel or reap outstanding workers through the owning lifecycle before closing the run.
