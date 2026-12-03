"""Regular-file reads for trusted local artifact roots."""

from __future__ import annotations

import os
import stat
from io import BufferedReader
from pathlib import Path


def _open_regular(path: str, flags: int) -> int:
    if Path(path).is_symlink():
        raise ValueError(f"File is a symlink: {path}")
    fd = os.open(path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"Expected a regular file: {path}")
    except (OSError, ValueError):
        os.close(fd)
        raise
    return fd


def open_regular_file(path: Path) -> BufferedReader:
    """Reject symlink leaves and special files before reading artifact content."""
    return open(path, "rb", opener=_open_regular)


def read_regular_file(path: Path) -> bytes:
    with open_regular_file(path) as source:
        return source.read()
