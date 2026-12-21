# Input Triage

Read this before classifying the invocation, discovering a plan, or deciding whether normal implementation may begin. It covers resolving the source, parsing the mode token and its optional carriers, recognizing a recovery request, classifying plan readiness, discovering the latest plan, and deciding how a bare prompt enters. Return to the main `SKILL.md` flow: the resolved source, the execution class, which side runs the shipping steps (this skill standalone, or the caller), and any typed engine or recovery binding. Do not perform implementation writes here.

## Input Document

The **input document** for this run is the input this skill was invoked with — present in the current prompt or conversation, whether the user provided it directly or a calling skill passed it (e.g. `lfg` in `mode:return-to-caller`, which passes a plan path or a work statement). It may be a plan or spec path, a `mode:` token followed by a path, or a bare work prompt. This reference calls it `<input_document>`; if nothing was provided, treat `<input_document>` as blank.

Invocation origin is not observable or relevant: apply the same source-resolution rules whether the user invoked `ce-work` explicitly or the host selected it automatically.

## Artifact Root

This skill discovers plans under `<root>/plans/`. Resolve `<root>` when you first compose a `<root>/` path (per the block below), never before you need it. A write to `<root>/...` and a read of `<root>/solutions/` both count as composing a `<root>/` path, so either one triggers resolution; only a run that touches no `<root>/` path at all -- a scratch-only or no-repo flow -- skips it; pass the resolved path to any subagent, not the config.

<!-- ce-docs-root:start -->
**Resolve the artifact root `<root>` before composing any artifact path.**

- **Read** `docs_root` from `<repo-root>/.rocketclaw/config.yaml` only (`<repo-root>` = `jj workspace root`). Do not read it from `config.local.yaml`. Unset -> `<root>` is `docs`, exactly as before.
- **Validate** a set value: a repo-relative directory whose real, symlink-resolved path stays inside the workspace and is neither its root nor under `.jj/` or `.git/`. Otherwise stop with an error naming `docs_root` and the value -- never fall back to `docs`.
- **Use** `<root>` as the sole artifact location: create it if absent, compose each path as `<root>/<subdir>` with this skill's own subdirectory, and never also read `docs`.
<!-- ce-docs-root:end -->

## Recovery and Control Grammar

**Recovery activation comes first.** A request to resume, inspect, stop, or clean up a run uses `references/cross-model-execution.md` with its explicit id. Validate `^[A-Za-z0-9._-]{1,128}$` with at least one non-period character. Ask for a missing id rather than guessing or discovering a plan.

**Otherwise parse a leading mode token.** Strip `mode:return-to-caller` (or `mode:caller-owned-tail` / `caller:lfg`) and read `references/return-to-caller.md`. Before the source, accept one `implementation_model:<compact-json>` then one `implementation_run:<safe-id>`, both optional. The JSON has exactly `mode` (`prefer` or `require`), `model` (non-empty OpenCode model ID or `null`) and `source` (non-empty provenance). Read a legacy `implementation_engine:` carrier solely as an intent record: validate its four fields (`mode`, `target`, `model`, `source`), preserve target and model constraints, and resolve the route under `execution-engines.md`. Reject malformed, conflicting, duplicated or out-of-order carriers. A run carrier selects only recovery; do not replace the recorded route or source. The remaining text is the plan path or an already-sized work statement. Require source text unless recovering by id; return blocked rather than sending a caller's work statement back to planning. Without carriers, standing configuration remains eligible.

Keep discovery read-only until the route and initial canonical state are recorded. Do not run tests, builds, formatters, installs, or generation in triage; their ignored/untracked effects would corrupt the starting baseline.

**Resolve a session-carried plan before blank or bare-prompt classification.** When the current request is continuation language such as "proceed" and the conversation identifies exactly one current plan for this work — a plan/spec path or an in-conversation brief from `ce-plan` — that was authored, selected, or accepted, treat it as `<input_document>`. A brief enters as a bare prompt with `source_kind: prompt`. If multiple session plans are plausible, ask which one; do not choose by recency. Do not replace a concrete new work request with an unrelated earlier plan. This rule depends only on visible conversation state, never on whether invocation was explicit or automatic.

## Source Classification

Determine how to proceed based on what was provided in `<input_document>` after any mode token is stripped.

**Tracker reference** (`<input_document>` passes a ticket reference such as `#123`, `ABC-123`, or an issue URL): read that ticket through whatever interface the tracker exposes and state its title to the user before any implementation or investigation starts, including the bare-prompt scan. When the ticket links or names a plan or specification document that exists, read that document and take it as the input under **Plan document** below; the ticket summary does not replace it. If the title cannot be read, say that instead of guessing one, and ask for the ticket's content when the input alone does not define the work. When no reference was passed, there is no ticket to state: do not invent one.

**Plan document** (input is a file path to an existing plan or specification): resolve the canonical document before classification. Follow an explicit supersession notice to its canonical path only when the linked document's contents establish that it represents the same requested work; otherwise stop for clarification. Then inspect its contents, using a section map for long documents. Metadata describes the artifact; an old readiness label is not execution authority.

- A non-code deliverable, including `execution: knowledge-work`, follows `references/non-code-execution.md` instead of the code workflow.
- A Product Contract without enough implementation direction needs `ce-plan` enrichment. An approach-only or answer-seeking document is not an implementation plan.
- Proceed only when the intended code work, scope, and verification are sufficiently defined and no launch-blocking question remains. For unified plans, inspect the Product Contract, Planning Contract, Implementation Units, Verification Contract, and Definition of Done. Judge legacy plans and saved briefs by the same sufficiency condition without requiring unified headings.
- Verify material existing prerequisites for the active work against the repository before implementation. If the plan depends on something that is unavailable or contradicts current code, resolve it within the agreed scope or return the blocker; do not invent a substitute that changes the contract. Explicitly planned additions need not exist yet. Deferred implementation details remain the executor's work.

Then continue using the reader strategy in `references/work-intake.md`. Do not require a metadata repair before working from an otherwise sufficient plan.

**Blank invocation latest-plan discovery:** when `<input_document>` is blank, glob `<root>/plans/*.md` and `<root>/plans/*.html` and inspect the newest candidate's contents using the same canonical resolution and classification. If same-basename format siblings have no clear canonical path, ask which to use. Do not silently skip a newer incomplete or non-code artifact to execute an older plan; ask for an explicit path or `ce-plan` enrichment.

**Bare prompt** (input is a description of work, not a file path): read `references/work-intake.md` and follow its scan-and-route steps. Trivial work (1–2 files, no behavioral change) skips the task list but still resolves the native model route and required verification before writing. If discovery cannot state a concrete goal, bounded scope, and authoritative verification, clarify before dispatch.
