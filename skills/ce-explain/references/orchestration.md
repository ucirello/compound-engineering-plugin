# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model when the host permits tier-based overrides; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for a scout, use that model when permitted. They can name it by the scout's tier, by its prompt-asset name, or for the scouts being dispatched. Without such an instruction, an authoritative configured model for the role takes precedence over the default tier. Resolve permitted overrides with OpenCode's model catalog; set the native `model` field only when authorized (in OpenCode, when the user explicitly asks for a particular model or variant). Leave it unset to inherit a suitable model when overrides are forbidden. Report an unmet fixed route as incomplete.

**Degradation rule.** Model override permission and dispatch depth are separate. For an unsupported override, use suitable inheritance if allowed. For a concurrency or active-agent-limit error, wait for a slot and retry once; avoid polling. Correct a malformed invocation or invalid model using the native tool or catalog, then retry once. If dispatch is absent, denied, depth-limited, or still fails after correction, run the scout work inline with the same budget when permitted; state the actual reason for the fallback in one line. Inline work cannot satisfy a fixed route or independent-scout requirement.

Use OpenCode's native `general` subagent for scout dispatch. This skill requests delegation where the host permits a loaded skill to authorize it. Honor any higher-priority prohibition. Give each scout its full brief, the absolute workspace root for repo evidence, and its output path. Wait for native completion notifications and verify each dossier or empty-window receipt before relying on it.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `LOCAL_ROOT` to the absolute target workspace root when working in a repository, or the absolute launch directory outside a repository. For an external topic use the existing workspace or launch context without inspecting repo sources. Use the workspace's ignored `.tmp/`; if it cannot be used, report the blocker. Never fall back outside `LOCAL_ROOT`.

```bash
case "${LOCAL_ROOT:-}" in
  /*) ;;
  *) echo "LOCAL_ROOT must be an absolute directory" >&2; exit 1 ;;
esac
LOCAL_ROOT=$(cd "$LOCAL_ROOT" && pwd -P) || exit 1
for directory in "$LOCAL_ROOT/.tmp" "$LOCAL_ROOT/.tmp/rocketclaw" "$LOCAL_ROOT/.tmp/rocketclaw/ce-explain"; do
  if [ ! -L "$directory" ] && [ ! -e "$directory" ]; then
    (umask 077; mkdir "$directory") || [ -d "$directory" ] || exit 1
  fi
  if [ -L "$directory" ] || [ ! -d "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "unsafe or unwritable scratch directory: $directory" >&2
    exit 1
  fi
done
run_date=$(date +%Y%m%d) || exit 1
RUN_DIR=$(umask 077; mktemp -d "$directory/$run_date-XXXXXXXX") || exit 1
printf '%s\n' "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** from the absolute target workspace root, use `jj show -r <revision>` for a single change, or `jj diff --from <left> --to <right>` for an endpoint comparison such as `main..HEAD`. Resolve the exact endpoints first: `HEAD` refers to the checked-out commit, usually the sole parent of `@` in a colocated workspace; verify it rather than assuming, and use `@` when the user means the working-copy change. If the request specifies a merge-base comparison, resolve the merge base before diffing. For PR metadata, use a connector or `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view ...)`; verify the requested base and head before comparing. Gather the diff, touched files, and any motivating plan or solution doc. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch the extraction-tier scout with `references/agents/work-recap-scout.md`, the resolved window, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** use the scout's explicit empty-window report and finish without an explainer artifact. When the degradation rule calls for inline work, keep the scout's sources, budget, and output contract; finish gathering evidence before interpreting it.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Run `jj log` and `jj show` from the absolute target workspace root. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
