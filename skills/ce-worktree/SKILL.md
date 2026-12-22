---
name: ce-worktree
description: Set up an isolated Jujutsu workspace for fresh work or for an existing bookmark, PR, tag, or revision. Use when starting isolated work or isolating an existing ref.
---

# Workspace Isolation

Ensure the current work happens in an isolated workspace without disturbing the user's main workspace. Many coding harnesses start sessions in isolation, so detect it first.

**Done when:** the caller is working in a verified isolated workspace and its absolute path, registered name, and bookmark or revision have been reported, or a blocker has been reported instead.

**Order:** detect existing isolation → prefer a compatible harness-native workspace capability → otherwise use native Jujutsu with session adoption. See the [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and [guide for Git users](https://docs.jj-vcs.dev/latest/git-experts/).

## Step 0: Detect existing isolation

Locate the canonical absolute workspace root with `jj workspace root` from the caller's current directory. After discovery, run each JJ command from the absolute root of the workspace it acts on, e.g. `(cd "$workspace_root" && jj workspace list)`. Cross-check the harness's workspace information, the registered roots, and which workspace is current:

```bash
(cd "$workspace_root" && jj workspace list -T 'if(current_workspace, "* ", "  ") ++ name ++ " " ++ root ++ "\n"')
(cd "$workspace_root" && jj git colocation status)
```

If already isolated, reuse it under its verified existing name, even if the name is undated. Do not nest a workspace, infer isolation from a non-default name alone, or rename, recreate, or convert an existing workspace to enforce colocation. If colocation is missing or isolation cannot be verified, report the compatibility blocker through the decision path below. In existing-ref mode, if the requested revision is neither current nor the parent of an empty working-copy change, start a new working-copy change on the verified revision with `jj new "<verified-revision>"` from this isolated root only after verifying it is safe to switch. Preserve any work, including conflicts and local content; if switching would disturb it, stop and ask.

## Step 1: Resolve the target

- **New work (default):** Verify the repo's default bookmark on the intended remote (normally `origin`), or the local trunk if no remote is usable (try `main` when the default is unknown). Refresh the chosen remote bookmark with `(cd "$workspace_root" && jj git fetch --remote "$remote" --branch "exact:$base_bookmark")`. No remote or a failed refresh is nonfatal if the same base has a verified local ref; disclose that fallback. Resolve the base to a single commit ID before creating anything. If a fresh work bookmark is needed, choose a meaningful, unused name and create it at the adopted workspace's working change with `jj bookmark create "<work-bookmark>" -r @`. JJ bookmarks are shared and do not automatically follow each new change; advance only the task's bookmark when publishing its work.
- **Existing bookmark, tag, or revision:** Resolve the exact requested ref to one commit ID. Start a distinct working-copy change on that revision and leave the source bookmark or tag in place. JJ can have separate working-copy changes based on the same revision. If the caller needs to advance a shared bookmark and another workspace is using it, report that workspace and its path; agree on where to work before changing the bookmark. A separate review workspace does not require moving it.
- **PR:** From the source root, resolve the PR using its URL or the verified base repository and PR number:

  ```bash
  (cd "$workspace_root" && export GIT_DIR="$(jj git root)" && gh pr view "$pr" --json headRefOid,headRefName,headRepository,headRepositoryOwner,url)
  ```

  Verify the head repository, branch, and commit; identify the named JJ remote by its URL. For a fork, use a verified fork remote, or add one with `jj git remote add "<unused-remote>" "<verified-head-repository-url>"` when authorized. Fetch the exact head branch with `(cd "$workspace_root" && jj git fetch --remote "$head_remote" --branch "exact:$head_branch")` and check that the fetched remote bookmark resolves to the reported head ID. If the branch moved, refresh the PR metadata and reconcile before proceeding. For review, the exact verified head may already be available locally; if it cannot be resolved, report the missing head rather than substituting the base or a merge commit.

  For fixes, record the verified remote/head-branch push target and verify push authority. Use an existing compatible local bookmark without moving it during isolation, or create a separate local `pr-<number>` bookmark on the verified head if unused and needed. Keep any existing PR or source bookmarks unchanged during setup. A local `pr-<number>` bookmark by itself does not establish upstream tracking or authorize pushing, especially to a fork.

## Step 2: Choose one identity for a new workspace

Capture the local date once with `date +%Y%m%d`. Use `YYYYMMDD-<meaningful-kebab-case-slug>` as both the registered workspace name and the destination directory basename. Derive the slug from the task, PR, or verified revision, e.g. `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`. For a caller-supplied new name, strip an existing `YYYYMMDD-` prefix before normalizing the remaining text to lowercase kebab case and applying the captured date. If the caller is resuming a recorded creation, use the recorded identity as-is.

Use an absolute destination under the source root's local `.tmp/`, e.g. `$workspace_root/.tmp/worktrees/$workspace_name`. Before creating directories, check that the source root's `.gitignore` covers `.tmp/` without a later matching negation; add `.tmp/` if needed, respecting permissions and keeping the ignore edit out of unrelated work. Check the effective rule for any nested destination and ensure the destination stays under the owned `.tmp/` parent after resolving symlinks.

Check both `jj workspace list` and the destination for collisions (including dangling symlinks). For a new reservation, select the first free name in order: the original name, then `-2`, `-3`, and so on, using the same suffix for both the registration and directory. Never overwrite or adopt someone else's state. Record the chosen date, name, absolute path, verified base, and owner in the run state (any file receipt belongs under the source root's ignored `.tmp/`, outside the target). Preserve these across retries, resumes, and midnight; before retrying, verify both the registration and directory against that record. If only one exists or ownership is unclear, stop and report the partial or conflicting state.

## Step 3: Create and adopt

1. Prefer a harness-native capability when it can create and adopt a colocated JJ workspace with the required name, absolute destination, and verified base. Request all of those explicitly and verify the result below. If the harness owns workspace creation but cannot honor these requirements, report a compatibility blocker; do not bypass its lifecycle. A Git-only worktree capability is insufficient.
2. If the harness permits externally created JJ workspaces and can adopt the result, create it from the source root with:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$destination")
   ```

3. From the new absolute root, verify `jj workspace root`, the current name and registered path in `jj workspace list`, `jj git colocation status`, and that `@-` is the verified base (or confirm the harness's working-copy placement matches the exact requested revision). Check that the directory basename equals the registered name. Then adopt it through the harness's native session capability, such as OpenCode `opencode.session.move` with the verified absolute `directory`. The move takes effect at the next safe boundary; confirm the session's directory before continuing. A `cd` in a shell tool does not move the session.
4. Report the isolated root, workspace name, bookmark or verified revision, and whether isolation was reused or created. Keep a record of run ownership if later cleanup may be needed.

**Blocker decision path:** If naming, colocation, permissions, ownership, or adoption prevent verified isolation, report the exact blocker. Do not proceed in the current checkout or automatically retry in another location. Offer choices such as working in the current checkout with explicit consent or stopping to resolve the blocker. Use the host's listed blocking question tool, discovering it through the host's tool-discovery primitive if listed but unloaded. If no tool is listed or the call errors, present numbered options in chat and wait.

## Retire a workspace only when authorized

Completion alone does not authorize deletion. Respect harness-owned lifecycle controls. For authorized removal of a run-owned workspace:

1. Stop its workers, leave the target directory, and move any active harness session to a surviving workspace. From that surviving workspace's absolute root, verify the target's exact registered name and absolute path against the ownership record.
2. Prove integration if required by the caller. From the target's absolute root, inspect tracked changes and conflicts with `jj status` and `jj diff`; compare `jj file list` with the directory contents to check ignored and untracked files as well. Removal snapshots the working copy but does not protect ignored files or files left untracked. Keep recovery references and copy required evidence to a surviving location outside the target, then read it back. Leave unrelated, non-disposable, still-referenced, or ambiguously owned content intact.
3. Remove through JJ and verify both deregistration and directory disappearance:

   ```bash
   (cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
   (cd "$surviving_workspace_root" && jj workspace list)
   test ! -e "$verified_target_root" && test ! -L "$verified_target_root"
   ```

   Directory deletion can fail with a warning; do not treat a successful command exit as sufficient. On incomplete cleanup, retain remaining state and report the blocker. Do not force-delete or clean up colocated Git metadata separately. Use `jj workspace forget` only for unregistering while keeping files. Bookmark deletion is separate; preserve source, best, archive, recovery, and other still-needed bookmarks.
