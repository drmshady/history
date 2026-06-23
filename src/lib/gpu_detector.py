"""GPU detection utility for determining CUDA availability."""

import subprocess
from dataclasses import dataclass


@dataclass
class GpuInfo:
    """Information about a detected NVIDIA GPU."""

    name: str
    memory_total_mb: int
    driver_version: str


def detect_gpu() -> GpuInfo | None:
    """Run nvidia-smi and return GPU info, or None if no NVIDIA GPU is available."""
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return None

        line = result.stdout.strip().split("\n")[0]
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            return None

        return GpuInfo(
            name=parts[0],
            memory_total_mb=int(float(parts[1])),
            driver_version=parts[2],
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError, IndexError):
        return None
