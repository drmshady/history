"""Main application window with import panel, 3D viewer, and action toolbar."""

import logging
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QWidget,
)

from src.ui.import_panel import ImportPanel
from src.ui.viewer_3d import Viewer3D

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window for face 3D reconstruction."""

    export_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Face 3D Reconstruction")
        self.setMinimumSize(1200, 800)

        self._setup_menu_bar()
        self._setup_central_widget()
        self._setup_status_bar()

    def _setup_menu_bar(self) -> None:
        """Create the menu bar with File menu."""
        menu_bar = QMenuBar(self)
        self.setMenuBar(menu_bar)

        file_menu = menu_bar.addMenu("&File")

        new_action = file_menu.addAction("&New Session")
        new_action.triggered.connect(self._on_new_session)

        file_menu.addSeparator()

        export_action = file_menu.addAction("&Export Model...")
        export_action.triggered.connect(self._on_export)

        file_menu.addSeparator()

        open_dir_action = file_menu.addAction("Open &Project Directory...")
        open_dir_action.triggered.connect(self._on_open_project_dir)

        file_menu.addSeparator()

        exit_action = file_menu.addAction("E&xit")
        exit_action.triggered.connect(self.close)

    def _setup_central_widget(self) -> None:
        """Create the central widget with import panel (left) and 3D viewer (center)."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.import_panel = ImportPanel()
        splitter.addWidget(self.import_panel)

        self.viewer = Viewer3D()
        splitter.addWidget(self.viewer)

        # Set initial sizes: import panel 300px, viewer takes the rest
        splitter.setSizes([300, 900])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)

    def _setup_status_bar(self) -> None:
        """Create the status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _on_new_session(self) -> None:
        """Handle File > New Session."""
        self.import_panel.reset()
        self.viewer.clear()
        self.status_bar.showMessage("New session started")

    def _on_export(self) -> None:
        """Handle File > Export Model."""
        dest_dir = QFileDialog.getExistingDirectory(
            self, "Select Export Directory"
        )
        if dest_dir:
            self.export_requested.emit()
            self.status_bar.showMessage(f"Exported to {dest_dir}")

    def _on_open_project_dir(self) -> None:
        """Handle File > Open Project Directory."""
        import subprocess
        project_dir = QFileDialog.getExistingDirectory(
            self, "Open Project Directory"
        )
        if project_dir:
            subprocess.Popen(["explorer", project_dir])

    def show_error(self, title: str, message: str) -> None:
        """Show an error dialog."""
        QMessageBox.critical(self, title, message)

    def set_status(self, message: str) -> None:
        """Update the status bar message."""
        self.status_bar.showMessage(message)
