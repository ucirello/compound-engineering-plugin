"""Choose local scratch for atomic sweep artifact writes."""

import os
from pathlib import Path


def _private_directory(path):
    path.mkdir(mode=0o700, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise OSError(f"Unsafe scratch directory: {path}")
    if hasattr(os, "geteuid") and path.stat().st_uid != os.geteuid():
        raise OSError(f"Scratch directory is not owned by the current user: {path}")
    path.chmod(0o700)
    return path


def staging_root(destination_parent, *, outside=None):
    """Keep staging private and on the destination filesystem for os.replace."""
    cwd = Path.cwd()
    workspace_root = next(
        (path for path in (cwd, *cwd.parents) if (path / ".jj").is_dir()), cwd
    )
    destination_parent = Path(destination_parent).resolve()
    root = workspace_root / ".tmp"
    if (outside is not None and root.is_relative_to(outside)) or (
        workspace_root.stat().st_dev != destination_parent.stat().st_dev
    ):
        # Keep the atomic rename on the same mount and never stage inside an input tree.
        root = destination_parent / ".tmp"
    root = _private_directory(root)
    return _private_directory(_private_directory(root / "rocketclaw") / "ce-sweep")
