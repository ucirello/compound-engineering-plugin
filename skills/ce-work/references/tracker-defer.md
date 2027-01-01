# Filing Findings as Tracker Tickets

Read this when a caller sends unapplied review findings to the project's issue tracker.

**Outcome:** each finding is in a ticket someone can find later, or is handed back to the caller. A finding with no ticket and no report is lost, so never drop one silently.

## Where to file

Use the tracker the project names, in its active instructions already in your context or else in its contributor docs or templates. Reach it through an available connector, CLI, or API; discover listed tools before marking the tracker unreachable. When no tracker is named or available, use GitHub Issues if enabled and authenticated. For repository-scoped `gh` calls, use `(cd "$workspace_root" && export GIT_DIR=$(jj git root) && gh ...)` with the verified absolute workspace root. When neither works, file nothing and return the findings.

Check this once, when the first ticket is about to be filed.

**With a user present**, confirm before the first ticket unless you are filing in the tracker the project clearly names, because findings can describe unfixed defects and another tracker may be public. When filing fails, ask whether to retry, use another tracker, or leave that finding unfiled.

**Non-interactive mode**, used by autonomous callers such as `lfg`, asks nothing. When a tracker fails, use the next one.

## What a ticket holds

- The finding's title, and what goes wrong in plain words. The reviewer's file under the review's `artifact_path` has the reason (`why_it_matters`) and evidence.
- The suggested fix, when there is one.
- Severity, confidence, and `file:line`. Set the tracker's own priority or label only when it already exists there.
- A link to the PR that carries the change. Before a PR exists, give the branch and head commit, and add the PR link once it opens. A failed update never blocks shipping.

## What to return

`{ filed: [{ finding, tracker, url }], failed: [{ finding, tracker, reason }], no_sink: [{ finding }] }`, where `finding` is its title, severity, file, and line.

`failed` holds findings every reachable tracker rejected. `no_sink` holds findings when no tracker could be reached. The caller must report both in full.
