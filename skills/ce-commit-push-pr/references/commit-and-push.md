# Committing and pushing with JJ

If `stack-submit.md` constructed stack layers before this step, skip the single-bookmark commit and push. Step 5 submits the stack. On the default bookmark, use `branch-creation.md` to resolve the safe starting revision.

Scan changed files for naturally distinct concerns. If they clearly group into separate logical changes, create separate commits (2–3 max). Group at file level only. When ambiguous, one commit is fine. Honor `exclude:<paths>`: leave those files out of every commit and list them in the report. Use `jj diff --summary -r @` plus the ownership in the request to choose exact paths, including owned additions and deletions. Inspect existing unpublished commits for unrelated work as well: path selection for a new commit cannot remove unrelated work from its ancestors.

## Compose each description at runtime

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing any description, read the full Go guide and inspect several recent subjects **and bodies** using JJ from the target workspace's absolute root. Resolve `<verified-history-head>` from the actual task: the established feature tip, the verified base when starting a feature, or the relevant immediate parent for a stack layer. For example:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head> ~ root()' -n 10 -T 'description ++ "\n"')
```

Compare actual prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Project/user instructions and the established local message syntax take precedence. Apply compatible Go guidance to clarity and structure within that pattern. With no history, follow explicit instructions and Go guidance without inventing a local precedent. The style sample does not replace the exact range for review or PR composition.

**Go Wiki source guidance (illustrative; not a repository template):**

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
> - we do not use Signed-off-by lines. Don’t add them. Our Gerrit server & GitHub bots enforce CLA compliance instead.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.
> - when referencing CLs, prefer saying “CL nnn” or using a go.dev/cl/nnn shortlink over a direct Gerrit URL or git hash, since that’s more future-proof.
> - when moving code between repos, include the CL, repository name, and git hash that it was moved from/to, so it is easier to trace history/blame.
>
> Please don’t use alternate GitHub-supported aliases like Close or Resolves instead of Fixes.
>
> To link a commit to an issue without marking it fixed—for example, if the commit is working toward a fix but not yet a complete fix—GitHub requires only that the issue is mentioned by number in the commit message. By convention, Go commits mention this at the bottom of the message using For, where Fixes might be expected, even if the number is also mentioned in the body of the commit message.

The Go Wiki illustrates that non-closing reference with:

```text
Refactor func Foo.
This will make the handling of <corner case>
shorter and easier to test.

For #12345
```

If the change corresponds to exactly one Implementation Unit already identified in the conversation, caller, or work, include its U-ID using the local format. Do not hunt for a plan or guess the unit. Add commits on top of other people's commits; never rewrite away their authorship or trailers. Credit human contributors whose work would otherwise lose its attribution. Follow the repository's credit convention, using exact identities from the source and naming contributors without a recorded email in the body. Never infer email addresses.

## Commit and verify the push

Pass the full description as one literal argument and name the group's exact files (use literal filesets for paths that could be parsed as patterns):

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- file1 file2 file3)
```

`jj commit` puts the selected paths in the described change and moves remaining edits into a child working-copy change. Verify the described commit and its paths, and track its exact ID while constructing subsequent groups. Never publish a dirty `@` or an empty working-copy tip. If the intended feature bookmark is absent, create it at the verified final commit with `jj bookmark create <bookmark> -r <commit-id>`. If it exists, use `jj bookmark move --from <verified-old-tip> --to <commit-id> "exact:<bookmark>"` only after proving the move is a fast-forward. Do not move default, unrelated, or ambiguous bookmarks.

Apply the **Project publishing gate** to the exact bookmark target. Reconfirm repository, bookmark, local target, and push remote immediately before pushing. Fetch the exact existing remote bookmark and confirm its tip is an ancestor of the intended target; JJ's lease alone would not establish that the push is a fast-forward. If the remote advanced, authority is unknown, or another update is needed, report the blocker. If the verified remote tip already equals the candidate, the push is a no-op.

```bash
(cd "$workspace_root" && jj git push --remote "exact:$push_remote" --bookmark "exact:$bookmark")
```

Record the exact pushed commit, bookmark, remote, and head repository for Step 5. Verify that the remote resolves to the pushed commit again before creating or handing off a PR; a successful command alone is not proof the PR points to that commit.
