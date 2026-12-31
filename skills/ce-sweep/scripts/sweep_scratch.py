"""Resolve contained, same-device scratch space for atomic sweep writes."""

import errno
import os
from pathlib import Path
import subprocess


def staging_root(destination):
    """Find scratch for this destination, without borrowing another workspace."""
    parent = Path(destination).parent.resolve(strict=True)
    for directory in (parent, *parent.parents):
        if os.path.lexists(directory / ".jj"):
            result = subprocess.run(
                ["jj", "workspace", "root"],
                cwd=directory,
                capture_output=True,
                text=True,
            )
            root = Path(result.stdout.strip())
            if result.returncode or not root.is_absolute() or root.resolve() != directory:
                raise OSError(f"Cannot verify JJ workspace root at {directory}: {result.stderr.strip()}")
            break
    else:
        cwd = Path.cwd().resolve()
        # A configured external target can have its own local scratch directory.
        root = cwd if cwd == parent or cwd in parent.parents else parent

    scratch = root
    for part in (".tmp", "rocketclaw", "ce-sweep"):
        scratch = scratch / part
        scratch.mkdir(mode=0o700, exist_ok=True)
        if scratch.is_symlink() or not scratch.is_dir():
            raise OSError(f"Unsafe sweep scratch directory: {scratch}")
        if hasattr(os, "geteuid") and scratch.stat().st_uid != os.geteuid():
            raise OSError(f"Sweep scratch directory is not owned by the current user: {scratch}")

    device = scratch.stat().st_dev
    if device != parent.stat().st_dev or (
        destination.exists() and device != destination.stat().st_dev
    ):
        raise OSError(errno.EXDEV, f"Sweep scratch {scratch} is not on the destination filesystem", str(destination))
    return scratch
