# Opt-in stack construction and submit

Before ordinary Step 3, run Probe, Topology, and Construction. Step 5 alone runs Submit. Use the working-directory and scoped `gh` conventions in `context.md`.

## Probe and topology

Check `command -v gh` and `gh stack view --json`. If the CLI or stack capability is unavailable, stop with a residual for explicitly required stack intent or a standing preference that forces stacks. For soft intent only, report the residual and take the single-PR path. An ordinary “not in a stack” result does not indicate capability failure.

Preserve verified manager topology when it exists. For a named parent PR, use its number and obtain its head repository, branch, full head OID and author. Prefer a read-only manager lookup. If classification requires `gh stack checkout "<parent-PR-number>"`, use the clean, colocated interoperation procedure in `gh-stack-cli.md`. Restore the verified original JJ line before planning layers; a changed checkout is never the source of the original work. If classification is unproven, report a residual, never initialize a second stack by guessing.

- **Managed parent:** root the additions above exactly that parent. Confirm the named parent is the top before appending; exit 5 from `gh stack add` is a residual, not permission to switch to another parent using `gh stack top`.
- **Standalone parent:** use its exact verified tip as trunk, or adopt it as the bottom layer only when authored by the current user and adoption is intended. A branch without a PR can only serve as trunk. Create a missing local bookmark at the verified OID; an existing bookmark at a different tip is a residual, not permission to move it.
- **Explicit upstack work:** prefer the verified fetched tracking tip when current; use a proved local parent tip when the latest parent work is unpublished. Do not use the default base in place of the immediate parent.

Without explicit stack intent, decline artificial splits of one logical change and use the single-PR path. Explicit intent may include named layers and dependencies. Preserve peer authorship, layer ordering, deploy dependencies, and review boundaries.

## Construction

Inspect the entire range from the verified base through the original committed and uncommitted work. For work on the default line with no named parent, follow `branch-creation.md` to resolve unpushed default work. On a feature line, fetch and verify the base independently. Use the captured parent if Topology resolved a named parent; do not substitute a same-named default or fork bookmark.

Choose the smallest coherent linear sequence of independently reviewable layers, foundation first. Use existing commit boundaries or whole-file groups. When multiple materially different topologies are plausible, ask in interactive mode; pipeline mode returns the proposal as a residual. Hunk-level partitioning or published-history rewrite requires explicit separate approval. Pipeline mode stops when either is needed.

Record the original JJ change IDs, full commit IDs and bookmarks. Preserve the original committed tip under a collision-free recovery bookmark before moving anything. Reuse an existing bookmark only at its unchanged intended tip. For uncommitted whole-file groups already based on the planned parent, commit the groups in dependency order using the exact path recipe in `commit-and-push.md`, then create a bookmark at each resulting layer tip. When existing unpublished commits require rearrangement, isolate the planned sequence from the original before changing its ancestry, then verify content and authorship. Preserve `exclude:<paths>` in the original workspace; they belong to no layer, and any operation that would disturb them blocks construction in that workspace.

If switching the working tree is unsafe, only use authorized isolation: create a unique, owned destination under the source workspace's `.tmp/` via `(cd "$workspace_root" && jj workspace add --colocate --name "<unique-name>" --revision "<verified-base-id>" "<absolute-owned-destination>")`, verify `(cd "$destination" && jj git colocation status)`, and honor the harness's session and lifecycle ownership. In an isolated workspace use only the captured owned files/deltas, including deletions and mode changes; do not save or copy excluded work. If using `ce-worktree`, follow its dated-name, collision, and existing-isolation rules. Verify the final layer's tree against the complete in-scope original change set before submitting. If authorized to retire the isolated workspace, stop workers, move any active session to a surviving root, verify exact name/path/ownership and integration, preserve recovery references, read back required evidence outside the destination, and inspect all working state including ignored/untracked files and conflicts. Use `jj workspace remove "<verified-name>"` from the surviving absolute root and verify both deregistration and disappearance. If cleanup is denied or incomplete, preserve state and report it.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing any layer, read the full Go guide and use the anchored `jj log` recipe and quoted guidance in **Compose each change description** in `commit-and-push.md` to compare several recent subjects and bodies. Repository syntax wins. Describe the actual layer and identify its single known plan unit if one exists; omit an uncertain or multi-unit ID. Do not look up a plan merely to add an ID.

Give the stack manager these exact materialized bookmarks. Use `gh stack init --base "<trunk>" "<bottom-bookmark>" "<next-bookmark>" ...` to adopt a new stack bottom to top. For an existing stack, append above the verified named top using the manager's documented operation, then verify each name and tip. If the manager cannot adopt or extend this JJ topology without creating the wrong layer, stop with a residual. Do not overwrite existing bookmark tips or reconstruct the stack manually on the server. See `gh-stack-cli.md` for safe interoperation and import checks.

## Submit

Confirm the manager reports the verified topology, repositories, and expected head IDs, and verify that its publication set includes only authorized work. Apply the **Project publishing gate** to the exact outgoing state of every layer. If `pr_teaching_archive` is on, report the existing archival blocker before submitting; the user can rerun with `archive:off`.

Inspect all existing draft PRs. Scoped `gh stack submit --auto --open` is allowed only if none are draft or opening every existing draft was explicitly authorized. Otherwise use `gh stack submit --auto` and report remaining drafts as residuals when babysit is on. Verify remote state after submission or failure: report which layers were actually published, avoid duplicate submissions, and do not declare a draft-only stack ready for monitoring by default.

Map each new PR to its verified head bookmark and URL. Compose its title and body using that explicit PR URL so the range is its immediate base and exact head. Apply via `gh pr edit "<pr-url>"`; preserve existing titles and bodies unless an explicit request or approved optional rewrite authorizes changes. Hand off the bottom open non-draft PR, with `posture:stack-ready` unless land intent explicitly authorizes `posture:stack-land`. The stack manager owns merging, never ordinary `gh pr merge` on a managed member.
