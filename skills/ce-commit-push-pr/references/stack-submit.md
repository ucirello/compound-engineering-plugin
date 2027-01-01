# Opt-in stack construction and submission

Before ordinary Step 3, run Probe, Topology and Construction only. Step 5 alone submits and applies descriptions to newly created PRs. A residual is an unresolved item for the user or calling pipeline.

## Probe and isolate

Check `command -v gh` and `gh stack view --json`, using the absolute workspace cwd and `GIT_DIR=$(jj git root)` from `context.md`. If the CLI is missing or stacks are unavailable, required stack intent stops with a residual; soft intent can fall back to a single PR with a report. Distinguish unavailability from a verified non-stack branch. See `gh-stack-cli.md` for the manager's semantics.

`gh stack` uses the underlying branch checkout. Before checkout-changing calls record the source workspace, working change, feature bookmark and full tip; keep recovery refs. Use verified clean existing isolation when suitable, under its existing name. Otherwise use `ce-worktree`: capture the local date once and use one `YYYYMMDD-<meaningful-kebab-case-slug>` identity as workspace name and destination basename under the workspace-local `.tmp/` parent. Derive it from the task, PR or revision, normalize caller names without double-prefixing (e.g. `20261008-pr-214`), check registrations and paths, append `-2`, `-3`, etc. on collision, and record the selected name for retries and resumes. Do not change source or PR bookmarks to satisfy naming. Use the harness's supported colocated JJ lifecycle where it owns isolation, or when permitted run:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Verify both colocation and the exact base; also verify requested naming for new isolation. Unsupported naming or colocation is a blocker, not permission to recreate existing isolation or bypass the owning harness. See [JJ workspace lifecycle](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

Use the isolation's absolute cwd and corresponding `GIT_DIR` for stack operations. Before any checkout-changing manager command, verify it cannot overwrite tracked, ignored or unsnapshotted work there. After it moves the checkout, run `jj git import` there and inspect the resulting working copy, bookmarks and full commits. Preserve the source checkout and unrelated bookmarks. Report a compatibility residual if the manager cannot recognize a verified exported bookmark or safely operate in the colocated checkout.

## Topology

Classify a user-named parent with `gh stack checkout` in the isolated workspace, using its PR number whenever available. Verify head repo, bookmark and OID with `gh pr view`; pass only validated literal branch arguments matching `[A-Za-z0-9._/-]+`. Use the fetched matching `<parent>@<head-remote>` when authoritative, or the verified local tip when its latest work is intentionally unpublished.

- **Managed (exit 0):** preserve the existing stack and use that exact parent. `gh stack add` exit 5 means the named parent is not the top; report a residual rather than changing the parent.
- **Standalone (exit 2):** fetch the verified head branch with JJ if necessary and require the exact head OID; report a residual if unreachable. Create the corresponding local bookmark only if absent. An existing different tip is a residual. Use this branch as an untouched trunk or adopt it as the bottom layer only if intended and its PR author is the current user. A named branch without a PR requires a verified ref and may serve only as trunk.
- **Unproven:** report ambiguity or exits 6 or 9 as a residual. Never guess that the parent is standalone.

Preserve existing topology. A standing preference alone does not warrant an artificial split of one logical change; stay single PR unless explicitly requested.

## Construction

Inspect the full original delta before classification or other checkout changes: committed ancestry, tracked working changes and relevant unsnapshotted files. Pin the original tip and working change with recovery refs before moving anything. `exclude:<paths>` belongs to no layer: leave it in the source workspace and stop if it overlaps a required transfer. Plan the smallest independently reviewable linear layers in dependency order, using whole files or existing commit boundaries. If several materially different splits are viable, ask; pipeline returns a residual. Ask for explicit approval for hunk partitioning or rewriting published history; pipeline stops before either. Never rewrite published state without confirmation.

Choose the exact parent from Topology when named. Otherwise follow `branch-creation.md` for a default bookmark, including its unpushed-local-commit decision. For a feature bookmark fetch and verify the resolved base without treating feature commits as unpushed default-branch work. Do not carry the whole feature tip into the bottom layer unless it is that layer's intended tip.

For existing matching commit boundaries, place bookmarks at exact layer tips; reuse the original feature name only if its tip already fits. For new whole-file groups in isolation, start with `jj new <parent-oid>`, restore only the layer's verified file state from pinned source revisions with `jj restore --from <source-oid> --into @ -- <layer-files>` and verify the resulting diff, including deletions and renames. If later layers also touch one of those paths, use the layer's specific source state or keep existing commit boundaries.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. For each new layer read and follow **Message standards for every commit** in `commit-and-push.md`, including its Go source excerpts and verified-history procedure. Include the applicable Implementation Unit ID when already in hand. Use `jj commit -m "$message" -- <layer-files>` with exact file arguments. Verify the committed parent, paths and full tip before creating or advancing only the layer bookmark.

Export via `jj git export` and verify the intended bookmarks exported without errors. For a new stack adopt exact bookmarks bottom-to-top with `gh stack init --base "<trunk>" "<bottom-branch>" "<next-branch>" ...`. For an existing stack, select the verified parent with `gh stack checkout "<parent-pr-number>"` in isolation and use `gh stack add "<next-branch>"` from its verified predecessor. If `add` requires the new name to be absent, register the layer from its intended parent first, then construct the layer from that parent and advance only its bookmark. Re-export and verify that the manager sees the exact new tip before adding the next layer. Stop if the manager would replace a verified bookmark, reorder layers or move an unrelated branch. Before submit compare `gh stack view --json` and the exact parent links against the planned order and verify the top tree matches all intended work.

## Submit

Apply the Project publishing gate to the exact tips. Resolve `pr_teaching_archive` / `archive:on|off`. If archival is on, stop with a residual before submission; the user can rerun with `archive:off` until a manager-aware archival path exists.

Inspect open PRs with `gh stack view --json` and `gh pr view`. If JJ operations left the underlying checkout detached, select a verified member via `gh stack checkout` in the clean stack workspace and confirm the manager sees the exact planned stack; stop if checkout would affect any other work or the manager sees different tips. Run `gh stack submit --auto --open` only if no existing drafts remain or the user explicitly authorized opening all of them. Otherwise run `gh stack submit --auto` and report remaining drafts as a hard residual before babysit when it is on. Do not call a draft-only stack ready.

Map every new PR to its verified bookmark and explicit URL. Compose against its exact parent and head, then use `gh pr edit "<pr-url>"` following `apply-and-handoff.md`. Existing PRs keep their descriptions unless a rewrite is authorized. Hand off the bottom open non-draft PR with `posture:stack-ready` or, for explicit land intent, `posture:stack-land`. The babysit skill owns monitoring and final merge approval; stack members land only through `gh stack merge`.

## Retire an owned workspace

Only remove a verified disposable, run-owned registration with cleanup permission. Stop workers, leave it, and move any active OpenCode session to a surviving workspace; workspaces still referenced by monitoring or other sessions cannot be removed. Verify the exact registered name and absolute path, ownership, integration when required, and retained recovery refs. Copy required evidence outside and read it back. Inspect tracked changes, conflicts and ignored/untracked files; a JJ snapshot does not protect ignored or unsnapshotted files.

From the surviving workspace's absolute root use `jj workspace remove <verified-name>` and verify both deregistration and directory disappearance. On failure preserve the remaining state and report it; never force-delete files. `jj workspace forget` is only for unregistering while preserving files. Keep bookmark cleanup separate and retain needed recovery and archive bookmarks.
