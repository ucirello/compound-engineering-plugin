# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. When model selection is permitted, use `opencode.models` to resolve the appropriate model, defaulting to the cheapest capable option, and dispatch via the native OpenCode subagent tool; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above when the host permits the override. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier, subject to the same host restriction.

**Permissions and degradation.** When the host permits delegation at the request of the user or a loaded skill, this skill's explicit scout dispatch qualifies. Respect any higher-priority prohibition. Model selection is separate: if the host requires an explicit user model request and none was given, omit the model argument. When per-agent selection is unavailable or rejected, use a suitable inherited model with the same read budgets and disclose any unmet model requirement. Distinguish a missing tool, permission denial, or exhausted nesting depth from the actual capability or error; use the inline scout fallback with the same budgets and disclose why in one line. Do not retry a denied operation or bypass a depth limit through another harness. Treat a concurrency or active-agent-limit error as backpressure and retry after a slot frees. For other launch errors that survive correcting the invocation, use the same disclosed inline fallback.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` before writing an artifact or a scout dossier. Set `workspace_root` to the absolute path from `jj workspace root` in the target workspace; report a root-discovery failure for a repository request. For a non-repository request, use the absolute local directory from `pwd -P`. The block rejects symlinks and scratch directories owned by another user:

```bash
: "${workspace_root:?set the absolute workspace or local directory first}"
if command -v cygpath >/dev/null 2>&1; then workspace_root=$(cygpath -m "$workspace_root") || exit 1; fi
for directory in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$workspace_root/.tmp/rocketclaw/ce-explain"; do
  if [ -L "$directory" ]; then echo "unsafe scratch directory symlink: $directory" >&2; exit 1; fi
  (umask 077; mkdir -p "$directory") || exit 1
  if [ -L "$directory" ] || [ ! -O "$directory" ]; then
    echo "unsafe or unowned scratch directory: $directory" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$directory/$(date +%Y%m%d)-XXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. From the target workspace's absolute root, use `jj diff -r <verified-revision>` for a single change or `jj diff --from <verified-base> --to <verified-head>` for a comparison. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-diff). **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the repo root, and `$RUN_DIR`. It returns an evidence summary with commit shas and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. **When the harness exposes no subagent primitive**, run the scout inline with its prompt's sources and budgets, still write `recap-evidence.md`, and form no view of the window until it is done. If dispatch fails, follow the degradation rule above.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history (`jj log` from the target workspace's absolute root), PR discussions, or linked issues. Run repository-scoped `gh` from that same root with `GIT_DIR` set to the result of a successful `jj git root` there. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
