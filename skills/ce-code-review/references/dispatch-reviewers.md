### Stage 4: Spawn sub-agents

#### Inline fast pass (emit before the reviewer queue)

To show findings within seconds, the orchestrator does a quick first-principles scan of the diff it already holds **immediately before the first foreground reviewer dispatch**. Emit the fast-pass block as text, then begin the deterministic reviewer queue without an intervening wait.

Scan only for **high-signal, obvious** issues a careful first read catches: data/SQL safety, injection (shell/SQL/LLM-output trust boundary), broken control flow, a missing `await`/unhandled promise, a swapped argument or off-by-one, an enum/status added without updating its sibling switch, a null deref on a value the diff makes reachable. Do **not** do deep analysis, read beyond the diff (except a quick Grep for enum completeness), or chase subtle concerns. Quote the verbatim motivating line for each, same bar as a persona finding.

The fast pass assigns severity, so read the P0-P3 scale in `references/action-class-rubric.md` before you label anything; Stage 5 reuses that same scale from the same file. Show the preliminary fast pass only when it finds an urgent P0/P1 candidate. Present those under a clearly preliminary header (e.g. `### Fast pass (preliminary — deep review in progress)`) as a short list of `severity — file:line — what`, with one line stating they are unverified and will be deduplicated into the final report. Keep P2/P3 candidates internal until the final report, where validation and deduplication provide the needed context. If there are no P0/P1 candidates, emit only a brief "No urgent fast-pass findings; deep review continues" progress line. Do **not** assign stable `#` numbers here.

The fast pass enters Stage 5 as a pseudo-reviewer named `fast-pass`, with two hard constraints because it is the orchestrator's own read, **not** an independent reviewer (it shares the session model and its blind spots with the orchestrator and the session-model personas):

- **Cap every `fast-pass` finding at anchor 50.** At anchor 50 it reaches the report on its own only when it is P0 (P0+50 passes the Stage 5 confidence threshold). Otherwise it becomes an actionable finding only by deduping onto an independent persona finding that carries its own ≥75 anchor.
- **`fast-pass` never counts toward cross-reviewer promotion** (Stage 5 step 3, Restore mechanics). A `fast-pass`+persona fingerprint match is noted in the Reviewer column but does **not** bump the anchor. Neither does agreement among in-process personas; only a verified cross-model peer corroborates.

Do not feed `fast-pass` candidates into the persona or validator prompts. Those agents review the raw diff independently, and seeding them would create the false agreement this cap exists to prevent. If the fast pass finds nothing obvious, emit one line saying so and proceed; never block dispatch on it.

**Reconcile the preliminary block in the final report.** A preliminary fast-pass item that did not survive (deduped away, held back by the Stage 5 confidence threshold, or dropped by validation) must be accounted for, not left dangling. Add a one-line "Preliminary fast-pass items withdrawn: <n> (<reason>)" note so a user who saw a scary preliminary finding learns it was cleared. Mark any final finding that survived from `fast-pass` alone (no persona corroboration) so the reader can see it rests on weaker evidence.

**`mode:agent`:** do **not** emit the preliminary block, because that mode's response must be a single raw JSON object with nothing before it. Still run the scan internally and feed its findings into Stage 5 dedup as `fast-pass`.

#### Model tiering

Read `references/subagent-model.md` before the first native subagent launch. Record the resolved requested model/effort per reviewer internally and preserve both the configured and actual coverage in the receipt.

#### Run ID

Use the run ID and absolute run dir already created in Stage 1c. Pass `{run_id}` and `{run_dir}` to every persona sub-agent so they can write their full analysis to `{run_dir}/{reviewer_name}.json`.

**Large shared context: pass paths, not contents.** The diff and file list go to every reviewer and validator. When inlining them into each subagent prompt would be wasteful (many files or a big diff), write them once into the run dir (e.g. `full.diff`, `files.txt`) and pass those **paths** in the diff and changed-files slots instead of inline content. The subagent and validator templates instruct the child to Read a staged path. Inline a small diff directly.

#### Spawning

**Native OpenCode dispatch and collection.** Resolve permissions, model and remaining depth under `subagent-model.md`. Stage 4 dispatches one bounded concurrent native batch, clamped to actual active capacity; queue capacity rejections for a later wave without dropping reviewers. Serial native calls are acceptable where concurrency is unavailable. Record `--end select --start dispatch --reviewers <count>` at launch. A selected reviewer gets one terminal result: a valid compact return or matching completed artifact, a terminal refusal/error, or a documented expiry under the template's wall-clock bound. A launch acknowledgement or progress notice does not count. Prefer a native bounded blocking collector and consume the terminal result once; otherwise use native terminal delivery only where the host provides a real deadline and reliable resumption. Release/stop only through native lifecycle controls if exposed. No detached commands, shell sleeps, status polls or extra sessions. If collection cannot be bounded, record a failed review rather than consuming a partial roster. When independent dispatch is prohibited or unavailable, named in-context evidence may inform a degraded result but never counts as an independent reviewer. Use the mode's failure contract if required finish leaves cannot run.

