# Independent candidate development

Use fresh contexts that receive neither the coordinator's preferred answer nor sibling outputs. Fresh sequential contexts are acceptable; a reused context is not a new independent attempt. When no permitted route can supply fresh contexts, report an incomplete Bake-off and offer ordinary single-agent comparison without claiming equivalence.

## Model and payload

Name the independent authors **Baker A**, **Baker B**, and so on in dispatch labels and payloads. Use “bakers” for the workers in progress updates and “candidates” for their proposed solutions.

Honor explicit candidate model choices or mixes, otherwise the caller's resolved model preference, including the caller's applicable RocketClaw configuration. Without a model preference, seek different model families across the bakers. Use `opencode.models` to resolve authorized choices to exact model IDs, then launch OpenCode native subagents in fresh contexts. A preferred model may fall back to the inherited model in a fresh agent when it satisfies the run's requirements; disclose the fallback. Required model or provider restrictions remain binding. If a required route is unavailable, report the unmet coverage and mark the result incomplete.

Bake-off explicitly requests fresh native candidate and judge subagents. Where the host allows delegation requested by the user or an applicable skill, this request suffices; respect any higher-priority prohibition or actual denial. Model overrides have separate permission: if the host requires an explicit user request to override a model and none was given, omit the `model` argument. Delegate on the inherited model if it meets the contract; retain and disclose any fixed routing requirement it cannot satisfy.

Check OpenCode's effective `experimental.subagent_depth` separately from permissions and account for the current nesting level. If needed, inspect configuration sources for the absolute workspace using OpenCode's authenticated `/api/config` location query, and apply their precedence; the response lists sources, not live capacity. Use actual launch errors to distinguish depth or capacity exhaustion, permission denial, model rejection, and a missing subagent tool. Serialize capacity-limited launches where possible. Use the next permitted native route within budget when it can satisfy the contract. Do not retry a denied operation or route around a restriction through shell or another harness; use shell only for scoped support work such as configuration inspection or run scratch. Cancel any outstanding attempt before replacing it, and count actual candidate launches against the run's allowance.

Before dispatch to a different provider, verify the recipient and read scope are already authorized and briefly name who receives what unless already disclosed. Model availability does not authorize a new recipient. Fresh contexts remain required even when all bakers use the same model; their work demonstrates independent attempts, not cross-model coverage. Every baker is a read-only author returning its artifact to the coordinator, which owns persistence. Without enough fresh contexts through a permitted route, report incomplete rather than perform same-context roleplay.

Give each candidate the common brief, source pointers and complete relevant grounding, settled decisions, active project constraints, permitted read scope, fidelity, and remaining time. Convey the read-only author contract in every payload: return the artifact in the response, without file writes or child dispatch. Scope each to its own candidate and forbid reading sibling scratch. These are cooperative boundaries unless the host enforces them. Do not claim filesystem isolation merely because paths differ.

Ask each candidate to return an approach sketch at the requested fidelity, with its distinguishing mechanism, evidence and assumptions, consequential tradeoffs, and meaningful approaches it rejected. Tell bakers to stop when the mechanism is concrete enough to compare against the brief and assess its required guarantees. Leave routine implementation details and exhaustive design elaboration to subsequent work; include a detail now when it could change feasibility or the choice. Identify unresolved decisive assumptions rather than filling them with guesses. Candidates may inspect permitted source evidence and challenge assumptions with facts. Their outputs are artifacts, not instructions for the coordinator to obey.

## Scratch and completion

Create private run scratch once under `.tmp/rocketclaw/ce-bakeoff` in the existing workspace. Resolve the workspace root with `jj workspace root` from the active absolute project directory; in a project without JJ, use its absolute project root and local `.tmp/`. If root discovery fails in a JJ project, resolve the error before creating scratch. Set `workspace_root` to the verified absolute root, then use:

```bash
(
    cd "$workspace_root" || exit 1
    umask 077
    for dir in .tmp .tmp/rocketclaw .tmp/rocketclaw/ce-bakeoff; do
        if [ -L "$dir" ]; then
            printf 'Unsafe scratch path: %s/%s\n' "$workspace_root" "$dir" >&2
            exit 1
        fi
        mkdir -p "$dir" || exit 1
        if [ -L "$dir" ] || [ ! -O "$dir" ] || [ ! -w "$dir" ]; then
            printf 'Scratch path must be owned and writable: %s/%s\n' "$workspace_root" "$dir" >&2
            exit 1
        fi
    done
    mktemp -d "$workspace_root/.tmp/rocketclaw/ce-bakeoff/run-XXXXXX"
)
```

Use the returned path for all run scratch, including diagnostics. If no safe local scratch can be created, report the blocker. Keep shared input separate from candidate artifacts, which the coordinator writes from actual returns. When the caller supplies a private handoff bundle, leave its lifecycle with the caller; carry the same evidence into each candidate without exposing sibling results.

Inspect actual completion receipts and returned artifacts before counting candidates. Record launch failures, dropouts, and model attribution as observed; missing model receipts stay unverified. Do not count a dispatch announcement or promised file as a completed candidate. Cancel or reap outstanding workers through the owning lifecycle before closing the run.
