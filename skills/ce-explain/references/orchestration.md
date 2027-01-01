# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Look up configured or available routes with OpenCode's `opencode.models` when model selection is permitted; absent specific instructions or a configured route, prefer the cheapest capable model.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, that choice takes precedence over the configured role and default tier. Pass a model override only when the host permits it; if it requires an explicit user request for the override, a configured model or skill tier alone does not qualify.

**Degradation rule.** When the tool cannot select per-agent models or overrides are forbidden, dispatch on a capable inherited model and keep the read budgets; disclose an unmet model requirement. When dispatch fails, use the actual result to distinguish exhausted nesting depth, a permission denial, a rejected model argument, and concurrency backpressure. Retry after a slot frees for concurrency backpressure, or correct an invocation error within policy. When delegation is unavailable or a correct launch still fails, run the scout work inline with the same budgets and disclose the fallback in one line. Do not retry a denial or bypass depth or permission limits with another harness or shell.

Use OpenCode's native `subagent` tool with a general-purpose agent listed by the tool, so a specialist prompt or format cannot replace the scout brief. The dispatches below are explicit requests from this skill and satisfy a host rule allowing delegation at the user's or loaded skill's request. An unconditional prohibition or actual denial still applies.

## Run directory

Create `$RUN_DIR` with the shell tool before writing an artifact or a scout dossier. For repo work, set `scratch_base` to the absolute root from `jj workspace root`; outside a JJ repository, use the absolute local project directory. If a repository is expected and root resolution fails, report the failure instead of guessing. Start from that directory. The block rejects symlinks and scratch directories owned by another user:

```bash
(
  cd "${scratch_base:?set the absolute scratch base}" || exit 1
  umask 077
  for dir in .tmp .tmp/rocketclaw .tmp/rocketclaw/ce-explain; do
    if [ ! -e "$dir" ] && [ ! -L "$dir" ]; then
      mkdir "$dir" || exit 1
    fi
    if [ -L "$dir" ] || [ ! -d "$dir" ] || [ ! -O "$dir" ] || [ ! -w "$dir" ]; then
      printf 'Unsafe scratch directory: %s/%s\n' "$scratch_base" "$dir" >&2
      exit 1
    fi
  done
  SCRATCH_ROOT="$scratch_base/.tmp/rocketclaw/ce-explain"
  RUN_DIR=$(mktemp -d "$SCRATCH_ROOT/$(date +%Y%m%d)-XXXXXX") || exit 1
  printf '%s\n' "$RUN_DIR"
)
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Run [JJ](https://docs.jj-vcs.dev/latest/cli-reference/) and repository-scoped `gh` from the absolute workspace root, for example `(cd "$workspace_root" && jj ...)` and `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. Use `jj diff -r "$change"` for one change or `jj diff --from "$base" --to "$head"` for an exact comparison. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the repo root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. If running the scout inline under the degradation rule above, use its sources, budgets, and evidence-file contract; form no view of the window until the evidence pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Read full descriptions for relevant commits with `jj log --no-graph -r "$evidence_revisions" -T 'commit_id ++ "\n" ++ description ++ "\n"'`. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
