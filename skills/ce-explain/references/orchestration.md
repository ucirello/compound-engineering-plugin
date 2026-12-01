# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. When a model override is permitted, use `opencode.models` to resolve the requested or configured model, or the cheapest capable model by default, and dispatch with the native OpenCode subagent tool. Otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Degradation rule.** This workflow explicitly requests scout delegation, which satisfies a host rule allowing the user or an applicable skill to request subagents. Respect unconditional prohibitions and actual denials. Permission to delegate does not authorize a model override: if the host requires an explicit user model request for overrides, omit `model` without one, use a suitable inherited model and disclose any unmet configured model requirement. Distinguish exhausted nesting depth, permission denial, model-argument rejection, and missing tools from the actual error. Treat temporary concurrency or active-agent limits as backpressure and retry after a slot frees. Where dispatch remains unavailable, run the scout inline with the same read budgets and disclose the fallback and any lost coverage in one line. Do not retry a denied operation or route around a restriction through another harness.

Check the effective OpenCode configuration for `experimental.subagent_depth` as described in `ce-setup`; the user-level installation prerequisite is at least `3`. Plugin installation alone does not set it, and the configured limit does not establish how much nesting capacity remains in this session.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `workspace_root` to the absolute root reported by `jj workspace root` for the target workspace, or to the absolute current directory (`pwd -P`) when there is no JJ repository. For external concepts, use the current local directory without probing the repository. Run the block after changing to that directory. It rejects symlinks and scratch directories owned by another user:

```bash
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-explain"
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$dir" ] || ! (umask 077; mkdir -p "$dir") ||
     [ -L "$dir" ] || [ ! -O "$dir" ] || [ ! -w "$dir" ]; then
    echo "unsafe scratch directory: $dir" >&2
    exit 1
  fi
done
chmod 700 "$SCRATCH_ROOT" || exit 1
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d)-XXXXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

Run JJ from the target workspace's absolute root, e.g. `(cd "$workspace_root" && jj log ...)`. For repository-scoped `gh`, resolve the backing directory in that same workspace: `(cd "$workspace_root" && git_dir=$(jj git root) && GIT_DIR="$git_dir" gh ...)`. See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) for native history and diff commands.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. Use `jj diff -r <change>` for one change and `jj diff --from <base> --to <head>` for verified comparison endpoints. For a PR, verify its head and comparison base through the PR interface before resolving those revisions in JJ. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the repo root, and `$RUN_DIR`. It returns an evidence summary with commit shas and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. **When the harness exposes no subagent primitive**, run the scout inline with its prompt's sources and budgets, still write `recap-evidence.md`, and form no view of the window until it is done. If dispatch fails, follow the degradation rule above.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
