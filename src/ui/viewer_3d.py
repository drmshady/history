"""3D mesh viewer using VTK/PyVista embedded in PySide6.

Uses pyvistaqt.QtInteractor for Qt-compatible 3D rendering.
Meshes are loaded via trimesh and converted to PyVista PolyData.
"""

import logging
import os
from pathlib import Path

# Must set QT_API before importing pyvistaqt
os.environ["QT_API"] = "pyside6"

import numpy as np
import pyvista as pv
import trimesh
from pyvistaqt import QtInteractor
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

logger = logging.getLogger(__name__)


class Viewer3D(QWidget):
    """3D mesh viewer widget wrapping pyvistaqt.QtInteractor."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._label = QLabel("")
        self._label.setStyleSheet("padding: 4px; font-weight: bold;")
        layout.addWidget(self._label)

        self._plotter = QtInteractor(self)
        layout.addWidget(self._plotter.interactor)

        self._plotter.set_background("white")
        self._current_mesh_path: Path | None = None

    def load_mesh(self, obj_path: Path) -> None:
        """Load and display an OBJ mesh with texture.

        Loads the mesh via trimesh, converts to PyVista PolyData,
        and displays it in the viewer.

        Args:
            obj_path: Path to the OBJ file to display.
        """
        self._plotter.clear()

        try:
            mesh = trimesh.load(str(obj_path), process=False)
            vertices = np.array(mesh.vertices)  # type: ignore[union-attr]
            faces_raw = np.array(mesh.faces)  # type: ignore[union-attr]

            # Convert to PyVista face format: [n, v0, v1, v2, ...]
            n_faces = len(faces_raw)
            faces_pv = np.column_stack([
                np.full(n_faces, 3, dtype=np.int64),
                faces_raw,
            ]).ravel()

            polydata = pv.PolyData(vertices, faces_pv)

            # Apply vertex colors if available
            if (
                hasattr(mesh, "visual")  # type: ignore[union-attr]
                and hasattr(mesh.visual, "vertex_colors")  # type: ignore[union-attr]
                and mesh.visual.vertex_colors is not None  # type: ignore[union-attr]
            ):
                colors = np.array(mesh.visual.vertex_colors)[:, :3]  # type: ignore[union-attr]
                polydata["RGB"] = colors
                self._plotter.add_mesh(polydata, scalars="RGB", rgb=True)
            else:
                self._plotter.add_mesh(polydata, color="lightgray")

            self._plotter.reset_camera()
            self._current_mesh_path = obj_path
            logger.info("Loaded mesh: %s", obj_path.name)

        except Exception as e:
            logger.error("Failed to load mesh %s: %s", obj_path, e)
            raise

    def clear(self) -> None:
        """Clear the viewer."""
        self._plotter.clear()
        self._current_mesh_path = None
        self._label.setText("")

    def set_label(self, text: str) -> None:
        """Set the label text displayed above the viewer."""
        self._label.setText(text)

    def get_current_mesh_path(self) -> Path | None:
        """Return the path to the currently displayed mesh."""
        return self._current_mesh_path

    def closeEvent(self, event: object) -> None:  # type: ignore[override]
        """Clean up the plotter on close."""
        self._plotter.close()
        super().closeEvent(event)  # type: ignore[arg-type]
