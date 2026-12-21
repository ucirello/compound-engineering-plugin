# Native Delegation and Scratch

Use this at every planning delegation boundary, including non-software research, elevation, deepening, and delegated review. The current workspace root and evidence paths passed to agents are absolute. Seed a fresh native OpenCode subagent with the local prompt asset and bounded task context, then reconcile its returned findings. Do not use a shell-launched process or another harness for delegation.

Delegation permission, model override permission, available concurrency, and `experimental.subagent_depth` are separate. Inspect active instructions and the effective config sources; account for the current nesting level. Resolve permitted model choices against `opencode.models`, using exact advertised `provider/model` IDs and supported variants. A listed model does not authorize overriding the inherited model. Honor explicit route and model restrictions independently. If installation/configuration is needed, use `ce-setup` to set user-level `experimental.subagent_depth` to at least 3 while preserving other settings and checking for higher-precedence overrides; never change it implicitly during planning.

Determine whether a rejected call launched. Correct a recoverable pre-launch argument error once; omit a rejected optional override only if inheritance is allowed and equivalent coverage is unnecessary. Queue temporary capacity limits within the run budget and use sequential native dispatch if needed. A missing native tool, explicit denial, or exhausted depth is a blocker for the affected route. Use bounded inline evidence where allowed, state which planned passes could not run, and report required independent or model coverage as incomplete. Only native runtime metadata can verify the served model; inline work and unverified model identity do not establish independent cross-model coverage.

Run JJ from the target absolute workspace root, resolved with `jj root` when needed. Use the absolute current working directory for non-JJ flows. All scratch, including partial and failed artifacts, stays under that directory's `.tmp/`. Create a private per-run directory using the shell tool's absolute working directory:

```bash
SCRATCH_ROOT="$(pwd -P)/.tmp"
[ ! -L "$SCRATCH_ROOT" ] || exit 1
(umask 077; mkdir -p "$SCRATCH_ROOT") || exit 1
[ ! -L "$SCRATCH_ROOT" ] && [ -O "$SCRATCH_ROOT" ] && [ -w "$SCRATCH_ROOT" ] || exit 1
(umask 077; mktemp -d "$SCRATCH_ROOT/ce-plan-XXXXXXXX")
```

Keep the returned absolute path. If scratch cannot be created, report the error and use inline evidence where the boundary allows it, without external temporary storage.
