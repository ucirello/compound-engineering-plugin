# Non-interactive runs

A non-interactive run has no one to answer a question, so it asks none, in any phase. With no user present, whoever reviews the pull request it opens does the approving. So the run applies only what a reviewer can judge from that pull request, and lists everything else for a person to decide.

**Outcome:** the checkout's generated files, and the review docs the run was asked for, are current and published as one pull request. Every change only a person can decide is listed in that pull request instead of made. A `standards` run covers only the review docs, as it does interactively. A run that finds nothing to change writes nothing and opens no pull request.

## What a run applies and what it only reports

Apply a write when a reviewer can judge it from the pull request alone. That covers generated output (Step 5's example refresh), the `.gitignore` entries of Steps 7 and 8, and, when the invocation asked for review docs, the drafts and pointer lines `references/project-docs.md` produces. It also covers Step 5a's refresh of `config.yaml`: the pull request body lists every change with its reason, and the script's verification shows nothing else moved. On a reused refresh branch, first restore `config.yaml` from the default branch and refresh that copy, so edits the team made there since the branch opened are kept.

Report a write instead of making it when it needs a choice only a person can make, removes content a person wrote, changes a file the pull request cannot show, or changes this machine rather than the checkout. That covers creating `config.yaml`, every change to the gitignored `config.local.yaml`, deleting the obsolete local instructions file, repairing `docs_root` or the `ce-work` engine settings, every Step 9 addition, moving rules out of an agent-instructions file or an AI reviewer's file, removing the legacy Codex tool map, and changing OpenCode delegation depth.

A run that did not ask for review docs leaves them alone. It reports whether they exist, because a repository without them has made a valid choice.

A Compound Pack scaffold needs the user's approval. `references/pack-scaffold.md` already says what a non-interactive request for one does: it prints the preview and writes nothing.

## Review docs

Follow `references/project-docs.md`, with these differences:

- There is no offer and no in-session preview. The pull request body carries the preview: each rule added, changed, or retired as one plain line with the pull requests, commits, or records behind it, then a **Recommended** section listing everything this run only reported.
- A new rule also needs its defect class to appear more than once in the evidence. A scheduled run sees a short window, and a single finding in it is more often a one-off than a convention. Changing or retiring an existing rule needs only the ordinary evidence.
- Earlier refresh pull requests are evidence too. If one dropped a rule during review, or was closed without merging while it proposed the rule, leave the rule out unless evidence newer than that decision supports it.

## Publishing

Use the bookmark `ce-setup/refresh-<YYYY-MM-DD>` so later runs can find this run's pull request. Reuse the newest open PR whose head bookmark starts with `ce-setup/refresh` only after verifying the exact head repository, bookmark, remote and commit. Otherwise start a new bookmark from the verified default branch revision. Never commit to the default branch.

Verify existing isolation first and reuse it when suitable. If isolation is needed, use `ce-worktree` and adopt that session natively; its workspace name and directory are separate from the refresh bookmark. An unsupported colocation or naming path blocks the write. Run JJ from the selected absolute workspace root. Run repo-scoped `gh` there with `GIT_DIR=$(jj git root)` after verifying the lookup succeeded.

If the workspace has unrelated changes, unresolved conflicts or an ambiguous head before the run writes anything, write nothing and report the blocker. Protect unrelated tracked, untracked and ignored work.

After writing, invoke `ce-commit-push-pr` with `mode:pipeline` to commit, push, and open or update the pull request. When updating an existing PR, explicitly request that its description be refreshed as part of the authorized run, keeping unrelated author text and issue links. Honor the skill's push, PR, and description authority checks.

### Commit message standards

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide. From the absolute JJ workspace root, resolve the task's history head and read recent subjects and bodies with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Keep this sample separate from the exact change under review. Compare prefix, casing, tense, subject/body separation, wrapping, and references. Follow the repository's instructions and established syntax first. Without usable history, follow explicit instructions and compatible Go guidance. Describe the owned changes and indicate verification run or omitted where the repository expects it.

The Go excerpt and example illustrate source guidance; use the repository's observed syntax.

> Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

```text
net/http: handle foo when bar

[longer description here in the body]

Fixes #12345
```

> Notably, for the subject (the first line of description):
> - the name of the package affected by the change goes before the colon
> - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
> - the verb after the colon is lowercase
> - there is no trailing period
> - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).
>
> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

## Ending

Write the Phase 3 summary without its closing question. End with one line a caller can parse: `Setup complete: <pull request URL>` when the run published, or `Setup skipped: <reason>` when it wrote nothing or could not publish, naming any branch it left behind.
