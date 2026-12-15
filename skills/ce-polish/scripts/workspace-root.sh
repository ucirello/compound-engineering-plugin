#!/usr/bin/env bash
# Locate the workspace from the caller's directory, then query JJ at its root.
set -u

workspace_root=$(pwd -P) || exit 1
while [ ! -d "$workspace_root/.jj" ]; do
  [ "$workspace_root" != / ] || exit 1
  workspace_root=${workspace_root%/*}
  workspace_root=${workspace_root:-/}
done

(cd "$workspace_root" && jj workspace root)
