# Loaded by the bundled GitHub helpers from the target workspace.
workspace_root=$(jj workspace root)
cd "$workspace_root"
GIT_DIR=$(jj git root)
export GIT_DIR
