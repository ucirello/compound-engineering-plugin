# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model when native OpenCode subagents support model selection and the host permits an override; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, that model takes precedence over the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. When overrides are permitted, use `opencode.models` to resolve the selection before passing it to the native subagent tool. If the host requires an explicit user model request and none was made, omit the model argument; disclose any configured model requirement the inherited model cannot meet.

**Degradation rule.** These scout instructions explicitly request delegation when the host permits user- or skill-requested subagents. Respect any unconditional prohibition. Check native tool availability, remaining nesting depth, and permission to delegate independently of model selection. When a dispatch fails, use the actual error: retry a concurrency or active-agent-limit error after a slot frees; correct an invalid invocation, including omitting a disallowed model override if inherited-model scouting is permitted. For an unavailable tool, denied delegation, exhausted depth, or other failure that survives correction, run that scout inline with the same sources, read budget, and dossier, disclosing the reason and any lost coverage in one line. Never retry a delegation denial or route around it or the depth limit through another harness or shell.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `workspace_root` to the absolute workspace root reported by `jj workspace root` from the target project; when working outside a JJ repository, use the absolute local working directory instead. The block rejects symlinked or foreign-owned scratch directories:

```bash
SCRATCH_ROOT="${workspace_root:?set the absolute workspace or local root}/.tmp/rocketclaw/ce-explain"
for directory in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$SCRATCH_ROOT"; do
  if [ -L "$directory" ]; then
    echo "unsafe scratch directory symlink: $directory" >&2
    exit 1
  fi
  (umask 077; mkdir -p -- "$directory") || exit 1
  if [ -L "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "scratch directory is unsafe or not writable: $directory" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d)-XXXXXX") || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. From the absolute workspace root, use `jj show <verified-revision>` for a single change or `jj diff --from <verified-base> --to <verified-head>` for the requested endpoints; do not substitute per-change diffs for a range. If resolving a PR through repository-scoped `gh`, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view ...)`. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. Follow the degradation rule above if dispatch is unavailable or fails; form no view of the window until the scout evidence pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Use `jj log` for history and `jj show` for full descriptions and changes from the absolute workspace root; scope the query to the relevant verified history and paths. Use the same `GIT_DIR` setup as in diff mode for repository-scoped `gh`. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
