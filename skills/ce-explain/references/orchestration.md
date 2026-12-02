# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use OpenCode's cheapest capable model when permitted to select one; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

The user's or project's active instructions or live prompt can name a model by tier, by prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for the scout's role takes precedence over the default tier. Resolve the intended model with `opencode.models` when needed. Pass a model override to the native subagent only when host policy permits it; if an explicit user model request is required, project configuration alone does not authorize an override.

**Degradation rule.** These scout dispatch instructions satisfy a host rule allowing delegation when the user or a loaded skill requests it. Respect actual prohibitions. When per-agent models cannot be selected, dispatch on a suitable inherited model, keep the read budgets, and disclose any unmet model requirement. Retry a transient concurrency or active-agent-limit error after a slot frees. Distinguish an exhausted nesting limit, delegation denial, rejected model override, and absent tool using the actual error. If only an optional override is rejected, use a suitable inherited model. If delegation is unavailable or a corrected launch still fails, run that scout's work inline with the same budgets and disclose the reason in one line.

Use OpenCode's native subagent tool with a generic agent such as General when available. Use only an agent name exposed by the tool. Supply the complete scout brief in the prompt; a specialist's role prompt, output format, or tool limits must not replace or narrow it.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. In a workspace, run `BASE_ROOT=$(jj workspace root) || exit 1` from the intended workspace and verify that `.gitignore` covers `.tmp/` before writing. Outside a repository, set `BASE_ROOT=$(pwd -P) || exit 1` instead. The block rejects symlinks and scratch parents owned by another user:

```bash
SCRATCH_ROOT="${BASE_ROOT:?set the absolute workspace or local root}/.tmp/rocketclaw/ce-explain"
for parent in "$BASE_ROOT/.tmp" "$BASE_ROOT/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$parent" ]; then echo "unsafe scratch symlink: $parent" >&2; exit 1; fi
  (umask 077; mkdir -p "$parent") || exit 1
  if [ -L "$parent" ] || [ ! -O "$parent" ] || [ ! -w "$parent" ]; then
    echo "unsafe or unwritable scratch directory: $parent" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d)-XXXXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

Run JJ from the absolute target workspace root. For a single verified revision use `jj diff -r "$revision"`; for a verified base/head pair use `jj diff --from "$base" --to "$head"` rather than passing a two-dot revset to `-r`. Resolve PR refs through the available PR interface; for repository-scoped `gh`, first resolve `GIT_DIR=$(jj git root)` from that workspace and run `gh` there with that value exported. If root lookup or ref verification fails, treat the subject as unresolved.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window (including any since-ref), the repo root, and `$RUN_DIR`. It returns an evidence summary with commit shas and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. If dispatch is unavailable or fails, follow the degradation rule above, preserving the dossier and empty-window rules.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
