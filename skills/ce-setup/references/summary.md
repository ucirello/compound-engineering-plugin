# Setup summary (Phase 3)

The summary lets a user who skimmed the run see what they gained and what to do next.

- Open with what changed for them, in one plain sentence.
- For each change, say what it does for the user, not only which file moved. Where a change carries content, such as new rules in a standards file, quote a few of them with their source.
- Keep what the user declined apart from what needed no change.
- For each config file Step 5a looked at, say which happened: rebuilt or cut down, declined, refused with the reason, already current, or left alone because a newer plugin wrote it. Name each setting it removed, migrated, or renamed, with its reason, including the setting that replaced it. Without that line the user cannot learn what to use instead. If the refresh could not run, say why and what would let it run. Name any unrecognized setting it kept.
- When Step 10 left a finding for this summary, add one line for it and ask nothing. "The offer" in `references/project-docs.md` says what counts as one. The line says what was found and in which file, and that running setup for standards would propose the change. Show that invocation: the `ce-setup` invocation as SKILL.md's rule for this summary renders it, followed by `standards`.
- Name missing optional tools as optional, not as failures, and say to install them only for the workflows the user runs. Do not offer a bulk install: the diagnostic already printed each install command or project URL.
- Name the files left uncommitted. The closing question offers to commit them, so leave committing out of the to-do list.
- List what the user still has to do, most important first. Put first any step without which a new file has no effect, such as a reviewer that does not read it yet.

When setup left changes uncommitted, close with a question after the two closing lines in SKILL.md: commit them and open a pull request, commit only, or leave them for the user to review first. For a pull request, run `ce-commit-push-pr`.

For commit only, verify the setup-owned paths and refuse to include unrelated hunks in those paths. Use the target JJ workspace's absolute root and verify the intended base and bookmark; if on the default bookmark or without a feature bookmark, preserve the source/default bookmarks and use a separate feature bookmark for this work when required by the project.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and compare several complete recent descriptions on the task's relevant history from the target workspace, e.g. `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Look for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue reference placement. Project instructions and the observed repository syntax win; apply compatible Go guidance to clarity and structure. With no history, follow explicit project/user instructions and Go guidance. Describe the setup changes that actually made it into the commit. Commit only the verified setup paths: `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- <setup-owned-files>)`.

Source guidance from the Go wiki (illustrative, not a mandatory repository template):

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

> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.
