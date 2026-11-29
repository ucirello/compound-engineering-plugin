# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model when a model override is permitted; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

Use OpenCode's native subagent tool. The dispatch instructions below explicitly request scouts when indicated and satisfy a host rule that permits delegation when either the user or an applicable loaded skill asks for it. They do not override a higher-priority prohibition. Model selection is a separate permission: preserve any model named by active instructions (by tier, prompt-asset name, or for the scouts being dispatched), then the configured role model, then the default tier as the intended route. If an override is allowed, resolve the intended model with `opencode.models` before passing it to the native tool. If the host requires an explicit user model request and none was made, omit the model argument; use a capable inherited model and disclose any required route it cannot satisfy.

**Degradation rule.** Check the effective OpenCode `experimental.subagent_depth` in configuration and distinguish exhausted nesting from concurrency backpressure, permission denial, a rejected model argument, or a missing tool by the actual error. For concurrency backpressure, retry after a slot frees. For a rejected model argument, use the inherited model only if allowed and suitable. Do not retry denied operations or bypass the depth limit through shell or another harness. When dispatch is unavailable, run that scout's work inline with the same budgets and disclose the reason in one line. Do not claim delegated or distinct-model coverage for an inline or inherited-model pass that did not provide it.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Start at the target workspace's absolute root if already known, or in the intended local project directory outside JJ. The block rejects symlinked scratch components and a scratch root owned by another user:

```bash
workspace_root=$(jj workspace root 2>/dev/null) || workspace_root=$(pwd -P) || exit 1
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-explain"
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$dir" ]; then echo "unsafe scratch symlink: $dir" >&2; exit 1; fi
  (umask 077; mkdir -p "$dir") || exit 1
  if [ -L "$dir" ] || [ ! -d "$dir" ] || [ ! -O "$dir" ]; then
    echo "unsafe or unowned scratch directory: $dir" >&2
    exit 1
  fi
done
chmod 700 "$SCRATCH_ROOT" || exit 1
suffix=$(openssl rand -hex 3) || exit 1
RUN_DIR="$SCRATCH_ROOT/$(date +%Y%m%d)-$suffix"
(umask 077; mkdir "$RUN_DIR") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. From the target workspace's absolute root, use `jj diff -r <verified-change>` for a single change or `jj diff --from <verified-base> --to <verified-head>` for an explicit comparison. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact or evidence file. If dispatch is unavailable, follow the degradation rule above: run the scout inline with its prompt's sources, budgets, and file contract, and form no view of the window until that pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Read full change descriptions with `jj log` from the target workspace's absolute root, and for repository-scoped `gh` run `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh …)` with the real arguments. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
