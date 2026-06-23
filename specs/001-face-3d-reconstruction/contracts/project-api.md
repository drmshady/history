# Internal API Contract: Project Management

**Module**: `src/project/project_manager.py`, `src/project/result_history.py`

## Project Manager

```python
class ProjectManager:
    """Create, save, load, and delete reconstruction projects."""

    def create_project(self, name: str, base_dir: Path) -> Project:
        """
        Create a new project with a unique directory.

        Args:
            name: User-facing project name.
            base_dir: Parent directory for project storage.

        Returns:
            New Project with CREATED state.

        Raises:
            ProjectError: If base_dir is not writable.
        """

    def load_project(self, project_dir: Path) -> Project:
        """
        Load an existing project from disk.

        Reads project.json and validates all referenced files exist.
        Cleans up incomplete operations (_in_progress, _deleting dirs).

        Args:
            project_dir: Path to project directory.

        Returns:
            Loaded Project.

        Raises:
            ProjectNotFoundError: If project.json is missing.
            ProjectCorruptError: If manifest is invalid.
            InputMissingError: If referenced input files moved/deleted.
        """

    def save_project(self, project: Project) -> None:
        """
        Save project state to disk (atomic write).

        Uses write-to-temp + os.replace pattern for crash safety.
        """

    def delete_project(self, project: Project) -> None:
        """
        Delete project directory and all contents.

        Requires user confirmation (handled by caller/UI).
        """

    def list_projects(self, base_dir: Path) -> list[ProjectSummary]:
        """
        List all projects in the base directory.

        Returns summary info without loading full project data.
        """
```

## Result History Manager

```python
class ResultHistoryManager:
    """Manages the two-result retention policy (FR-021)."""

    def __init__(self, project_dir: Path):
        self.results_dir = project_dir / "results"

    def stage_new_result(self) -> Path:
        """
        Get the staging directory for a new reconstruction.

        Returns:
            Path to results/_in_progress/ directory (created if needed).
        """

    def commit_result(self, result_metadata: ReconstructionResult) -> None:
        """
        Rotate results: previous deleted, current -> previous,
        staging -> current. Crash-safe via atomic renames.

        Sequence:
            1. previous/ -> _deleting/ (atomic rename)
            2. current/  -> previous/  (atomic rename)
            3. _in_progress/ -> current/ (atomic rename)
            4. Delete _deleting/ contents
            5. Update project.json atomically

        Raises:
            ResultRotationError: If rotation fails mid-way.
        """

    def cleanup_incomplete(self) -> None:
        """
        Called on project load to clean up interrupted operations.
        Removes _deleting/ and _in_progress/ directories if present.
        """

    def get_current(self) -> ReconstructionResult | None:
        """Return the current result, or None if no reconstruction done."""

    def get_previous(self) -> ReconstructionResult | None:
        """Return the previous result, or None if only one run done."""
```

## Project Directory Layout

```
{project_dir}/
  project.json            # Project manifest (atomic writes)
  results/
    current/              # Most recent reconstruction result
      mesh.obj
      mesh.mtl
      texture_0.png
      metadata.json       # MeshStats + PipelineConfig + timing
    previous/             # Second-most-recent result (for comparison)
      mesh.obj
      mesh.mtl
      texture_0.png
      metadata.json
    _in_progress/         # Staging area during reconstruction (cleaned on startup)
    _deleting/            # Marked for deletion during rotation (cleaned on startup)
```

## Project JSON Schema (v1.0)

```json
{
  "version": "1.0",
  "id": "uuid-string",
  "name": "Project Name",
  "created_at": "2026-02-17T14:30:00Z",
  "modified_at": "2026-02-17T15:45:00Z",
  "input": {
    "type": "photos|video",
    "image_paths": ["..."],
    "video_path": null,
    "frame_extraction": null
  },
  "scale_calibration": {
    "method": "auto_landmark|manual",
    "landmark_type": "ipd",
    "real_world_mm": 63.0,
    "manual_override": false
  },
  "results": {
    "current": { "id": "...", "preset": "...", "...": "..." },
    "previous": null
  }
}
```
