# Non-interactive runs

A non-interactive run has no one to answer a question, so it asks none, in any phase. With no user present, whoever reviews the pull request it opens does the approving. So the run applies only what a reviewer can judge from that pull request, and lists everything else for a person to decide.

**Outcome:** the checkout's generated files, and the review docs the run was asked for, are current and published as one pull request. Every change only a person can decide is listed in that pull request instead of made. A `standards` run covers only the review docs, as it does interactively. A run that finds nothing to change writes nothing and opens no pull request.

## What a run applies and what it only reports

Apply a write when a reviewer can judge it from the pull request alone. That covers generated output (Step 5's example refresh), the `.gitignore` entries of Steps 7 and 8, and, when the invocation asked for review docs, the drafts and pointer lines `references/project-docs.md` produces. It also covers Step 5a's refresh of `config.yaml`: the pull request body lists every change with its reason, and the script's verification shows nothing else moved. On a reused refresh bookmark, first restore `.rocketclaw/config.yaml` into the working change from the verified default-bookmark revision with `jj restore --from <verified-default-revision> --to @ -- .rocketclaw/config.yaml` from the target workspace's absolute root, so team edits since the PR opened are kept.

Report a write instead of making it when it needs a choice only a person can make, removes content a person wrote, changes a file the pull request cannot show, or changes this machine rather than the checkout. That covers creating `config.yaml`, editing or untracking `config.local.yaml`, deleting the obsolete plugin local-config file, repairing `docs_root` or the `ce-work` engine settings, every Step 9 addition, moving rules out of an agent-instructions file or an AI reviewer's file, removing the legacy Codex tool map, and changing OpenCode configuration. Report an unmet delegation-depth prerequisite using the instructions in `SKILL.md`.

A run that did not ask for review docs leaves them alone. It reports whether they exist, because a repository without them has made a valid choice.

A Compound Pack scaffold needs the user's approval. `references/pack-scaffold.md` already says what a non-interactive request for one does: it prints the preview and writes nothing.

## Review docs

Follow `references/project-docs.md`, with these differences:

- There is no offer and no in-session preview. The pull request body carries the preview: each rule added, changed, or retired as one plain line with the pull requests, commits, or records behind it, then a **Recommended** section listing everything this run only reported.
- A new rule also needs its defect class to appear more than once in the evidence. A scheduled run sees a short window, and a single finding in it is more often a one-off than a convention. Changing or retiring an existing rule needs only the ordinary evidence.
- Earlier refresh pull requests are evidence too. If one dropped a rule during review, or was closed without merging while it proposed the rule, leave the rule out unless evidence newer than that decision supports it.

## Publishing

Name the JJ bookmark `ce-setup/refresh-<YYYY-MM-DD>` so later runs can find this run's pull request. When an open pull request from a verified same-repository head bookmark starting with `ce-setup/refresh` exists, use the newest such PR's exact head as the base, so the existing pull request is updated rather than joined by a second one. Otherwise start a new change above the verified default-bookmark revision with `jj new <verified-default-revision>` and publish on the named refresh bookmark. Never publish to the default bookmark. Set the shell working directory to the absolute target workspace root for JJ operations; for repository-scoped GitHub CLI calls use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`.

If the JJ working copy has uncommitted changes or conflicts before the run writes anything, write nothing and report that, because those changes could land in the pull request with this run's. An empty working-copy change directly above the verified base is clean.

After writing, invoke `ce-commit-push-pr` with `mode:pipeline` to commit, push, and open or update the pull request on the verified refresh bookmark. Pipeline mode leaves an existing pull request's description alone. For a verified setup refresh PR reused by this scheduled run, update its factual setup-managed description section from this run's changes using repository-scoped `gh` and preserve unrelated user-authored text and issue links. Do not rewrite other PRs or infer approval to expand scope.

## Ending

Write the Phase 3 summary without its closing question. End with one line a caller can parse: `Setup complete: <pull request URL>` when the run published, or `Setup skipped: <reason>` when it wrote nothing or could not publish, naming any bookmark it left behind.
