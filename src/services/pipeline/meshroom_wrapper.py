"""AliceVision/Meshroom CLI wrapper for running reconstruction pipelines.

Invokes meshroom_batch as a subprocess with --pipeline for quality preset
selection and --paramOverrides for essential fixes only.

Meshroom 2025.1.0 on Windows silently fails when given multiple
--paramOverrides values. Quality is controlled via the --pipeline flag
(e.g. photogrammetryDraft) instead of individual node overrides.

Coordinate system: AliceVision uses right-handed Y-up. All distances in
arbitrary units until scaled by ScaleCalculator.
"""

import logging
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Callable

from src.lib.paths import get_meshroom_dir
from src.models.pipeline_config import PipelineConfig
from src.services.pipeline.presets import build_essential_overrides, get_pipeline_name

logger = logging.getLogger(__name__)


class MeshroomError(Exception):
    """Raised when Meshroom pipeline execution fails."""


class MeshroomWrapper:
    """Interface to the bundled Meshroom CLI (meshroom_batch)."""

    def __init__(self) -> None:
        self._process: subprocess.Popen[str] | None = None

    def find_meshroom_binary(self) -> Path:
        """Locate the meshroom_batch executable in vendor/meshroom/.

        Returns the path to meshroom_batch or meshroom_batch.exe.
        Raises FileNotFoundError if not found.
        """
        meshroom_dir = get_meshroom_dir()
        candidates = [
            meshroom_dir / "bin" / "meshroom_batch.exe",
            meshroom_dir / "bin" / "meshroom_batch",
            meshroom_dir / "meshroom_batch.exe",
            meshroom_dir / "meshroom_batch",
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate

        raise FileNotFoundError(
            f"meshroom_batch not found in {meshroom_dir}. "
            "Please place Meshroom binaries in vendor/meshroom/bin/."
        )

    def build_command(
        self,
        input_dir: Path,
        output_dir: Path,
        config: PipelineConfig,
    ) -> list[str]:
        """Build the meshroom_batch command with pipeline selection.

        Uses --pipeline flag for quality preset (Draft vs Standard) and
        a single --paramOverrides for essential fixes only, to work around
        Meshroom 2025.1.0 multi-override bug on Windows.
        """
        binary = self.find_meshroom_binary()

        cmd = [
            str(binary),
            "--input", str(input_dir),
            "--output", str(output_dir),
            "--forceCompute",
        ]

        # Select Meshroom built-in pipeline for quality preset
        pipeline_name = get_pipeline_name(config.preset)
        if pipeline_name is not None:
            cmd.extend(["--pipeline", pipeline_name])

        # Only pass essential overrides (autoTransform fix + optional CPU mode)
        overrides = build_essential_overrides(force_cpu=config.force_cpu)
        if overrides:
            cmd.append("--paramOverrides")
            cmd.extend(overrides)

        if config.max_threads is not None and config.max_threads > 0:
            cmd.extend(["--maxThreads", str(config.max_threads)])

        return cmd

    def run_pipeline(
        self,
        input_dir: Path,
        output_dir: Path,
        config: PipelineConfig,
        progress_callback: Callable[[str, float], None] | None = None,
    ) -> Path:
        """Execute the full Meshroom reconstruction pipeline.

        Args:
            input_dir: Directory containing input images.
            output_dir: Directory for pipeline output.
            config: Pipeline configuration with quality preset.
            progress_callback: Optional callback(stage_name, progress_pct).

        Returns:
            Path to the output textured mesh (OBJ file).

        Raises:
            MeshroomError: If the pipeline fails.
            FileNotFoundError: If meshroom_batch is not found.
        """
        cmd = self.build_command(input_dir, output_dir, config)
        logger.info("Running Meshroom: %s", " ".join(cmd))

        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Use subprocess.run with captured output — Meshroom spawns
            # child processes internally so Popen line-by-line reading
            # can lose the process handle and return prematurely.
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600,  # 1 hour max
            )

            # Parse stdout for progress after completion
            if progress_callback and result.stdout:
                for line in result.stdout.splitlines():
                    stage, pct = self._parse_progress(line)
                    if stage:
                        progress_callback(stage, pct)

            if result.returncode != 0:
                raise MeshroomError(
                    f"meshroom_batch exited with code {result.returncode}.\n"
                    f"stderr: {result.stderr[-500:] if result.stderr else '(empty)'}"
                )

        except subprocess.TimeoutExpired:
            raise MeshroomError("Pipeline timed out after 1 hour")
        except FileNotFoundError:
            raise
        except MeshroomError:
            raise
        except Exception as e:
            raise MeshroomError(f"Pipeline execution failed: {e}") from e

        mesh_path = self._find_output_mesh(output_dir)
        if mesh_path is None:
            raise MeshroomError("No output mesh found after pipeline completion")

        return mesh_path

    def cancel(self) -> None:
        """Terminate the running meshroom_batch process if any."""
        process = self._process
        if process is not None:
            process.terminate()
            self._process = None

    def _parse_progress(self, line: str) -> tuple[str | None, float]:
        """Parse a meshroom_batch output line for stage progress.

        Returns (stage_name, progress_percentage) or (None, 0.0).
        """
        # Match lines like "[1/12] CameraInit" or "Starting Process for 'Texturing_1'"
        known_stages = [
            "CameraInit", "FeatureExtraction", "ImageMatching",
            "FeatureMatching", "StructureFromMotion", "PrepareDenseScene",
            "DepthMap", "DepthMapFilter", "Meshing",
            "MeshFiltering", "Texturing", "Publish",
        ]
        for stage in known_stages:
            if stage in line:
                if "Starting Process" in line:
                    return stage, 0.0
                return stage, 0.0
        return None, 0.0

    def _find_output_mesh(self, output_dir: Path) -> Path | None:
        """Find the textured OBJ mesh in the pipeline output directory.

        First checks the --output directory. If empty (Meshroom 2025.1.0
        Draft pipeline Publish bug), falls back to the MeshroomCache
        Texturing directory and copies files to output_dir.
        """
        # Check the output directory first (Standard pipeline path)
        for obj in output_dir.rglob("*.obj"):
            return obj

        # Fallback: search MeshroomCache for the most recent textured mesh
        cache_dir = Path(tempfile.gettempdir()) / "MeshroomCache" / "Texturing"
        if not cache_dir.exists():
            return None

        # Find the most recently modified texturedMesh.obj in cache
        candidates = sorted(
            cache_dir.rglob("texturedMesh.obj"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if not candidates:
            return None

        # Copy the mesh and its companion files to output_dir
        source_dir = candidates[0].parent
        logger.info("Publish node skipped; copying from cache: %s", source_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        for f in source_dir.iterdir():
            if f.suffix in {".obj", ".mtl", ".exr", ".png", ".jpg"}:
                shutil.copy2(f, output_dir / f.name)

        copied = output_dir / "texturedMesh.obj"
        return copied if copied.exists() else None
