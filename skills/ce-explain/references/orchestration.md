# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

This workflow explicitly requests native OpenCode subagents for the scout passes below. When the host allows delegation at the request of the user or a loaded skill, this dispatch instruction satisfies the skill-requested case. Obey any higher-priority prohibition or actual denial.

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model when model selection is permitted; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, that is the desired model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. Resolve the desired choice through `opencode.models` when available. Permission to delegate does not imply permission to pass the optional `model` argument. If an explicit user model request is required and absent, omit the argument. Use a suitable inherited model and disclose any fixed model requirement that cannot be met.

**Degradation rule.** Verify the effective OpenCode nesting depth from the configuration sources in precedence order; delegation permission does not guarantee remaining depth. Classify a failed launch from its actual error. Retry concurrency or active-agent backpressure after a slot frees; correct an invocation error, or omit a rejected model argument if inheritance is permitted and suitable. For a missing tool, delegation prohibition or denial, exhausted depth, or other persistent launch failure, do the permitted evidence gathering inline with the same read budgets and disclose the reason in one line. Do not retry a denied operation or route dispatch through shell or another harness.

Use the native OpenCode subagent tool with a generic agent whose whole brief is the prompt you send it. If the tool requires an agent name, use the plain general-purpose agent listed by the host. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `local_root` to the verified absolute workspace root from `jj workspace root`, or the absolute local working directory when outside JJ. In a repository, check that `.tmp/` is ignored. The block rejects scratch directory symlinks and a scratch root owned by another user:

```bash
SCRATCH_ROOT="$local_root/.tmp/rocketclaw/ce-explain"
for dir in "$local_root/.tmp" "$local_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$dir" ]; then
    echo "Unsafe scratch directory symlink: $dir" >&2
    exit 1
  fi
  if [ ! -d "$dir" ]; then
    (umask 077; mkdir -p -- "$dir") || exit 1
  fi
  if [ -L "$dir" ] || [ ! -O "$dir" ]; then
    echo "Scratch directory is not owned by the current user: $dir" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d)-XXXXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

Run repository commands from the target workspace's verified absolute root: `(cd "$workspace_root" && jj ...)`. For repository-scoped GitHub CLI calls, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

For a single revision, use `jj diff -r "$revision"`; for a comparison, resolve and preserve the exact endpoints and use `jj diff --from "$base" --to "$head"`. When the requested comparison is relative to a common ancestor, resolve that ancestor first. When a PR is the subject, verify its repository, base and head before selecting the range. If the exact changes are unavailable locally, use the PR's diff from a reachable PR interface, or report the gap.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute workspace root, and `$RUN_DIR`. If the artifact root has already been resolved, pass its path too. It returns an evidence summary with commit shas and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. If dispatch is unavailable, apply the degradation rule above: run the scout inline with its prompt's sources and budgets, write `recap-evidence.md` for a nonempty window, and form no view of the window until that pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
