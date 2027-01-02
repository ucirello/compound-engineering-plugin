# Scratch directory

Generate one 8-hex `<run-id>` for the run, then create the run's private directory. Set `absolute_task_root` to the result of `jj workspace root` from the task directory; outside a JJ workspace, set it to the absolute task directory (`pwd -P`). Never use `.context/` or a system scratch directory.

```bash
SCRATCH_ROOT="$absolute_task_root/.tmp"
if command -v cygpath >/dev/null 2>&1; then
  SCRATCH_ROOT="$(cygpath -m "$SCRATCH_ROOT")" || exit 1
fi
for directory in "$SCRATCH_ROOT" "$SCRATCH_ROOT/rocketclaw" "$SCRATCH_ROOT/rocketclaw/ce-ideate"; do
  if [ -L "$directory" ] ||
     ! (umask 077; mkdir -p -- "$directory") ||
     [ -L "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "Cannot use local scratch directory: $directory" >&2
    exit 1
  fi
done
SCRATCH_DIR="$SCRATCH_ROOT/rocketclaw/ce-ideate/<run-id>"
(umask 077; mkdir -- "$SCRATCH_DIR") || exit 1
echo "$SCRATCH_DIR"
```

If the run directory already exists, choose a new run ID without reusing the existing directory. On other setup errors, report the local path and failure. Use the echoed absolute path as `<scratch-dir>` everywhere in this run. Leave it in place when the run ends, because it can hold the ideation file.
