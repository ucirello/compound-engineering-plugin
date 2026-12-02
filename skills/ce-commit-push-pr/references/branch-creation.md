# Feature bookmarks

Use the verified feature bookmark when one exists. With no feature bookmark, derive a meaningful name from the work, check both local and intended remote names for collisions, and add a numeric suffix if needed. Full publish intent authorizes a feature bookmark; do not ask whether to create one. Do not advance the default bookmark.

When branching from the default, run `jj git fetch --remote <base-remote> --branch <base>` from the target workspace. Resolve the exact commit ID of `<base>@<base-remote>`; if freshness cannot be verified, stop. Determine the committed work tip (`@-` for an empty or undescribed working change with one parent; verify from the actual graph). Inspect `<fetched-base-id>..<committed-tip>` with `jj log`; those are commits not on the fetched base. If their purpose is uncertain, ask whether to carry them or leave them on the local default. In pipeline mode stop if this choice cannot be resolved from caller intent.

- When carrying verified commits, keep them and use their verified tip as the parent of the working change.
- When leaving commits on the local default, keep that bookmark where it is. If an unpublished working change needs to move onto the fresh base, verify it contains only intended work and that a rebase is authorized. Use `jj rebase -r @ -d <fetched-base-id>` only after verifying there are no unrelated dependent changes or colliding paths. Stop on conflicts; do not publish.
- With no working changes and no commits to carry, report there is no feature work.

Use `jj bookmark create <feature> -r <verified-tip-id>` after the intended commit tip exists. For an existing feature, verify the old target and move only forward using `jj bookmark move <feature> --from <old-id> --to <new-id>`. Leave any unrelated bookmarks, including the default, intact. Re-verify exact IDs before publishing.
