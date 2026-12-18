# Repo-local fixes (Phase 2)

## Inline health-check equivalent (Step 2 fallback)

When the bundled `scripts/check-health` is unavailable, perform these checks by hand and report the same findings:

1. Check optional tools with `command -v`: `agent-browser`, `gh`, `jq`, `ast-grep`, `ffmpeg`.
2. Locate the JJ workspace with `jj workspace root`; use that absolute directory for repository checks.
3. Check for obsolete `rocketclaw.local.md` at the workspace root.
4. Check whether `.rocketclaw/config.yaml` exists.
5. Check `.rocketclaw/config.local.yaml` and `.tmp/` ignore coverage with `python3 "$SKILL_DIR/scripts/ignore-health.py" "$workspace_root"` from that root. If the helper is absent or fails, read the applicable `.gitignore` rules and check existing tracked paths with `jj file list --ignore-working-copy -- .rocketclaw/config.local.yaml .tmp`; report uncertainty if the rules cannot be verified.
6. Compare `.rocketclaw/config.example.yaml` with `references/config-template.yaml` when the template is readable; otherwise report that the example refresh must be done manually.
7. Check the OpenCode user-level delegation prerequisite in `SKILL.md`, including higher-precedence config sources. Report missing or unverified effective depth separately from project issues.
8. Check the config layers with `scripts/config-refresh.py status --repo "$workspace_root"` and declared packs with `scripts/packs-resolve.py --check-drift` from the workspace root, when available.

This file is read at two points: from Step 2 whenever the bundled health script is unavailable, for the inline equivalent above; and before any Phase 2 write, once Step 3 has decided that a writable checkout exists and which reported issues need remediation. Ask with the blocking question tool `references/communication.md` names. Maintaining the generated example files is the work this phase does on its own — Step 5's refresh and its removal of the superseded `config.local.example.yaml`. Every change to a user-owned file is offered and applied only if the user approves.

## Phase 2: Fix Repo-Local Issues

Resolve the workspace root with `jj workspace root`. Run repository commands from that absolute directory. All paths below are relative to it.

### Step 4: Remove Obsolete Local Config

If `rocketclaw.local.md` exists at the workspace root, explain that it is obsolete because review-agent selection is automatic and surviving machine-local settings now live in `.rocketclaw/config.local.yaml` (the optional override). Team defaults live in `config.yaml`.

Ask whether to delete it now. Delete only if the user approves.

### Step 5: Refresh Example Config

Copy `references/config-template.yaml` to `<repo-root>/.rocketclaw/config.example.yaml`, creating the directory if needed. This file is committed to the repo and should always reflect the latest available settings. When the health report says the example was written by a newer plugin, leave it alone, so an older plugin never rolls it back.

If leftover `<repo-root>/.rocketclaw/config.local.example.yaml` remains after the new example exists, treat it as stale generated example (not user config) and remove it with `trash` (never `rm`).

If the bundled template cannot be located by the current platform, print the source template path that failed and tell the user the example config could not be refreshed automatically.

### Step 5a: Refresh Repo Config Files

When the health report says `config.yaml` was written from an older template, names a retired config key in either file, or calls `config.local.yaml` a full copy of the old local template, read `references/config-refresh.md` and follow it. A file the report says was written by a newer plugin, or cannot be refreshed, stays untouched.

### Step 6: Create Repo Config If Missing

If `.rocketclaw/config.yaml` does not exist, offer to create it, even when health is otherwise green. Explain that the team can enable settings in this shared file, and that leaving them commented out or declining keeps the defaults.

If the user approves, copy `references/config-template.yaml` to `<repo-root>/.rocketclaw/config.yaml`. Change an existing `config.yaml` or `config.local.yaml` only through Step 5a's verified refresh or the repairs below.

If `config.local.yaml` already exists, leave it. After creating (or if both files already exist), name ordinary local keys that would shadow the new team file. If local still has `docs_root`, say it is ignored and offer to move it into `config.yaml`.

Do not create `config.local.yaml`.

### Step 6a: Repair Invalid Implementation Preferences

When the health report marks the implementation engine unavailable or invalid, or reports malformed dormant `work_engine_preferences`, do not guess the intended models. Step 5a handles retired keys such as `work_engine_target`. Explain the exact reported problem and show an ordered replacement block with `harness: opencode` and the user's intended OpenCode model IDs, or use `work_engine_mode: off` if the user wants the session model. Use OpenCode's native model list to verify availability. Edit the layer that supplied the failing value after preview, preserving unrelated settings. Re-run the health check and verify the result matches the approved configuration.

When the health report warns about `work_engine_effort`, keep the preference order. Confirm which variant the selected OpenCode model supports and the user wants, then preview a map with an `opencode` entry or omit the setting to use the model default. Edit the layer the warning names and re-run the health check.

### Step 6b: Repair Invalid `docs_root`

When the health report marks `docs_root` invalid, explain the exact reason it gave (absolute, escapes the repo, `..` traversal, repo root, JJ or Git metadata, or a non-directory component) and the consequence: skills cannot write artifacts until it is fixed. `docs_root` is read only from `.rocketclaw/config.yaml`. If it is in `config.local.yaml`, say it is ignored and offer to move it into `config.yaml`. Offer to correct the tracked value to a valid repo-relative directory or remove it to restore the default `docs`. Edit only those keys after approval, then re-run the health check and verify the resolved root.

