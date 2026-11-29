# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. When an override is permitted, use `opencode.models` to resolve the configured or requested model to an exact OpenCode model reference, or select the cheapest capable model if no route was specified. Dispatch through OpenCode's native subagent tool; use shell for evidence commands, not to launch agents.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, that route takes precedence over the default tier. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. Delegation and model overrides are separate permissions: if the host allows user- or skill-requested delegation, the scout dispatch below is an explicit skill request. Pass a model argument only when the host permits the override. Otherwise inherit when the inherited model can fulfill the scout contract, and disclose an unmet fixed model route.

**Degradation rule.** Use the actual error to distinguish permission denial, missing subagent tool, depth or capacity exhaustion, and model-argument rejection. Verify the effective `experimental.subagent_depth` when diagnosing a depth failure; permission alone does not establish remaining depth. Treat a concurrency or active-agent-limit error as backpressure and retry after a slot frees. Correct an invocation error or use an allowed inherited model if it meets the scout contract. When the native tool is missing, delegation is prohibited, depth is exhausted, or a launch still cannot proceed, run the scout work inline with the same budgets and dossier requirements, and disclose why in one line. Do not retry a denied operation, route through another harness, or claim a fixed model route was fulfilled by inline work.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `scratch_base` to the absolute JJ workspace root if one is in use, otherwise to the absolute local working directory; no repo probe is needed for an external concept. Use the ignored local `.tmp/` for scratch and fallback output. The block rejects symlinks and directories owned by another user:

```bash
scratch_root="$scratch_base/.tmp/rocketclaw/ce-explain"
for dir in "$scratch_base/.tmp" "$scratch_base/.tmp/rocketclaw" "$scratch_root"; do
  if [ ! -L "$dir" ] && (umask 077; mkdir -p -- "$dir") &&
     [ ! -L "$dir" ] && [ -d "$dir" ] && [ -O "$dir" ] && [ -w "$dir" ]; then
    continue
  fi
  printf 'Unsafe or unwritable scratch directory: %s\n' "$dir" >&2
  exit 1
done
run_date=$(date +%Y%m%d) || exit 1
RUN_DIR=$(mktemp -d "$scratch_root/$run_date-XXXXXX") || exit 1
printf '%s\n' "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

For a single verified revision, use `(cd "$workspace_root" && jj diff -r "$revision" --git)`. For a comparison, resolve both endpoints and use `(cd "$workspace_root" && jj diff --from "$base" --to "$head" --git)`. For a PR, use the verified PR comparison (its merge base and head), or obtain its patch directly via the PR interface, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr diff "$pr" --patch)`. Keep the requested range; do not substitute the head's parent-relative patch. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/).

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the verified history head or heads for that scope, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. If dispatch cannot proceed, follow the degradation rule above; form no view of the window until scout work is done, and still write `recap-evidence.md` when there is activity.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
