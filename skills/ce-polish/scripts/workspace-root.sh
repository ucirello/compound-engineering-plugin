# Find the nearest JJ workspace before calling JJ, so the command runs at
# that workspace's absolute root even when the caller is in a subdirectory.
polish_workspace_root() (
  directory=$(pwd -P) || exit 1
  while [ ! -d "$directory/.jj" ]; do
    [ "$directory" != "/" ] || exit 1
    directory=${directory%/*}
    directory=${directory:-/}
  done
  cd "$directory" && jj workspace root
)
