# GitHub stack operations with JJ-managed bookmarks

Use the installed `gh stack <command> --help` as authority. Run repository-scoped `gh` from the absolute workspace root with checked `GIT_DIR=$(jj git root)` as in `references/context.md`. Use JJ for local history, bookmark management and publication; no checkout, staging or stack-rebase CLI shortcuts.

## Resolving the parent and existing stack

`gh pr view "<pr-url>" --json baseRefName,headRefName,headRefOid,headRepository,headRepositoryOwner,author` identifies the exact PR tip and owner. Read the remote stack membership from the PR's GitHub stack information; a verified local `gh stack view --json` can corroborate topology when it identifies the same stack. It describes locally managed stack metadata, so missing output does not prove a PR is standalone. Do not run `gh stack checkout` for discovery; it can move the working tree. If membership or order cannot be verified, return a residual.

## Linking verified PRs

```bash
gh stack link --base "<verified-trunk>" "<bottom-pr-url>" "<next-pr-url>" ...
```

GitHub documents this as the external-manager route for JJ. Use only explicit PR URLs, never bare branches (which let the extension push or create PRs). It associates already-created PRs on GitHub and does not write local stack tracking. It may correct bases or extend an existing stack, so verify exact expected bases and membership immediately before linking, including the existing downstack where applicable. It does not remove PRs from an existing stack; if users need to remove or reorder an existing member, stop for an explicit topology decision. Do not pass `--open`; creation and readiness were handled separately, with existing drafts preserved. After linking verify the actual remote stack.

## Landing

Never run ordinary `gh pr merge` on a stack member. `ce-babysit-pr` under explicitly authorized `posture:stack-land` or the user can use `gh stack merge` with the verified remote stack/PR identifier. An argument-free operation would rely on local metadata that JJ-managed stacks do not create.
