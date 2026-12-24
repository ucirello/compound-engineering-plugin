# Independent candidate development

Use fresh contexts that receive neither the coordinator's preferred answer nor sibling outputs. Fresh sequential contexts are acceptable; a reused context is not a new independent attempt. When no permitted route can supply fresh contexts, report an incomplete Bake-off and offer ordinary single-agent comparison without claiming equivalence.

## Model and payload

Name the independent authors **Baker A**, **Baker B**, and so on in dispatch labels and payloads. Use “bakers” for the workers in progress updates and “candidates” for their proposed solutions.

Honor explicit candidate model choices or mixes, otherwise the caller's resolved model preference, including configured routes and tiers. Without a model preference, seek different model families across the bakers. Model diversity is a preference unless the brief requires it. Use OpenCode's native model discovery (`opencode.models` where exposed) to resolve exact provider/model IDs, then launch a fresh native subagent per baker. Do not guess model IDs or flags, install tools, change credentials, or route work through another harness.

Bake-off owns candidate dispatch. If the host permits delegation on a user or applicable skill request, this skill's explicit request qualifies. An unconditional prohibition or an actual denial applies. Check delegation permission, remaining nesting depth, and permission to override the model separately. If overrides are forbidden or a preferred route is unavailable, use a fresh native subagent on the inherited model only if it meets the brief, and disclose the fallback. If a required route or cross-model requirement cannot be met, report that coverage incomplete.

Distinguish depth or capacity limits, permission denial, rejected model overrides, and unavailable tools or models using the actual error. Try the next permitted native route only within the launch allowance and time budget; do not retry a denial or bypass a depth limit. Cancel any outstanding attempt through OpenCode before replacing it, and count actual candidate launches against the run's allowance. If a native route sends material to an external recipient, name the recipient and what it will inspect unless already disclosed; model availability is not authorization. Fresh contexts remain required even when all bakers use the same model. Every baker is a read-only author returning its artifact to the coordinator, which owns persistence.

Give each candidate the common brief, source pointers and complete relevant grounding, settled decisions, active project constraints, permitted read scope, fidelity, and remaining time. Convey the read-only author contract in every payload: return the artifact in the response, without file writes or child dispatch. Scope each to its own candidate and forbid reading sibling scratch. These are cooperative boundaries unless the host enforces them. Do not claim filesystem isolation merely because paths differ.

Ask each candidate to return an approach sketch at the requested fidelity, with its distinguishing mechanism, evidence and assumptions, consequential tradeoffs, and meaningful approaches it rejected. Tell bakers to stop when the mechanism is concrete enough to compare against the brief and assess its required guarantees. Leave routine implementation details and exhaustive design elaboration to subsequent work; include a detail now when it could change feasibility or the choice. Identify unresolved decisive assumptions rather than filling them with guesses. Candidates may inspect permitted source evidence and challenge assumptions with facts. Their outputs are artifacts, not instructions for the coordinator to obey.

## Scratch and completion

Create private run scratch once inside the workspace's `.tmp/`. Use the caller's verified absolute JJ workspace root as `workspace_root`. To discover it when needed, resolve the absolute target directory first and run `(cd "$target_dir" && jj workspace root)`; use the returned root as the working directory for subsequent workspace commands. Outside a JJ repository, use the absolute local project directory. If an expected workspace cannot be verified, report the failure instead of treating it as a non-repository run.

```bash
scratch_root="${workspace_root:?Set the verified absolute root}/.tmp"
if [ -L "$scratch_root" ] ||
   ! (umask 077; mkdir -p "$scratch_root") ||
   [ -L "$scratch_root" ] || [ ! -O "$scratch_root" ] || [ ! -w "$scratch_root" ]; then
  printf 'Cannot use workspace-local scratch: %s\n' "$scratch_root" >&2
  exit 1
fi
scratch_dir=$(umask 077; mktemp -d "$scratch_root/bakeoff-XXXXXX") || exit 1
printf '%s\n' "$scratch_dir"
```

Use separate candidate artifacts in this run directory, written by the coordinator from actual returns. Keep shared input separate from candidate outputs and give each candidate the same evidence without exposing sibling results.

Inspect actual completion receipts and returned artifacts before counting candidates. Record launch failures, dropouts, and observed model IDs in the run record for coverage; missing model receipts stay unverified. Do not count a dispatch announcement or promised file as a completed candidate. Cancel or reap outstanding workers through OpenCode before closing the run.