### Step 7: Ensure Local Config Is Gitignored

If `.rocketclaw/config.local.yaml` exists and is not covered by JJ ignore rules, offer to add:

```text
.rocketclaw/*.local.yaml
```

Append the entry to the repo-root `.gitignore` only if the user approves. Do not overwrite unrelated `.gitignore` content.
If the path is already tracked, an ignore rule alone cannot untrack it. Report that separately and keep the file and its history unless the user authorizes a specific remediation.

### Step 8: Offer To Ignore Local Scratch Space

Skills keep temporary files under local `.tmp/`. If the health probe shows that the root directory is not covered, offer to add:

```text
/.tmp/
```

Append the entry to the repo-root `.gitignore` only if the user approves. Do not overwrite unrelated `.gitignore` content.

Check coverage whether or not the path exists. When coverage is unknown, report why instead of assuming the rule is missing. When the directory already contains tracked paths, report them separately.

### Step 9: Point Agents At The Knowledge Store, And Offer The Standing Directives

Runs whenever the repository has a root agent-instructions file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or the equivalent this project uses). When one file only `@`-includes another, the substantive file is the target. No such file: skip this step and say so in the summary; setup never creates one.

**Outcome:** an agent that reads the file learns that the knowledge store exists at the resolved `<root>/solutions/` and when it is relevant, and the file carries a standing instruction for capturing learnings and one for the agent's own chat replies if the user wants them. Each addition is offered separately, previewed with its exact placement, and applied only on approval.

Keep every addition outside any block another tool manages, marked by start and end lines such as `<!-- NAME_START -->` and `<!-- NAME_END -->`. That tool rewrites the block on its next sync, so an edit inside it is lost or breaks the checksum the tool keeps. When the only fitting spot is inside such a block, place the addition right after the block if it still reads naturally there; otherwise report it in the summary instead of writing it.

**Store mention.** Read the file and judge semantically, not by string match, whether a reader would learn three things: a store of documented solutions exists at the concrete path, enough of its shape to search it (categories, YAML frontmatter fields such as `module`, `tags`, `problem_type`), and that it is relevant when implementing or debugging in a documented area. When the spirit is met, offer nothing. Otherwise draft the smallest addition in the file's own style: one line in the closest existing section (a directory listing, architecture tree, conventions block) beats a new heading, and a new heading is the last resort. Keep the tone informational, not imperative, because an imperative causes redundant reads when a workflow already searches. Write the concrete resolved path, never the `<root>` placeholder, since people and plugin-less agents read this file. Calibration for a directory listing:

```text
<root>/solutions/  # documented solutions to past problems (bugs, best practices, workflow patterns), organized by category with YAML frontmatter (module, tags, problem_type)
```

**Compounding directive.** Offer it only when the repository treats the store as committed knowledge: verify the relevant committed revision and check from the absolute workspace root with `jj file list --ignore-working-copy -r "$revision" -- "$artifact_root/solutions"`; at least one file must be present. The offer also applies when the user just accepted the store mention. Skip the offer if a standing instruction already invokes `ce-compound` at a completion checkpoint and leaves qualification to the skill. If agents are told to judge whether a lesson deserves a document first, offer to replace that instruction with the matching bundled variant, so lessons that belong in a test or standard are also captured. The choices are ask first, capture automatically, or leave instructions unchanged.

Insert the chosen variant verbatim from `assets/compounding-directive.md` in this skill's directory; the wording is pinned by a test, so do not paraphrase it. Place it beside the store mention when that landed in a conventions or working-agreement block, otherwise in the block where the file states how agents should work. Match the surrounding form (a bullet in a bullet list, a paragraph in prose). Say where the text would go and what it asks agents to do, and show the exact text if the user asks. Append only on approval and leave the rest of the file untouched.

**Chat-register directive.** Offer it whenever this step runs. Skip the offer only when the file already carries an instruction that covers all three parts of the bundled one: the report boundary (a user-facing report, summary, or handoff about to be written), the invocation (use the `ce-noslop` skill for that writing), and the exclusions (code, config, verbatim quotes, text the user asked to post as written). A partial instruction, such as one naming only the boundary or a generic "write plainly", or an unrelated writing rule still gets the offer. The user should learn that agents' reports and summaries would then be written plainly, without AI writing habits, and that code and text they asked to post as written are untouched.

Insert the text verbatim from `assets/noslop-directive.md` in this skill's directory; do not paraphrase it. Place it beside the compounding directive when that landed or already exists, otherwise where the compounding directive would go. Match the surrounding form. Say where the text would go and what it asks agents to do, and show the exact text if the user asks. Append only on approval and leave the rest of the file untouched.

Report all three outcomes in the Phase 3 summary.

### Step 10: Offer Starting Drafts Of The Project's Review Docs

Read `references/project-docs.md` from this skill's directory and follow it. It makes one offer to draft or update `CODING_STANDARDS.md`, `REVIEW.md`, and the agent-instructions lines and AI reviewer files that point to them, built from the repository's own review history, and writes nothing until the user approves the drafts.
