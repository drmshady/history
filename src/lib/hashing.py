"""File and directory hashing utilities for input verification."""

import hashlib
from pathlib import Path


def hash_file(path: Path) -> str:
    """Compute SHA-256 hash of a file. Returns hex digest string."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def hash_directory(directory: Path) -> str:
    """Compute a combined SHA-256 hash of all files in a directory (sorted by name).

    Returns hex digest string. Only includes files, not subdirectories.
    """
    sha256 = hashlib.sha256()
    files = sorted(f for f in directory.iterdir() if f.is_file())
    for file_path in files:
        sha256.update(file_path.name.encode("utf-8"))
        sha256.update(hash_file(file_path).encode("utf-8"))
    return sha256.hexdigest()
