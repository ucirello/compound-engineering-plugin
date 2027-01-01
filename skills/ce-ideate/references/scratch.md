# Scratch directory

Use OpenCode's shell tool with its working directory set to the verified absolute JJ workspace root. Outside a workspace, use the absolute local working directory. Create one private scratch directory per run. Never use `.context/`.

```bash
umask 077
scratch_root="$(pwd -P)/.tmp"
if [ ! -L "$scratch_root" ] && mkdir -p -- "$scratch_root" &&
   [ ! -L "$scratch_root" ] && [ -O "$scratch_root" ] && [ -w "$scratch_root" ]; then
  mktemp -d "$scratch_root/ce-ideate.XXXXXXXX"
else
  echo "Cannot create private scratch under $scratch_root" >&2
  exit 1
fi
```

Use the echoed absolute path as `<scratch-dir>` everywhere in this run. Leave it in place when the run ends, because it can hold the ideation file.
