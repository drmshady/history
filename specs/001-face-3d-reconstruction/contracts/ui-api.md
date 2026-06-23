# Internal API Contract: UI Components

**Module**: `src/ui/viewer_3d.py`, `src/ui/comparison_view.py`, `src/ui/progress_panel.py`

## 3D Viewer

```python
class Viewer3D(QWidget):
    """Interactive 3D mesh viewer using PyVista/VTK."""

    def load_mesh(self, mesh: MeshData) -> None:
        """
        Display a mesh in the viewer.
        Loads mesh in background thread, shows spinner during load.
        Converts MeshData -> PyVista PolyData on worker thread.
        Adds mesh to renderer on main thread.
        """

    def clear(self) -> None:
        """Remove all meshes from the viewer."""

    def set_view_preset(self, preset: ViewPreset) -> None:
        """
        Set camera to a predefined angle.
        preset: "front" | "left" | "right" | "three_quarter" | "top"
        """

    def toggle_wireframe(self) -> None:
        """Toggle wireframe overlay on/off."""

    def toggle_texture(self) -> None:
        """Toggle texture display on/off (show vertex colors or flat shading)."""

    # Signals
    mesh_loaded = Signal()        # Emitted when mesh finishes loading
    mesh_load_error = Signal(str) # Emitted on load failure
```

## Comparison View

```python
class ComparisonView(QWidget):
    """Side-by-side mesh comparison using PyVista subplots."""

    def show_comparison(
        self,
        mesh_left: MeshData,
        mesh_right: MeshData,
        label_left: str = "Current",
        label_right: str = "Previous",
    ) -> None:
        """
        Display two meshes side-by-side with synchronized cameras.
        Uses PyVista QtInteractor(shape=(1,2)) + link_views().
        """

    def clear(self) -> None:
        """Remove all meshes from both viewports."""

    # Signals
    comparison_loaded = Signal()
```

## Progress Panel

```python
class ProgressPanel(QWidget):
    """Pipeline progress display with per-stage indicators."""

    def set_stages(self, stages: list[str]) -> None:
        """Configure the list of pipeline stages to display."""

    def update_stage(self, result: StageResult) -> None:
        """
        Update a stage's display.
        Shows: icon (pending/running/done/error), name, elapsed time.
        Running stage shows animated progress indicator.
        """

    def set_overall_progress(self, pct: float, eta_seconds: float) -> None:
        """Update the overall progress bar and ETA display."""

    def reset(self) -> None:
        """Reset all stages to pending state."""

    # Signals
    cancel_requested = Signal()   # User clicked cancel button
```

## Import Dialog

```python
class ImportDialog(QDialog):
    """Photo/video import dialog."""

    def get_input_set(self) -> InputSet | None:
        """
        Show the import dialog.

        Returns:
            InputSet if user selected files, None if cancelled.

        Behavior:
            - File picker for images (multi-select, JPEG/PNG filter).
            - File picker for video (single-select, MP4/MOV filter).
            - Thumbnail preview of selected files.
            - Face detection check on first few images (quick validation).
            - Warning if fewer than 20 images selected.
        """
```

## Export Dialog

```python
class ExportDialog(QDialog):
    """Export format selection dialog."""

    def get_export_config(self) -> ExportConfig | None:
        """
        Show the export dialog.

        Returns:
            ExportConfig with format and output path, None if cancelled.
        """

@dataclass
class ExportConfig:
    format: ExportFormat          # "obj" | "stl" | "ply"
    output_path: Path             # User-chosen output path
    include_texture: bool         # OBJ only
    export_current: bool          # Export current result
    export_previous: bool         # Export previous result
```

## Preset Selector

```python
class PresetSelector(QWidget):
    """Quality preset selector (Draft / Standard / High)."""

    preset_changed = Signal(str)  # Emitted when user selects a preset

    def get_selected_preset(self) -> str:
        """Return "draft" | "standard" | "high"."""

    def set_gpu_available(self, available: bool) -> None:
        """
        Update UI to reflect GPU availability.
        If no GPU: show info badge "CPU-only mode: AI enhancement disabled".
        """
```
