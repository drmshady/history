"""Dataset import panel with folder/video selection and processing trigger."""

import logging
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.models.dataset import DatasetLabel, InputSet, InputType

logger = logging.getLogger(__name__)

VIDEO_FILTER = "Video Files (*.mp4 *.avi *.mov *.mkv);;All Files (*)"


class ImportPanel(QWidget):
    """Panel for importing image folders or videos for reconstruction."""

    start_processing = Signal(InputSet, DatasetLabel)

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumWidth(280)
        self._input_set: InputSet | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # Dataset label selection
        label_group = QGroupBox("Dataset Label")
        label_layout = QVBoxLayout(label_group)
        self.label_combo = QComboBox()
        self.label_combo.addItem("Resting", DatasetLabel.RESTING)
        self.label_combo.addItem("Lip Retracted", DatasetLabel.LIP_RETRACTED)
        label_layout.addWidget(self.label_combo)
        layout.addWidget(label_group)

        # Import section
        import_group = QGroupBox("Import Data")
        import_layout = QVBoxLayout(import_group)

        self.import_folder_btn = QPushButton("Import Folder...")
        self.import_folder_btn.clicked.connect(self._on_import_folder)
        import_layout.addWidget(self.import_folder_btn)

        self.import_video_btn = QPushButton("Import Video...")
        self.import_video_btn.clicked.connect(self._on_import_video)
        import_layout.addWidget(self.import_video_btn)

        self.import_status = QLabel("No data imported")
        self.import_status.setWordWrap(True)
        import_layout.addWidget(self.import_status)

        layout.addWidget(import_group)

        # Processing
        self.start_btn = QPushButton("Start Processing")
        self.start_btn.setEnabled(False)
        self.start_btn.setMinimumHeight(40)
        self.start_btn.clicked.connect(self._on_start)
        layout.addWidget(self.start_btn)

        layout.addStretch()

    def _on_import_folder(self) -> None:
        """Handle Import Folder button click."""
        folder = QFileDialog.getExistingDirectory(
            self, "Select Image Folder"
        )
        if not folder:
            return

        folder_path = Path(folder)
        image_extensions = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
        images = sorted(
            p for p in folder_path.iterdir()
            if p.is_file() and p.suffix.lower() in image_extensions
        )

        if not images:
            self.import_status.setText("No supported images found in folder")
            self.start_btn.setEnabled(False)
            return

        self._input_set = InputSet(
            input_type=InputType.PHOTOS,
            image_paths=images,
        )
        self.import_status.setText(f"Loaded {len(images)} images from\n{folder_path.name}/")
        self.start_btn.setEnabled(True)
        logger.info("Imported %d images from %s", len(images), folder)

    def _on_import_video(self) -> None:
        """Handle Import Video button click."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Video File", "", VIDEO_FILTER
        )
        if not file_path:
            return

        video = Path(file_path)
        self._input_set = InputSet(
            input_type=InputType.VIDEO,
            video_path=video,
        )
        self.import_status.setText(f"Loaded video:\n{video.name}")
        self.start_btn.setEnabled(True)
        logger.info("Imported video: %s", file_path)

    def _on_start(self) -> None:
        """Handle Start Processing button click."""
        if self._input_set is None:
            return

        label = self.label_combo.currentData()
        self.start_btn.setEnabled(False)
        self.start_processing.emit(self._input_set, label)

    def reset(self) -> None:
        """Reset the panel to initial state."""
        self._input_set = None
        self.import_status.setText("No data imported")
        self.start_btn.setEnabled(False)
        self.label_combo.setCurrentIndex(0)

    def get_input_set(self) -> InputSet | None:
        """Return the currently loaded input set."""
        return self._input_set

    def get_dataset_label(self) -> DatasetLabel:
        """Return the currently selected dataset label."""
        return self.label_combo.currentData()  # type: ignore[return-value]
