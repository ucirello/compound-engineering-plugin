# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable available model when OpenCode permits overrides; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

Resolve the intended model from the user's or project's active instructions or the live prompt, then the configured scout role, then the default tier. Instructions can name a model for a tier, a prompt asset, or the current dispatch. Use OpenCode's native model discovery (`opencode models` via shell if needed) and selection for authorized overrides. The configured route remains the intended route if it cannot be used.

This loaded skill explicitly requests native subagents where specified below. That satisfies a user-or-skill delegation rule; respect an unconditional prohibition or actual denial. Model override permission is separate: when it is unavailable or requires an explicit user model request the user did not make, omit `model`, use suitable inherited-model scouts with the same budgets, and disclose any unmet model requirement.

**Degradation rule.** Check effective nesting depth separately from permission. Classify launch failures by their actual errors: a concurrency or active-agent limit is backpressure (retry after a slot frees); a model-argument rejection can use the inherited model if permitted and suitable. Run blocked scout work inline with the same budgets and disclose the reason in one line when delegation is denied, nesting is exhausted, the native tool is missing, or launch still fails after a correctable invocation error is addressed. Do not retry a denied operation or bypass a limit via another harness.

A generic subagent is one whose whole brief is the prompt you send it. Use OpenCode's native subagent tool and pick the plain general-purpose agent from its available agent list. Never pick a specialist whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Before writing an artifact or scout dossier, set `local_root` to the verified absolute JJ workspace root (`jj workspace root` from the absolute target directory). Outside a JJ repository, use the absolute local working directory; for a repo-touching request, report a failed workspace probe instead of guessing a root. Create `$RUN_DIR` with this block. It rejects symlinked scratch directories and scratch directories owned by another user:

```bash
: "${local_root:?set the absolute local root first}"
SCRATCH_ROOT="$local_root/.tmp"
for directory in "$SCRATCH_ROOT" "$SCRATCH_ROOT/rocketclaw" "$SCRATCH_ROOT/rocketclaw/ce-explain"; do
  if [ -L "$directory" ]; then
    echo "unsafe scratch directory symlink: $directory" >&2
    exit 1
  fi
  (umask 077; mkdir -p "$directory") || exit 1
  if [ -L "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "scratch directory must be owned and writable: $directory" >&2
    exit 1
  fi
done
suffix=$(openssl rand -hex 3) || exit 1
RUN_DIR="$SCRATCH_ROOT/rocketclaw/ce-explain/$(date +%Y%m%d)-$suffix"
(umask 077; mkdir "$RUN_DIR") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** from the absolute target JJ workspace root, resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly). Use `jj diff -r <verified-change>` for a single change or `jj diff --from <verified-base> --to <verified-head>` for an explicit endpoint comparison. Gather the diff, the files it touches, and any plan or solution doc that motivated it. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the repo root, and `$RUN_DIR`. It returns an evidence summary with commit shas and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. **When the harness exposes no subagent primitive**, run the scout inline with its prompt's sources and budgets, still write `recap-evidence.md`, and form no view of the window until it is done. If dispatch fails, follow the degradation rule above.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. From the absolute target workspace root, use `jj log` for the relevant history and `jj show -r <commit-id>` to read a change and its description. For repository-scoped `gh`, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`, with the absolute target workspace root. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
