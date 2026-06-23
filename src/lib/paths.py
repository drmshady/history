"""Path resolution utilities for the face 3D reconstruction application."""

from pathlib import Path


def get_project_root() -> Path:
    """Return the repository root directory (parent of src/)."""
    return Path(__file__).resolve().parent.parent.parent


def get_vendor_dir() -> Path:
    """Return the vendor/ directory containing bundled binaries."""
    return get_project_root() / "vendor"


def get_meshroom_dir() -> Path:
    """Return the vendor/meshroom/ directory."""
    return get_vendor_dir() / "meshroom"


def get_temp_dir() -> Path:
    """Return the temp/ directory for pipeline working files."""
    d = get_project_root() / "temp"
    d.mkdir(parents=True, exist_ok=True)
    return d


def ensure_dir_exists(path: Path) -> Path:
    """Create directory (and parents) if it doesn't exist. Returns the path."""
    path.mkdir(parents=True, exist_ok=True)
    return path
