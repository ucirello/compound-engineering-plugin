# Web Research Cache

Read this when checking the cache before dispatching `web-researcher`, or when appending fresh research to the cache after dispatch. The behavior here is conditional — most invocations either hit the cache or write to it once and move on.

## Cache file shape

```json
[
  {
    "key": {
      "mode": "repo|elsewhere-software|elsewhere-non-software",
      "focus_hint_normalized": "<lowercase, whitespace-collapsed focus hint or empty string>",
      "topic_surface_hash": "<short hash of the user-supplied topic surface>"
    },
    "result": "<web-researcher output as plain text>",
    "ts": "<iso8601>"
  }
]
```

Files live under `<scratch-dir>/web-research-cache.json`, where `<scratch-dir>` is `<scratch-root>/<run-id>` and `<scratch-root>` is the local `.tmp/rocketclaw/ce-ideate/` directory resolved in `references/grounding.md` Phase 1.

## Reuse check

Before dispatching `web-researcher`, resolve the scratch root (the parent of `<scratch-dir>`) and list sibling run-id directories — refinements in the same workspace or no-repo invocation directory may reuse another run's cache by topic, not run-id. Run from the absolute workspace or invocation directory captured in Phase 1:

```bash
SCRATCH_DIR="<absolute scratch-dir resolved in Phase 1>"
SCRATCH_ROOT="$(dirname "$SCRATCH_DIR")"
find "$SCRATCH_ROOT" -mindepth 2 -maxdepth 2 -name 'web-research-cache.json' -type f
```

`find` exits 0 with empty output when no cache files exist, so the first-run case does not abort the reuse-check step.

Read matching files only under real, current-user-owned run-id directories. If any entry's `key` matches the current dispatch (same full mode variant — `repo`, `elsewhere-software`, or `elsewhere-non-software` — plus same case-insensitive normalized focus hint plus same `topic_surface_hash`), skip the dispatch and pass the cached `result` to the consolidated grounding summary. Mode variants must match exactly: `elsewhere-software` and `elsewhere-non-software` are distinct domains and must not cross-reuse. Note in the summary: "Reusing prior web research from local scratch — say 're-research' to refresh."

On `re-research` override, delete the matching entry and dispatch fresh.

## Append after fresh dispatch

After a fresh dispatch, append the new result to the current run's cache file at `<scratch-dir>/web-research-cache.json` using the absolute path from Phase 1 (create the file if needed). A later invocation in the same local scratch root can reuse it via the `find` listing above.

## Topic surface hash

`topic_surface_hash` hashes the user-supplied content the web research is grounded on. That content is:
- **Elsewhere modes (`elsewhere-software`, `elsewhere-non-software`):** the user's topic prompt plus any Phase 0.4 intake answers (the actual subject the agent is researching). The two sub-modes are keyed separately — a reclassification between software and non-software for the same topic hash must force a fresh dispatch, since the research domain differs.
- **Repo mode:** the focus hint plus a stable repo discriminator. This distinguishes unrelated repositories even for bare prompts and avoids stale reuse if the workspace's remote changes. Resolve the discriminator with this fallback chain and hash the result (first 8 hex chars of sha256 is sufficient):
    1. URL from the exact `origin` entry of `jj git remote list`, run in the absolute workspace root.
    2. The absolute workspace path resolved by `jj root` when `origin` is unavailable.
    3. The absolute invocation directory when no workspace can be resolved.

Normalize before hashing: lowercase, collapse whitespace. (The repo discriminator hash is computed from the raw command output; only the focus hint and topic text are normalized.)

## Degradation

If the cache file is unreachable across invocations on the current platform (filesystem isolation, sandboxing, ephemeral working directory), degrade to "no reuse, dispatch every time." Note the limitation in the consolidated grounding summary and proceed without reuse rather than inventing a capability the platform may not have.
