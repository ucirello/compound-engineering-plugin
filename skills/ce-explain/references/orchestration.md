# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use OpenCode's model catalog (`opencode.models`) to resolve the cheapest capable model when model overrides are permitted; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

The user's or project's active instructions or the live prompt may name a model by tier, prompt asset, or for the scouts being dispatched. Otherwise a configured role model takes precedence over the default tier. Select the resolved model through the native OpenCode subagent tool only when the host permits the override. If it requires an explicit user model request and none was made, omit the optional `model` argument. Inherit the parent model when it can do the extraction, and disclose any unmet fixed model requirement.

**Degradation rule.** This reference explicitly requests scout delegation when the grounding steps below call for it; that suffices when the host allows either user-requested or skill-requested delegation. Honor unconditional prohibitions and actual denials. Distinguish a concurrency limit (retry after a slot frees), exhausted nesting depth, model-argument rejection, permission denial, and a missing tool by the actual response. Correct an invalid invocation when permitted, for example by omitting a rejected model override when inheritance is suitable. If a scout cannot be launched, run its extraction inline with the same sources, budgets, and dossier requirements and disclose the fallback and reason in one line. Do not retry a denied action or use another harness to bypass a limit. Report any evidence that remains missing.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `scratch_base` to the absolute JJ workspace root, or to the absolute current directory for a non-repository run. The block rejects symlinks and scratch directories owned by another user. If local scratch is unavailable, report the blocker rather than writing elsewhere.

```bash
: "${scratch_base:?set the absolute workspace root or current directory}"
case "$scratch_base" in
  /*) ;;
  *) echo "scratch_base must be absolute" >&2; exit 1 ;;
esac
umask 077
for scratch_dir in "$scratch_base/.tmp" "$scratch_base/.tmp/rocketclaw" \
  "$scratch_base/.tmp/rocketclaw/ce-explain"; do
  if [ -L "$scratch_dir" ] || { [ -e "$scratch_dir" ] && [ ! -d "$scratch_dir" ]; }; then
    echo "unsafe scratch location: $scratch_dir" >&2
    exit 1
  fi
  [ -d "$scratch_dir" ] || mkdir "$scratch_dir" || exit 1
  if [ -L "$scratch_dir" ] || [ ! -O "$scratch_dir" ] || [ ! -w "$scratch_dir" ]; then
    echo "scratch directory is not safely writable: $scratch_dir" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$scratch_dir/run-XXXXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

Run JJ from the target workspace's absolute root (`cwd=workspace_root` or `(cd "$workspace_root" && jj …)`). See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/). For repository-scoped `gh`, resolve `GIT_DIR` in the same workspace and proceed only if the lookup succeeds and returns a path:

```bash
(cd "$workspace_root" && git_dir=$(jj git root) && [ -n "$git_dir" ] &&
  GIT_DIR="$git_dir" gh …)
```

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. For a single resolved revision, use `jj diff -r "$revision"`. For a range, resolve each endpoint and use `jj diff --from "$base" --to "$head"`. For a PR, verify the repository, PR number, and exact comparison endpoints from its metadata; use those endpoints if available locally through JJ, or use a reachable PR interface to read the verified PR diff and disclose local evidence gaps. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic OpenCode subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. If dispatch is unavailable, follow the degradation rule above and form no view of the window until the inline evidence pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