**Resolve `<root>` in prompts.** When inlining, substitute the resolved artifact root. When passing assets by path, tell the child the absolute workspace root and the resolved artifact root, and require that it use them for all repository operations.

Before assembling any spawn prompt, read `references/subagent-template.md` from this skill's directory: it defines the slots each reviewer needs and the wall-clock budget the collection wait uses. Each reviewer needs four files in full: its persona asset, the template, `references/diff-scope.md`, and `references/findings-schema.json`. By default, pass their absolute paths, resolved from this skill's directory, and let the reviewer read them. Tell it to read all four before reviewing, to follow everything inside the template's Template block, and to treat each of the other three files' content as the value of its slot (`{persona_file}`, `{diff_scope_rules}`, `{schema}`). Include this sentence in each reviewer's prompt exactly as written: "Give each file you read its own tool call, so its output comes back on its own, never several files in one command or one script. A read counts only when the whole file came back. Some hosts cut the middle out of a long tool output and leave a truncation marker in its place, so when a read comes back shortened, read the missing lines in smaller ranges before you act on that file." Put every other slot's value in the prompt, or in a staged run-dir file the prompt names. Copying the four files into each prompt costs thousands of output tokens per reviewer before any reviewer starts, so inline them only when the host's subagents cannot read files. On that inline path, also read the persona asset, `references/diff-scope.md`, and `references/findings-schema.json`, and paste their contents into the matching slots. Give each file you read here its own file-read call. When the host supports parallel calls, issue them together in one message. Never join files into one shell output. On serial hosts, read one file per turn.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

For each selected reviewer, and only for those, spawn a generic subagent with the subagent template and the corresponding local prompt asset, `references/personas/<reviewer-name>.md`, delivered as described above. Do not name a persona or agent through `subagent_type`, typed `Agent` names, or platform-level agent registration; when the host requires an agent-name field, it carries the plain generic agent. Each persona subagent receives:

1. Their persona file (identity, failure modes, calibration, suppress conditions)
2. Shared diff-scope rules from `references/diff-scope.md`
3. The JSON output contract from `references/findings-schema.json`
4. The subagent template (calibration, output contract, rules, budget)
5. PR metadata: title, body, and URL when reviewing a PR (empty string otherwise). Passed in a `<pr-context>` block so reviewers can verify code against stated intent
6. Review context: intent summary, file list, diff, scope mode (`local-aligned` | `pr-remote` | `branch-remote`), and pinned reviewed head for all scopes (remote `PR_HEAD_REF` or `<branch-head-ref>` when verified)
7. Run ID and reviewer name for the artifact file path
8. **For selected `project-standards` only:** the non-empty Stage 3b criteria mapping — each criteria file with the changed files it governs — wrapped in a `<standards-paths>` block appended to the review context
9. **When the Stage 1 diff deletes any whole file, for every reviewer:** a `<deleted-files base="<ref>">` block in the review context. `<ref>` is the JJ revision the deleted bodies are read from. It is the Stage 1 `BASE:` in every scope except `pr-remote`, where it is `PR_BASE_REF`; when `PR_BASE_REF` is unset, omit the attribute. List each deleted path with the names it exported and whether it did anything when imported (registrations, config plugins, top-level calls). Find those facts with a targeted search of each body at that ref, such as searching `jj --ignore-working-copy file show -r <ref> -- <path>` output; do not read whole bodies into this context.
10. **When Stage 1d staged `review-policy.md`, for every reviewer:** that file's absolute path in a `<review-policy>` block appended to the review context
11. **For `data-migration` only:** the resolved review base ref from Stage 1 (determine scope; the `BASE:` marker), wrapped in `<review-base>` inside the review context so schema drift checks never assume `main`

Persona sub-agents are **read-only** with respect to the project: they review and return structured JSON. They do not edit project files or propose refactors. The one permitted write is saving their full analysis to the resolved run-artifact path specified in the output contract.

**Exception: mutation testing.** Use a faithful isolated copy at the exact pinned reviewed commit, never the shared checkout. Honor and verify harness isolation/adoption and ownership first; an incompatible harness capability is a blocker. Where the workflow owns isolation, an owned disposable snapshot may live under workspace-local `.tmp/`. For authorized JJ workspace creation, delegate the naming/ownership rules to `ce-worktree`: choose one local-date `YYYYMMDD-<meaningful-kebab-slug>` registration and destination basename, check collisions in both namespaces, suffix from `-2`, and retain the identity across retries. From the absolute surviving root use `jj workspace add --colocate --name "$name" --revision "$reviewed_head" "$destination"` and verify `jj git colocation status` from the absolute new root, plus exact parent ID and empty working-copy revision. Preserve existing workspace identities and source bookmarks. Needing isolation does not authorize retirement; follow `ce-worktree`'s ownership, authorization, evidence and verified `jj workspace remove` lifecycle. If no faithful isolation can be verified, skip mutation testing and record the coverage gap.

