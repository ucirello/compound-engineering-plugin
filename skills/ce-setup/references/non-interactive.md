# Non-interactive runs

A non-interactive run has no one to answer a question, so it asks none, in any phase. With no user present, whoever reviews the pull request it opens does the approving. So the run applies only what a reviewer can judge from that pull request, and lists everything else for a person to decide.

**Outcome:** the checkout's generated files, and the review docs the run was asked for, are current and published as one pull request. Every change only a person can decide is listed in that pull request instead of made. A `standards` run covers only the review docs, as it does interactively. A run that finds nothing to change writes nothing and opens no pull request.

## What a run applies and what it only reports

Apply a write when a reviewer can judge it from the pull request alone. That covers generated output (Step 5's example refresh), the `.gitignore` entries of Steps 7 and 8, and, when the invocation asked for review docs, the drafts and pointer lines `references/project-docs.md` produces. It also covers Step 5a's refresh of `config.yaml`: the pull request body lists every change with its reason, and the script's verification shows nothing else moved. After passing the clean-workspace check below and aligning to the verified refresh head, restore only `.rocketclaw/config.yaml` from the verified current default-branch revision with `jj restore --from "<verified-default-revision>" -- .rocketclaw/config.yaml`. Refresh that copy on a reused refresh line of work so edits the team made on the default branch since the PR opened are kept.

Report a write instead of making it when it needs a choice only a person can make, removes content a person wrote, changes a file the pull request cannot show, or changes this machine rather than the checkout. That covers creating `config.yaml`, every change to the gitignored `config.local.yaml`, deleting the obsolete root-local settings file, repairing `docs_root` or the `ce-work` engine settings, every Step 9 addition, moving rules out of an agent-instructions file or an AI reviewer's file, removing the legacy Codex tool map, and warming a legacy npm cache. Report a missing OpenCode delegation-depth setting using `references/opencode-config.md`; never edit the user's global OpenCode config.

A run that did not ask for review docs leaves them alone. It reports whether they exist, because a repository without them has made a valid choice.

A Compound Pack scaffold needs the user's approval. `references/pack-scaffold.md` already says what a non-interactive request for one does: it prints the preview and writes nothing.

## Review docs

Follow `references/project-docs.md`, with these differences:

- There is no offer and no in-session preview. The pull request body carries the preview: each rule added, changed, or retired as one plain line with the pull requests, commits, or records behind it, then a **Recommended** section listing everything this run only reported.
- A new rule also needs its defect class to appear more than once in the evidence. A scheduled run sees a short window, and a single finding in it is more often a one-off than a convention. Changing or retiring an existing rule needs only the ordinary evidence.
- Earlier refresh pull requests are evidence too. If one dropped a rule during review, or was closed without merging while it proposed the rule, leave the rule out unless evidence newer than that decision supports it.

## Publishing

Resolve the target's absolute JJ workspace root and run commands there. For repository-scoped `gh` queries, obtain and export `GIT_DIR=$(jj git root)` after verifying that `jj git root` succeeded. If `jj status` and the working-copy diff show uncommitted or conflicted work before the run writes anything, write nothing and report why.

Use `ce-setup/refresh-<YYYY-MM-DD>` as the publication bookmark so later runs can find this run's pull request. If the newest eligible open refresh PR already uses a head branch starting with `ce-setup/refresh`, keep that remote branch and matching bookmark identity. Verify the PR head repository, remote, bookmark and exact commit before aligning the clean workspace with `jj new "<verified-pr-head>"`; an empty `@` directly above it is already aligned. If there is no eligible refresh PR, start a new change with `jj new "<verified-default-revision>"` and pass the new publication bookmark to the publishing skill. Never move the default bookmark. If the target is ambiguous or alignment would overwrite unrelated content, report the blocker.

After writing, invoke `ce-commit-push-pr` with `mode:pipeline` and pass the verified publication bookmark and PR target. For an existing refresh PR, request the authorized factual description update from this run explicitly: keep unrelated user-authored text and links, and include the changes and recommendations required above. If pipeline mode leaves the body unchanged after a successful push, verify the resulting PR and its head, fetch the current body, and update only the setup-owned sections with `gh pr edit` in the verified `GIT_DIR` context. Keep any body file under the workspace's `.tmp/`. Read back the result and report any failed or unverified update. Do not re-run the push pipeline for a body-only refresh.

## Ending

Write the Phase 3 summary without its closing question. End with one line a caller can parse: `Setup complete: <pull request URL>` when the run published, or `Setup skipped: <reason>` when it wrote nothing or could not publish, naming any bookmark it left behind.
