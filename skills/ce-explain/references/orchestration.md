# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model available in OpenCode when model selection is permitted and no route is specified; otherwise inherit if suitable.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

The user's or project's active instructions or the live prompt can name a model by tier, prompt-asset name, or subagent. Otherwise, the model configured for the role takes precedence over the default tier. Resolve available models through OpenCode's native model discovery (`opencode models` where exposed) and launch via its native subagent tool. Permission to delegate does not grant permission to pass a model override. If the host requires an explicit user model request, omit the override without one. Use a suitable inherited model where allowed; disclose any required route that could not be met, and do not count a same-model scout as cross-model coverage.

**Degradation rule.** This skill explicitly requests the scouts below, which is sufficient when the host permits user- or skill-requested delegation. Respect higher-priority prohibitions and actual tool denials. Check remaining nesting depth separately from permission and model selection; classify a failed launch from the actual error. A concurrency or active-agent-limit error is backpressure: retry after a slot frees. If the tool is missing, depth is exhausted, delegation is denied, or a launch still fails after correcting its invocation, run the scout work inline with the same budgets and disclose the reason in one line. Do not retry a denial or bypass permissions or depth limits through shell or another harness.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `scratch_base` to the absolute target workspace root returned by `jj workspace root` (`(cd "$absolute_target_dir" && jj workspace root)`). For work outside a JJ workspace, use the absolute local working directory. If the workspace is known to exist but root resolution fails, report the error. This block rejects scratch directories that are symlinks or owned by another user:

```bash
SCRATCH_ROOT="$scratch_base/.tmp/rocketclaw/ce-explain"
for directory in "$scratch_base/.tmp" "$scratch_base/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$directory" ]; then
    echo "unsafe scratch directory symlink: $directory" >&2
    exit 1
  fi
  (umask 077; mkdir -p "$directory") || exit 1
  if [ -L "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "unsafe or unwritable scratch directory: $directory" >&2
    exit 1
  fi
done
RUN_DIR=$(umask 077; mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d)-XXXXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) with `jj log` and gather its evidence: `jj diff -r <verified-revision>` for a single change or `jj diff --from <verified-base> --to <verified-head>` for a comparison, the files it touches, and any plan or solution doc that motivated it. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. When dispatch is unavailable, follow the degradation rule above: use the scout prompt's sources and budgets inline, still write `recap-evidence.md` for a non-empty window, and form no view of the window until the evidence pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history (including full change descriptions), PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
