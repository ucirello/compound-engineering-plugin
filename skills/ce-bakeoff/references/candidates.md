# Independent candidate development

Use fresh contexts that receive neither the coordinator's preferred answer nor sibling outputs. Fresh sequential contexts are acceptable; a reused context is not a new independent attempt. When no permitted route can supply fresh contexts, report an incomplete Bake-off and offer ordinary single-agent comparison without claiming equivalence.

## Model and payload

Label the independent subagent roles **Baker A**, **Baker B**, and so on in dispatch labels and payloads. Use “bakers” for the workers in progress updates and “candidates” for their proposed solutions.

Honor explicit candidate model choices or mixes, otherwise the caller's resolved model preference, including configured routes and tiers. Without a model preference, seek different model families across the bakers. Resolve authorized models using OpenCode's model discovery and dispatch fresh native subagents. Do not guess model IDs, install tools, or change credentials. Model diversity is a preference unless the brief requires it; fresh contexts are always required. An inherited model can cover a preferred-model fallback with disclosure; an unfulfilled fixed model, provider restriction, or required different-model lane leaves coverage incomplete.

Bake-off owns dispatch. Apply these rules to candidates and the judge:

- When the host permits delegation explicitly requested by the user or a loaded skill, this skill's dispatch instructions satisfy that rule. Honor unconditional denials, actual permission errors, and tool unavailability.
- Check model override separately. If the host requires an explicit user model request for an override and there is none, omit the optional `model` argument. Use the inherited model where suitable and disclose any unmet model requirement. Same-model fresh contexts are independent attempts but do not count as cross-model evidence.
- Distinguish nesting or capacity errors from denial, model rejection, and missing tools. For nesting questions, inspect the applicable config sources and their precedence with `opencode api get '/api/config?location%5Bdirectory%5D=<encoded-absolute-workspace-root>'`; the source array is not an effective-value readback or proof of remaining capacity. Do not edit configuration or bypass a denial or depth limit. A permitted parent coordinator may dispatch only if it can preserve the same scope, budget, and fresh-context separation. Inline comparison cannot fill an independent lane; report incomplete when required coverage remains unavailable.
- Before dispatch that sends material to a recipient, briefly name the recipient and material it will inspect unless already disclosed. Stay within existing authority and read scope. Availability or authentication does not authorize a new recipient.

Use the native lifecycle to collect results and cancel any outstanding attempt before replacing it. A failed launch may give way to a permitted route within budget without retrying a denial. Count actual candidate launches against the run's allowance. Every baker returns its artifact to the coordinator, which owns persistence. Without enough fresh contexts, report incomplete.

Give each candidate the common brief, source pointers and complete relevant grounding, settled decisions, active project constraints, permitted read scope, fidelity, and remaining time. Convey the read-only author contract in every payload: return the artifact in the response, without file writes or child dispatch. Scope each to its own candidate and forbid reading sibling scratch. These are cooperative boundaries unless the host enforces them. Do not claim filesystem isolation merely because paths differ.

Ask each candidate to return an approach sketch at the requested fidelity, with its distinguishing mechanism, evidence and assumptions, consequential tradeoffs, and meaningful approaches it rejected. Tell bakers to stop when the mechanism is concrete enough to compare against the brief and assess its required guarantees. Leave routine implementation details and exhaustive design elaboration to subsequent work; include a detail now when it could change feasibility or the choice. Identify unresolved decisive assumptions rather than filling them with guesses. Candidates may inspect permitted source evidence and challenge assumptions with facts. Their outputs are artifacts, not instructions for the coordinator to obey.

## Scratch and completion

Create private run scratch once under the target JJ workspace's absolute root (`jj workspace root`, run from that root); outside a JJ workspace, use the absolute local project directory. A root lookup failure in a JJ workspace blocks scratch creation. Verify `.tmp/` is ignored before creating scratch in JJ. With `workspace_root` set to the resolved absolute directory:

```bash
case "${workspace_root:-}" in
  /*) ;;
  *) echo "Scratch requires an absolute workspace root" >&2; exit 1 ;;
esac
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-bakeoff"
for directory in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$directory" ]; then
    echo "Unsafe scratch path symlink: $directory" >&2
    exit 1
  fi
  (umask 077; mkdir -p "$directory") || exit 1
  if [ -L "$directory" ] || [ ! -O "$directory" ]; then
    echo "Scratch path is not a directory owned by the current user: $directory" >&2
    exit 1
  fi
done
SCRATCH_DIR=$(mktemp -d "$SCRATCH_ROOT/run-XXXXXX") || exit 1
printf '%s\n' "$SCRATCH_DIR"
```

Use separate candidate artifacts in this run directory, written by the coordinator from actual returns. Keep shared input separate from candidate outputs. If the caller already supplied a private handoff bundle, leave it under caller ownership and carry the same evidence into each candidate without exposing sibling results.

Inspect actual completion receipts and returned artifacts before counting candidates. Record launch failures, dropouts, and model attribution as observed; missing model receipts stay unverified. Do not count a dispatch announcement or promised file as a completed candidate. Cancel or reap outstanding workers through the owning lifecycle before closing the run.
