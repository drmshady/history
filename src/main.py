"""Application entry point for Face 3D Reconstruction.

Creates the QApplication, wires UI signals to services, and runs the event loop.
"""

import logging
import os
import sys
from pathlib import Path

# Set QT_API before any Qt imports
os.environ["QT_API"] = "pyside6"

from PySide6.QtCore import QThread, Signal, QObject
from PySide6.QtWidgets import QApplication, QFileDialog

from src.models.dataset import DatasetLabel, InputSet
from src.models.pipeline_config import PipelineConfig
from src.models.project import ReconstructionResult
from src.services.export.mesh_exporter import MeshExporter
from src.services.pipeline.orchestrator import PipelineOrchestrator
from src.services.project.project_manager import ProjectManager
from src.services.project.session_manager import SessionManager
from src.ui.main_window import MainWindow

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


class ReconstructionWorker(QObject):
    """Background worker for running the pipeline off the UI thread."""

    finished = Signal(ReconstructionResult)
    failed = Signal(str)
    progress = Signal(str, float)

    def __init__(
        self,
        orchestrator: PipelineOrchestrator,
        input_set: InputSet,
        config: PipelineConfig,
        output_dir: Path,
    ) -> None:
        super().__init__()
        self.orchestrator = orchestrator
        self.input_set = input_set
        self.config = config
        self.output_dir = output_dir

    def run(self) -> None:
        """Execute the reconstruction pipeline."""
        try:
            result = self.orchestrator.start_reconstruction(
                self.input_set,
                self.config,
                self.output_dir,
                progress_callback=self._on_progress,
            )
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(str(e))

    def _on_progress(self, stage: str, pct: float) -> None:
        self.progress.emit(stage, pct)


class App:
    """Application controller wiring UI to services."""

    def __init__(self) -> None:
        self.project_manager = ProjectManager()
        self.session_manager = SessionManager()
        self.orchestrator = PipelineOrchestrator()
        self.exporter = MeshExporter()
        self._current_result: ReconstructionResult | None = None
        self._worker_thread: QThread | None = None

    def setup(self, window: MainWindow) -> None:
        """Wire signals between UI and services."""
        self.window = window
        window.import_panel.start_processing.connect(self._on_start_processing)
        window.export_requested.connect(self._on_export)

    def _on_start_processing(
        self, input_set: InputSet, label: DatasetLabel
    ) -> None:
        """Handle start processing signal from import panel."""
        config = PipelineConfig()

        # Create a project in a temp location
        base_dir = Path.home() / ".face3d" / "projects"
        base_dir.mkdir(parents=True, exist_ok=True)
        project = self.project_manager.create_project("session", base_dir)
        session = self.session_manager.create_session(project)

        if session.output_dir is None:
            self.window.show_error("Error", "Failed to create session directory")
            return

        output_dir = session.output_dir

        self.window.set_status(f"Processing {label.value} dataset...")

        # Run pipeline in background thread
        self._worker_thread = QThread()
        self._worker = ReconstructionWorker(
            self.orchestrator, input_set, config, output_dir
        )
        self._worker.moveToThread(self._worker_thread)
        self._worker_thread.started.connect(self._worker.run)
        self._worker.finished.connect(
            lambda result: self._on_pipeline_complete(result, label)
        )
        self._worker.failed.connect(self._on_pipeline_failed)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._worker_thread.quit)
        self._worker.failed.connect(self._worker_thread.quit)

        self._worker_thread.start()

    def _on_pipeline_complete(
        self, result: ReconstructionResult, label: DatasetLabel
    ) -> None:
        """Handle pipeline completion."""
        self._current_result = result
        self.window.viewer.load_mesh(result.mesh_file)
        self.window.viewer.set_label(f"Model: {label.value}")
        self.window.set_status(
            f"Reconstruction complete ({result.duration_seconds:.1f}s) - "
            f"{result.mesh_stats.vertex_count} vertices, "
            f"{result.mesh_stats.face_count} faces"
        )
        self.window.import_panel.start_btn.setEnabled(True)

    def _on_pipeline_failed(self, error: str) -> None:
        """Handle pipeline failure."""
        self.window.show_error("Pipeline Error", error)
        self.window.set_status("Pipeline failed")
        self.window.import_panel.start_btn.setEnabled(True)

    def _on_progress(self, stage: str, pct: float) -> None:
        """Handle progress updates."""
        self.window.set_status(f"Processing: {stage} ({pct:.0f}%)")

    def _on_export(self) -> None:
        """Handle export request."""
        if self._current_result is None:
            self.window.show_error("Export", "No model to export")
            return

        dest_dir = QFileDialog.getExistingDirectory(
            self.window, "Select Export Directory"
        )
        if not dest_dir:
            return

        label = self.window.import_panel.get_dataset_label()
        session_id = self._current_result.id[:8]

        exported = self.exporter.export_obj(
            self._current_result.mesh_file,
            Path(dest_dir),
            session_id,
            label,
        )
        self.window.set_status(f"Exported to {exported}")


def main() -> None:
    """Application entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("Face 3D Reconstruction")

    window = MainWindow()
    controller = App()
    controller.setup(window)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