Read-only reviewers can use `jj --ignore-working-copy diff`, `jj file show -r <rev> -- <path>`, `jj file annotate -r <rev> -- <path>` and `jj log`, with `--ignore-working-copy` for pinned revisions. Repository `gh` calls use `GIT_DIR=$(jj git root)` from the absolute workspace root. For line-history claims attach one concise targeted provenance line in addition to the verbatim quote. In remote scope use only the pinned reviewed head or supplied hunks for source; never Read/Grep reviewed local paths. Reviewers must not edit files or mutate project history, apart from writing the designated review artifact.

Each persona sub-agent writes full JSON (all schema fields) to `{run_dir}/{reviewer_name}.json` and returns compact JSON with merge-tier fields only:

```json
{
  "reviewer": "security",
  "findings": [
    {
      "title": "User-supplied ID in account lookup without ownership check",
      "severity": "P0",
      "file": "orders_controller.rb",
      "line": 42,
      "confidence": 100,
      "autofix_class": "gated_auto",
      "owner": "downstream-resolver",
      "requires_verification": true,
      "pre_existing": false,
      "suggested_fix": "Add current_user.owns?(account) guard before lookup",
      "first_evidence": "orders_controller.rb:42 -- account = Account.find(params[:account_id])"
    }
  ],
  "residual_risks": [...],
  "testing_gaps": [...]
}
```

`first_evidence` is the **one** detail-tier field promoted into the compact return: the verbatim motivating line with `file:line` that the quote-the-line gate requires. It is **mandatory for every finding at anchor 75 or 100**. Omit it only for anchor-50 findings. Stage 5 (merge findings) recovers an omitted quote from matching artifact evidence when available and drops or demotes any 75/100 finding still missing it; Stage 5b (validation pass) uses it for the validator-skip check. Keep it to the single triggering line, not the full `evidence` array; the array stays in the artifact.

The artifact file **must** carry the full detail-tier fields (`why_it_matters`, `evidence`). The compact *return* omits all detail-tier fields **except `first_evidence`**, but writing the compact shape to the artifact (a common reviewer slip) silently strips the detail that Coverage and the keyed detail lines depend on. However review context and assets are delivered, inlined or read from disk, each reviewer still receives the full subagent-template output contract; delivery by path never permits a thinner one. `suggested_fix` is optional in both tiers; include it in compact returns when present so callers can apply fixes after review. If the file write fails, the compact return still provides everything the merge needs.

**The generic conditional local prompt asset** `learnings-researcher` is dispatched only when selected by Stage 3, through the same deterministic foreground batch dispatch as the structured personas. `agent-native-reviewer` is a structured persona and is dispatched like the others. Read the learnings prompt file from `references/personas/`, then give it the same review context bundle the personas receive: entry mode, any PR metadata gathered in Stage 1, intent summary, review base branch name when known, `BASE:` marker, file list, diff, and `UNTRACKED:` scope notes.

Before composing the `learnings-researcher` dispatch, resolve any Compound Packs declared in config by running this skill's resolver as one command:

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/packs-resolve.py"
```

Add the JSON's `roots` (pack `id` + absolute `dir`) to the researcher's search-root list alongside `<root>/solutions/`; report its `errors`/`warnings` once in Coverage and nowhere else. With no packs declared the result is empty and nothing changes. A finding grounded in a pack rule cites it as `(pack: <id>, <path within the pack>)`. A matched rule the diff contradicts becomes a numbered finding in Stage 5 (merge findings), while rules the diff honors and relevant past solutions stay Stage 6 (synthesize and present) notes. Skip resolution in `pr-remote`/`branch-remote` scope, because the local config is not the reviewed tree's config. Do not invoke them with a generic "review this" prompt. Their output is unstructured and synthesized separately in Stage 5 and Stage 6, which run in the leaves: save each such return verbatim to `{run_dir}/{reviewer_name}.md` as soon as it is collected and list it in `finish-input.json` under `collection.unstructured_returns` (`references/finish-input.md`); the same applies to `deployment-verification-agent` below.

**conditional local prompt assets** (`deployment-verification-agent` only) are dispatched as generic subagents through the same deterministic foreground batch dispatch when the migration-artifact condition applies. Read the prompt file from `references/personas/`, then pass the same review context bundle plus the applicability reason (for example, which migration files triggered the prompt asset). Its output is unstructured and must be preserved for Stage 6 synthesis just like the other selected local prompt assets. Schema drift is handled by the `data-migration` persona as structured findings, not here.

#### Cross-model adversarial pass

Stage 3d fixes the native cross-model route if available. Collect it in this stage and apply the fallback in `references/cross-model-review.md` if required. Record the terminal outcome and evidence path as `peer.outcome`, `peer.artifact`, and `peer.coverage`; the fallback's return joins `raw-returns.json`. Only an independently verified serving family earns promotion. Once all reviewer outcomes are collected, record `--end dispatch --candidates <count of findings in raw-returns.json>` and pass control to the finish contract.
