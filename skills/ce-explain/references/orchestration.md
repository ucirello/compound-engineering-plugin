# Evidence and Delegation

Read before grounding or delegation on the full path. The skill body owns interaction and completion; this reference owns the run directory, the evidence pass, and capability fallbacks.

## Interaction method

The skill body's interaction rule decides whether a question is needed. When it is, use the host's question capability already in the current tool list; never call a user-facing question tool to discover whether it exists. If no such tool is available, ask in chat only when a person is participating. Otherwise return the missing information to the calling workflow.

## Model tiers

Dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the work-recap scout and each behavior-trace scout: search-and-quote work. Use the cheapest capable model when OpenCode permits an override; otherwise inherit.
- **Ceiling tier** — the explainer composition, including its `Check yourself` section. This runs in the main conversation on the orchestrator's model; nothing is dispatched for it.

Resolve model intent from the user's or project's active instructions or the live prompt, then from the model configured for the scout role, then from the tier above. A model may be named by tier, prompt-asset name, or for all subagents being dispatched. Use the native OpenCode model catalog (`opencode.models`) to resolve an available model when an override is permitted. If the host requires an explicit user model request and none was given, omit the subagent's `model` argument and use a suitable inherited model. Disclose unmet model requirements.

**Degradation rule.** This skill explicitly requests the scouts below, which suffices under a host rule allowing user- or skill-requested delegation. Respect higher-priority prohibitions. Use native OpenCode subagents for dispatch. Distinguish missing tools, permission denials, model-argument rejections, and exhausted nesting depth using the actual error; if depth is in question, verify the effective setting from the OpenCode configuration sources. A temporary active-agent limit is backpressure: retry after a slot frees. If a model override alone is rejected, use a suitable inherited model when allowed. When delegation is unavailable, run the scout work inline with the same budgets and disclose the fallback and its cause in one line. Never retry denied delegation or bypass a nesting limit through shell or another harness.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

## Run directory

Create `$RUN_DIR` with this block before writing an artifact or a scout dossier. Start in the target workspace, or in the intended local directory when there is no JJ workspace. Keep all scratch inside local `.tmp/`; if this path is unsafe or unwritable, stop and report the blocker:

```bash
workspace_root=$(jj workspace root 2>/dev/null) || workspace_root=$(pwd -P) || exit 1
for directory in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$workspace_root/.tmp/rocketclaw/ce-explain"; do
  if [ -L "$directory" ] || ! (umask 077; mkdir -p "$directory") ||
     [ -L "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "unsafe or unwritable scratch directory: $directory" >&2
    exit 1
  fi
done
RUN_DIR=$(mktemp -d "$directory/$(date +%Y%m%d)-XXXXXXXX") || exit 1
printf '%s\n' "$RUN_DIR"
```

## Grounding by input shape

**Repo-touching inputs** (a concept with footprint in this repo, a diff, a recap): use the project's active instructions already in context and go directly to the diff, call-sites, current source, or commits. Read `CONCEPTS.md` when canonical vocabulary matters. If the topic cannot be scoped from the input and existing context, allow one targeted root or workspace probe.

**Diff mode:** resolve the change (the `diff:` ref, or the most recent substantial change when the request points at one implicitly) and gather its evidence — the diff itself, the files it touches, any plan or solution doc that motivated it. Run JJ from the absolute target workspace root; verify revisions with `jj log`, then use [`jj diff`](https://docs.jj-vcs.dev/latest/cli-reference/#jj-diff) with `-r <verified-revision>` for a single change or `--from <verified-base> --to <verified-head>` for a range. Resolve a named PR's actual comparison endpoints, using repository-scoped `gh` with `GIT_DIR=$(jj git root)` from that root when applicable. **Empty range** or missing subject: do not silently explain something else. Report that before explaining an adjacent thing. Use a substitute only when the request permits it or the user agrees; name the substitution in the result and artifact `Subject` when present. Otherwise return the unresolved scope to the caller.

**Recap mode:** Do not pre-scan, count, or characterize the window in the main conversation. Instead dispatch a generic subagent directly at the extraction tier, seeded with `references/agents/work-recap-scout.md` and passed the resolved window, the absolute JJ workspace root, and `$RUN_DIR`. It returns an evidence summary with commit IDs and `file:line` pointers, and writes `recap-evidence.md`. **Empty window:** report the absence of activity and finish without an explainer artifact. If the degradation rule requires an inline pass, keep the scout's sources and budgets, still write `recap-evidence.md` when there is evidence, and form no view of the window until that pass is done.

**External concepts** (no footprint in this repo): skip repo grounding entirely — do not force repo context into the output. Research with whatever web tools are reachable. When none are, you may explain from model knowledge, but label that content **Unverified — from model knowledge, not checked against current sources** in the response or artifact metadata.

**Idea mode:** the idea is a fixed given. Explain its implications, mechanics, and trade-offs for the user's understanding. Never scope it (`ce-brainstorm`'s job), never generate and rank alternatives (`ce-ideate`'s job).

## Behavior and rationale

For a how question, trace the relevant trigger through its state changes, ownership boundaries, and effect. Inspect actual source and relevant tests; a filename or conversation claim does not establish behavior. Preserve the conditions and failure paths that matter to the requested use.

One pass is enough when that trace can name those boundaries without hand-waving. When one pass cannot, split the question into one slice per ownership boundary the answer depends on and dispatch a behavior-trace scout for each slice. Read `references/agents/behavior-trace-scout.md` and seed a generic subagent at the extraction tier with the question, its slice, and a distinct dossier path under `$RUN_DIR`. Dispatch the slices together. Two slices is the smallest split. More than four means the question is still unscoped: narrow it and trace again rather than adding scouts. Read each dossier from its path, and reconcile overlap or contradiction by reading the source. A gist is not the trace.

For a why question, look for the decision record: motivating docs, comments, JJ history, PR discussions, or linked issues. Run JJ and repository-scoped `gh` from the absolute target workspace root, with `GIT_DIR=$(jj git root)` for `gh`. Follow evidence to available sources when the local record cannot answer the question, within the request's source restrictions. Access to team chat is not permission to search it when the calling workflow makes that opt-in. Expand investigation to resolve material gaps, not to satisfy a source quota.

Code shows behavior, not necessarily intent. Cite documented reasons separately from supported inferences; report contradictions and unknowns. A missing search result does not prove there was no reason. Establish whether a historical constraint still applies before presenting it as a current requirement. When the explanation informs a change, make the relevant constraints and unresolved risks usable by that next step without selecting an approach for it.
