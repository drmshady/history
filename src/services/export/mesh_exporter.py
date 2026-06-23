"""Mesh export with anonymous naming (FR-021).

Copies OBJ + MTL + texture files to a destination directory using
session_id and dataset_label for filenames — no patient-identifiable
information.
"""

import logging
import shutil
from pathlib import Path

from src.models.dataset import DatasetLabel

logger = logging.getLogger(__name__)


class MeshExporter:
    """Exports reconstructed meshes with associated material and texture files."""

    def export_obj(
        self,
        source_mesh_path: Path,
        destination_dir: Path,
        session_id: str,
        dataset_label: DatasetLabel,
    ) -> Path:
        """Export an OBJ mesh with MTL and textures to destination.

        Files are named using session_id and dataset_label only (no PII).

        Args:
            source_mesh_path: Path to the source OBJ file.
            destination_dir: Directory to copy files into.
            session_id: Anonymous session identifier.
            dataset_label: Dataset label (resting or lip_retracted).

        Returns:
            Path to the exported OBJ file.
        """
        destination_dir.mkdir(parents=True, exist_ok=True)
        base_name = f"{session_id}_{dataset_label.value}"

        # Copy OBJ
        dest_obj = destination_dir / f"{base_name}.obj"
        shutil.copy2(str(source_mesh_path), str(dest_obj))
        logger.info("Exported mesh: %s", dest_obj.name)

        # Copy MTL if exists
        source_dir = source_mesh_path.parent
        mtl_name = source_mesh_path.stem + ".mtl"
        source_mtl = source_dir / mtl_name
        if source_mtl.exists():
            dest_mtl = destination_dir / f"{base_name}.mtl"
            shutil.copy2(str(source_mtl), str(dest_mtl))

            # Update MTL reference in OBJ file
            obj_text = dest_obj.read_text(encoding="utf-8", errors="replace")
            obj_text = obj_text.replace(mtl_name, dest_mtl.name)
            dest_obj.write_text(obj_text, encoding="utf-8")

        # Copy texture files
        for tex_ext in ("*.png", "*.jpg", "*.jpeg", "*.tif", "*.tiff"):
            for tex_file in source_dir.glob(tex_ext):
                dest_tex = destination_dir / f"{base_name}_{tex_file.name}"
                shutil.copy2(str(tex_file), str(dest_tex))

        return dest_obj
