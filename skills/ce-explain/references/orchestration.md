# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. When model overrides are permitted, use OpenCode model discovery (`opencode.models`) to resolve exact model IDs and select the cheapest capable available model when no higher-priority route applies.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Dispatch and fallback.** Use OpenCode's native subagent tool. This skill explicitly requests delegation for the scout passes below where the host permits user- or skill-requested delegation. Respect unconditional restrictions and actual denials. Model-selection permission is separate: when an override is forbidden or the tool does not support it, omit the model argument and inherit if suitable. If a required model route cannot be met, report it as unmet rather than presenting inherited or inline work as satisfying it.

Classify failures from the actual tool result. For concurrency or an active-agent limit, retry once after a slot frees. Correct an invocation error once; if only the model argument was rejected, omit it on retry only when inheritance is permitted and suitable. Distinguish nesting-depth exhaustion, permission denial, model unavailability or rejection, and a missing native tool. Do not retry a denied operation or use another harness to bypass a limit. When native delegation cannot run, do that scout's extraction inline only if permitted, with the same sources, budget, and evidence file; disclose why in one line and identify any remaining gaps.

A generic subagent is one whose whole brief is the prompt you send it. Choose the plain general-purpose type listed by OpenCode's subagent tool. Never pick a specialist whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Set `run_root` to the absolute workspace root returned by `(cd "$absolute_project_dir" && jj workspace root)`. When there is no JJ repository, use the absolute local working directory. If the expected workspace cannot be resolved, report the error rather than choosing a different scratch location. The block rejects symlinked or foreign-owned scratch directories:

```bash
for directory in "$run_root/.tmp" "$run_root/.tmp/rocketclaw"; do
  if [ -L "$directory" ] || ! (umask 077; mkdir -p "$directory") ||
     [ -L "$directory" ] || [ ! -O "$directory" ]; then
    echo "unsafe or unavailable scratch directory: $directory" >&2
    exit 1
  fi
done
RUN_DIR="$(umask 077; mktemp -d "$run_root/.tmp/rocketclaw/ce-explain.XXXXXXXX")" || exit 1
echo "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. With JJ, resolve each ref to its exact commit in the absolute workspace. For one revision use `(cd "$workspace_root" && jj diff -r "$verified_commit")`; for an endpoint comparison use `(cd "$workspace_root" && jj diff --from "$verified_base" --to "$verified_head")`. For a PR, verify the repository, base, and head from PR metadata and use the PR's actual comparison (its merge base for a merge-base diff), not the current base tip or a local bookmark selected by name alone. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. When native dispatch cannot run, follow the fallback above and form no view of the window until extraction is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Use `jj log` to find relevant changes and `jj show` to read their full descriptions and diffs, running each from the absolute workspace root. For repository-scoped GitHub CLI evidence, run `(cd "$workspace_root" && GIT_DIR=$(jj git root) && GIT_DIR="$GIT_DIR" gh ...)` with the verified PR or repository. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) for revision and diff commands.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
