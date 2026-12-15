# Non-interactive runs

A non-interactive run has no one to answer a question, so it asks none, in any phase. With no user present, whoever reviews the pull request it opens does the approving. So the run applies only what a reviewer can judge from that pull request, and lists everything else for a person to decide.

**Outcome:** the checkout's generated files, and the review docs the run was asked for, are current and published as one pull request. Every change only a person can decide is listed in that pull request instead of made. A `standards` run covers only the review docs, as it does interactively. A run that finds nothing to change writes nothing and opens no pull request.

## What a run applies and what it only reports

Apply a write when a reviewer can judge it from the pull request alone. That covers generated output (Step 5's example refresh), the `.gitignore` entries of Steps 7 and 8, and, when the invocation asked for review docs, the drafts and pointer lines `references/project-docs.md` produces. It also covers Step 5a's refresh of `config.yaml`: the pull request body lists every change with its reason, and the script's verification shows nothing else moved. On a reused refresh bookmark, restore only `.rocketclaw/config.yaml` to the new run change with `(cd "$workspace_root" && jj restore --from "$verified_default_head" -- .rocketclaw/config.yaml)` before refreshing it, so edits merged since the pull request opened are kept. Do this only after the clean-workspace check below.

Report a write instead of making it when it needs a choice only a person can make, removes content a person wrote, changes a file the pull request cannot show, or changes this machine rather than the checkout. That covers creating `config.yaml`, every change to the gitignored `config.local.yaml`, deleting `rocketclaw.local.md`, repairing `docs_root` or the `ce-work` engine settings, every Step 9 addition, moving rules out of an agent-instructions file or an AI reviewer's file, removing the legacy Codex tool map, and changing the user-level OpenCode depth setting.

A run that did not ask for review docs leaves them alone. It reports whether they exist, because a repository without them has made a valid choice.

A Compound Pack scaffold needs the user's approval. `references/pack-scaffold.md` already says what a non-interactive request for one does: it prints the preview and writes nothing.

## Review docs

Follow `references/project-docs.md`, with these differences:

- There is no offer and no in-session preview. The pull request body carries the preview: each rule added, changed, or retired as one plain line with the pull requests, commits, or records behind it, then a **Recommended** section listing everything this run only reported.
- A new rule also needs its defect class to appear more than once in the evidence. A scheduled run sees a short window, and a single finding in it is more often a one-off than a convention. Changing or retiring an existing rule needs only the ordinary evidence.
- Earlier refresh pull requests are evidence too. If one dropped a rule during review, or was closed without merging while it proposed the rule, leave the rule out unless evidence newer than that decision supports it.

## Publishing

Name the JJ publication bookmark `ce-setup/refresh-<YYYY-MM-DD>` so later runs can find this run's pull request. When an open pull request from a bookmark starting with `ce-setup/refresh` exists, verify the newest such pull request's head repository, remote bookmark and commit; base the run on that exact head so the pull request is updated. Otherwise base the run on the verified default remote bookmark. From the absolute workspace root, use `jj new <verified-head>` for the working change and keep the chosen publication bookmark for the publishing handoff. Never move the default bookmark. Run repository-scoped GitHub CLI calls as `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`.

If `jj status` or `jj diff --summary -r @` from the absolute workspace root shows unrelated changes or conflicts, write nothing and report that. Preserve ignored work. Do not switch to an ambiguous head or move unrelated changes.

After writing, invoke the `ce-commit-push-pr` skill with `mode:pipeline` to compose the change description, publish the selected bookmark, and open or update the pull request. On reuse, the verified run results in the description are factual maintenance: when freestanding pipeline mode leaves the description alone, update the run-owned summary directly after publication, preserving unrelated user-authored content and existing issue links. This scheduled run authorizes that factual update; optional description rewrites remain outside its scope.

## Ending

Write the Phase 3 summary without its closing question. End with one line a caller can parse: `Setup complete: <pull request URL>` when the run published, or `Setup skipped: <reason>` when it wrote nothing or could not publish, naming any branch it left behind.
