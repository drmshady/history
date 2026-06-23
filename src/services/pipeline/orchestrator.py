"""Pipeline orchestrator — sequences the full reconstruction workflow.

Data flow:
  Input (photos/video)
    → [Video only] Frame extraction (OpenCV)
    → AliceVision pipeline (meshroom_batch)
    → Landmark detection (MediaPipe)
    → Anatomical scaling (population-average)
    → Save results + parameters JSON
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from src.lib.hashing import hash_directory
from src.lib.paths import ensure_dir_exists
from src.models.dataset import InputSet, InputType
from src.models.mesh_stats import MeshStats
from src.models.pipeline_config import PipelineConfig
from src.models.project import ReconstructionResult
from src.models.session import StageResult, StageStatus
from src.services.pipeline.frame_extractor import FrameExtractor
from src.services.pipeline.meshroom_wrapper import MeshroomWrapper
from src.services.scaling.landmark_detector import LandmarkDetector
from src.services.scaling.scale_calculator import ScaleCalculator

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """Coordinates the full reconstruction pipeline for a single dataset."""

    def __init__(self) -> None:
        self.meshroom = MeshroomWrapper()
        self.frame_extractor = FrameExtractor()
        self.landmark_detector = LandmarkDetector()
        self.scale_calculator = ScaleCalculator()
        self._cancelled = False

    def start_reconstruction(
        self,
        input_set: InputSet,
        config: PipelineConfig,
        output_dir: Path,
        progress_callback: Callable[[str, float], None] | None = None,
    ) -> ReconstructionResult:
        """Run the full reconstruction pipeline.

        Sequences: frame extraction (if video) → Meshroom pipeline →
        landmark detection → scaling → save results.

        Args:
            input_set: Input images or video.
            config: Pipeline quality configuration.
            output_dir: Directory for all pipeline output.
            progress_callback: Optional callback(stage_name, pct).

        Returns:
            ReconstructionResult with output mesh and metadata.
        """
        self._cancelled = False
        ensure_dir_exists(output_dir)
        stages: list[StageResult] = []
        start_time = datetime.now()

        # Step 1: Frame extraction if video input
        images_dir: Path
        if input_set.input_type == InputType.VIDEO and input_set.video_path:
            stage = self._run_stage(
                "FrameExtraction",
                lambda: self._extract_frames(input_set, output_dir),
                progress_callback,
            )
            stages.append(stage)
            if stage.status == StageStatus.FAILED:
                raise RuntimeError(f"Frame extraction failed: {stage.error_message}")
            images_dir = output_dir / "frames"
        else:
            # For photo input, create a symlink dir or use images directly
            images_dir = self._prepare_images_dir(input_set, output_dir)

        if self._cancelled:
            raise RuntimeError("Pipeline cancelled by user")

        # Step 2: Meshroom reconstruction
        meshroom_output = output_dir / "meshroom_output"
        stage = self._run_stage(
            "MeshroomReconstruction",
            lambda: self.meshroom.run_pipeline(
                images_dir, meshroom_output, config, progress_callback
            ),
            progress_callback,
        )
        stages.append(stage)
        if stage.status == StageStatus.FAILED:
            raise RuntimeError(f"Meshroom pipeline failed: {stage.error_message}")

        raw_mesh_path = Path(str(stage.output_path))

        if self._cancelled:
            raise RuntimeError("Pipeline cancelled by user")

        # Step 3: Landmark detection + scaling
        stage = self._run_stage(
            "ScaleCalibration",
            lambda: self._apply_scaling(
                input_set, raw_mesh_path, output_dir
            ),
            progress_callback,
        )
        stages.append(stage)

        # Scaling is optional — use raw mesh if scaling fails
        if stage.status == StageStatus.COMPLETED and stage.output_path:
            final_mesh = Path(str(stage.output_path))
        else:
            logger.warning("Scaling failed; using unscaled mesh")
            final_mesh = raw_mesh_path

        # Step 4: Save parameters alongside output (FR-017)
        self._save_parameters(config, input_set, output_dir)

        # Compute basic mesh stats
        mesh_stats = self._compute_mesh_stats(final_mesh)

        elapsed = (datetime.now() - start_time).total_seconds()

        import uuid
        result = ReconstructionResult(
            id=str(uuid.uuid4()),
            mesh_file=final_mesh,
            mesh_stats=mesh_stats,
            duration_seconds=elapsed,
            pipeline_stages=stages,
            pipeline_config=config,
            result_dir=output_dir,
        )

        return result

    def cancel(self) -> None:
        """Cancel the running pipeline."""
        self._cancelled = True
        self.meshroom.cancel()

    def _run_stage(
        self,
        name: str,
        func: Callable[..., Any],
        progress_callback: Callable[[str, float], None] | None,
    ) -> StageResult:
        """Execute a pipeline stage with timing and error handling."""
        stage = StageResult(
            stage_name=name,
            status=StageStatus.RUNNING,
            started_at=datetime.now(),
        )

        if progress_callback:
            progress_callback(name, 0.0)

        try:
            result = func()
            stage.status = StageStatus.COMPLETED
            stage.output_path = result if isinstance(result, Path) else None
        except Exception as e:
            stage.status = StageStatus.FAILED
            stage.error_message = str(e)
            logger.error("Stage %s failed: %s", name, e)
        finally:
            stage.completed_at = datetime.now()
            if stage.started_at:
                stage.duration_seconds = (
                    stage.completed_at - stage.started_at
                ).total_seconds()

        if progress_callback:
            pct = 100.0 if stage.status == StageStatus.COMPLETED else 0.0
            progress_callback(name, pct)

        return stage

    def _extract_frames(self, input_set: InputSet, output_dir: Path) -> Path:
        """Extract frames from video input."""
        frames_dir = ensure_dir_exists(output_dir / "frames")
        if input_set.video_path is None:
            raise ValueError("No video path in input set")

        frames = self.frame_extractor.extract_frames(
            input_set.video_path, frames_dir, fps=2.0
        )
        selected = self.frame_extractor.select_best_frames(frames, max_frames=60)

        # Remove non-selected frames
        selected_set = set(selected)
        for f in frames:
            if f not in selected_set and f.exists():
                f.unlink()

        return frames_dir

    def _prepare_images_dir(self, input_set: InputSet, output_dir: Path) -> Path:
        """Prepare an images directory for photo input."""
        images_dir = ensure_dir_exists(output_dir / "images")

        for src_path in input_set.image_paths:
            dest = images_dir / src_path.name
            if not dest.exists():
                import shutil
                shutil.copy2(str(src_path), str(dest))

        return images_dir

    def _apply_scaling(
        self, input_set: InputSet, mesh_path: Path, output_dir: Path
    ) -> Path:
        """Detect landmarks and apply anatomical scaling to mesh."""
        # Find images for landmark detection
        if input_set.input_type == InputType.PHOTOS and input_set.image_paths:
            sample_images = input_set.image_paths[:5]
        else:
            frames_dir = output_dir / "frames"
            sample_images = sorted(frames_dir.glob("*.jpg"))[:5]

        if not sample_images:
            raise ValueError("No images available for landmark detection")

        # Detect landmarks on first successful image
        landmarks = {}
        for img_path in sample_images:
            landmarks = self.landmark_detector.detect_landmarks(img_path)
            if landmarks:
                break

        if not landmarks:
            raise ValueError("No face landmarks detected in any sample image")

        calibration = self.scale_calculator.compute_scale_factor(landmarks)
        scaled_path = output_dir / "scaled_mesh.obj"
        self.scale_calculator.apply_scale(
            mesh_path, calibration.scale_factor, scaled_path
        )

        return scaled_path

    def _save_parameters(
        self,
        config: PipelineConfig,
        input_set: InputSet,
        output_dir: Path,
    ) -> None:
        """Save pipeline parameters as JSON alongside output (FR-017, FR-020)."""
        params: dict[str, Any] = {
            "pipeline_config": json.loads(config.model_dump_json()),
            "input_type": input_set.input_type.value,
            "image_count": len(input_set.image_paths),
        }

        # Hash input directory for verification
        if input_set.image_paths:
            first_parent = input_set.image_paths[0].parent
            try:
                params["input_hash"] = hash_directory(first_parent)
            except Exception:
                pass

        params_path = output_dir / "parameters.json"
        params_path.write_text(
            json.dumps(params, indent=2, default=str),
            encoding="utf-8",
        )

    def _compute_mesh_stats(self, mesh_path: Path) -> MeshStats:
        """Compute basic geometric statistics for a mesh."""
        try:
            import trimesh
            mesh = trimesh.load(str(mesh_path), process=False)
            vertices = mesh.vertices  # type: ignore[union-attr]
            faces = mesh.faces  # type: ignore[union-attr]
            bbox = vertices.max(axis=0) - vertices.min(axis=0)

            return MeshStats(
                vertex_count=len(vertices),
                face_count=len(faces),
                has_texture=hasattr(mesh, "visual") and mesh.visual is not None,  # type: ignore[union-attr]
                bounding_box_mm=(float(bbox[0]), float(bbox[1]), float(bbox[2])),
            )
        except Exception as e:
            logger.warning("Could not compute mesh stats: %s", e)
            return MeshStats(vertex_count=0, face_count=0)
