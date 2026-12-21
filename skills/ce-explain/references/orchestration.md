# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model discovered through OpenCode's model listing when an override is available and permitted; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

Treat a model named for the scout, tier, or prompt asset in the user's or project's active instructions or live prompt as the desired route. Without such an instruction, a configured role model takes precedence over the default tier. Use native OpenCode subagents and pass an override only if the host permits it. If an explicit user model request is required for an override, a tier or configuration setting alone does not qualify. Use the inherited model where it can satisfy the extraction, and disclose any unmet model requirement.

**Delegation and degradation.** The scout instructions below explicitly request delegation where their conditions apply. This satisfies a host rule allowing user-requested or skill-requested delegation. Respect any higher-priority prohibition or actual denial. Distinguish a missing tool, permission denial, rejected model argument, exhausted nesting depth, and concurrent-agent capacity using the actual error. Treat only concurrent-agent capacity as backpressure: retry after a slot frees. For a rejected optional model argument, use the inherited model when permitted and suitable. For an unavailable or prohibited dispatch, exhausted nesting, or a launch failure that survives correcting the invocation, run the scout work inline with the same budgets and dossier contract; disclose the fallback and any unmet requirement in one line. Never bypass these limits with shell or another harness.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

From the selected absolute project directory, resolve the target JJ workspace with `jj workspace root`. Run all subsequent JJ commands from that absolute workspace root, not from an arbitrary subdirectory. For a run outside JJ, use the absolute current directory as the local base. If an expected workspace cannot be resolved, report the blocker rather than writing elsewhere. Set `run_base` to the resolved workspace root or the non-JJ local base, then create `$RUN_DIR` before writing an artifact or dossier:

```bash
for scratch_dir in "$run_base/.tmp" "$run_base/.tmp/ce-explain"; do
  if [ -L "$scratch_dir" ] || ! (umask 077; mkdir -p "$scratch_dir") ||
     [ -L "$scratch_dir" ] || [ ! -O "$scratch_dir" ] || [ ! -w "$scratch_dir" ]; then
    printf 'Unsafe or unwritable scratch directory: %s\n' "$scratch_dir" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$run_base/.tmp/ce-explain/$(date +%Y%m%d)-XXXXXX") || exit 1
printf '%s\n' "$RUN_DIR"
```

If local scratch creation fails, report the error; do not switch to OS-global storage.

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. From the absolute workspace root use `jj diff -r <verified-revision>` for a single change or `jj diff --from <verified-base> --to <verified-head>` for an exact range. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Dispatch a generic native subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute JJ workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md` for a nonempty window. On an inline fallback, follow the same prompt, sources, and budgets, including the evidence file, and form no view of the window until the evidence pass is done. **Empty window:** report the absence of activity and finish without an explainer artifact. An unresolved window or failed history query is a blocker, not an empty result.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic native subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
