# Internal API Contract: Pipeline Orchestration

**Module**: `src/pipeline/orchestrator.py`

## Pipeline Orchestrator

The central coordinator for the reconstruction pipeline. Manages stage
execution, progress reporting, cancellation, and intermediate state.

### Interface

```python
class PipelineOrchestrator:
    """Coordinates the reconstruction pipeline stages."""

    def start_reconstruction(
        self,
        input_set: InputSet,
        config: PipelineConfig,
        output_dir: Path,
        progress_callback: Callable[[StageResult], None] | None = None,
    ) -> ReconstructionResult:
        """
        Run the full reconstruction pipeline.

        Args:
            input_set: Validated input images/video.
            config: Pipeline configuration with quality preset.
            output_dir: Directory for output files (staging area).
            progress_callback: Called after each stage completes/fails.

        Returns:
            ReconstructionResult with mesh files and metadata.

        Raises:
            PipelineError: If a critical stage fails.
            CancellationError: If the user cancels mid-pipeline.
        """

    def cancel(self) -> None:
        """Request cancellation of the running pipeline."""

    def get_current_stage(self) -> StageResult | None:
        """Return status of the currently executing stage."""

    def resume_from(
        self,
        cache_dir: Path,
        config: PipelineConfig,
        output_dir: Path,
        progress_callback: Callable[[StageResult], None] | None = None,
    ) -> ReconstructionResult:
        """
        Resume a previously interrupted pipeline from its cache.

        Args:
            cache_dir: Meshroom cache directory from previous run.
            config: Pipeline configuration (must match original).
            output_dir: Directory for output files.
            progress_callback: Progress callback.

        Returns:
            ReconstructionResult.
        """
```

### Pipeline Stages (in order)

| # | Stage Name | Input | Output |
|---|-----------|-------|--------|
| 1 | camera_init | Image paths + EXIF | Camera intrinsics JSON |
| 2 | feature_extraction | Images + intrinsics | Feature descriptors |
| 3 | image_matching | Feature descriptors | Image pair list |
| 4 | feature_matching | Image pairs + features | Pairwise matches |
| 5 | structure_from_motion | Matches | Sparse point cloud + poses (.abc) |
| 6 | prepare_dense_scene | Poses + images | Undistorted images |
| 7 | depth_map_estimation | Undistorted images | Per-view depth maps (.exr) |
| 8 | depth_map_filtering | Depth maps | Fused depth maps |
| 9 | meshing | Fused depths | Dense mesh (.obj) |
| 10 | mesh_filtering | Dense mesh | Filtered mesh (.obj) |
| 11 | texturing | Filtered mesh + images | Textured mesh (.obj + .mtl + .png) |

### Progress Callback Contract

```python
# Called after each stage transition
def on_stage_progress(result: StageResult) -> None:
    """
    result.stage_name: str          -- e.g. "feature_extraction"
    result.status: StageStatus      -- "running" | "completed" | "failed"
    result.progress_pct: float      -- 0.0 to 100.0
    result.duration_seconds: float  -- elapsed time for this stage
    result.error_message: str|None  -- error detail if failed
    """
```

### Error Contract

```python
class PipelineError(Exception):
    """Raised when a pipeline stage fails irrecoverably."""
    stage_name: str
    error_message: str
    recoverable: bool  # True if resume_from() can skip this stage

class CancellationError(Exception):
    """Raised when the user cancels the pipeline."""
    last_completed_stage: str
    cache_dir: Path  # Can be passed to resume_from()
```
