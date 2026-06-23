"""Anatomical landmark-based scale calibration.

Computes a real-world scale factor using the median of multiple
population-average facial distance ratios. Applied as a uniform
scale to the reconstructed mesh.

Reference measurements (population averages):
  - Interpupillary distance (IPD): 62.5 mm
  - Intercanthal distance: 35.5 mm
  - Nose width (alar): 30.0 mm
  - Mouth width: 50.0 mm
  - Bizygomatic width: 135.0 mm

Coordinate system: Input mesh is in AliceVision's arbitrary units.
Output mesh is scaled to millimeters. Scale is applied as a uniform
factor (multiply all vertex positions). In-place=False (copy semantics).
"""

import logging
from pathlib import Path
from statistics import median

import numpy as np
import trimesh

from src.models.mesh_stats import CalibrationMethod, ScaleCalibration
from src.services.scaling.landmark_detector import LANDMARK_INDICES

logger = logging.getLogger(__name__)

# Population-average facial measurements in millimeters
REFERENCE_MEASUREMENTS: dict[str, dict[str, float | list[int]]] = {
    "ipd": {
        "mm": 62.5,
        "landmark_a": LANDMARK_INDICES["left_iris_center"],
        "landmark_b": LANDMARK_INDICES["right_iris_center"],
    },
    "intercanthal": {
        "mm": 35.5,
        "landmark_a": LANDMARK_INDICES["left_eye_inner"],
        "landmark_b": LANDMARK_INDICES["right_eye_inner"],
    },
    "nose_width": {
        "mm": 30.0,
        "landmark_a": LANDMARK_INDICES["nose_left"],
        "landmark_b": LANDMARK_INDICES["nose_right"],
    },
    "mouth_width": {
        "mm": 50.0,
        "landmark_a": LANDMARK_INDICES["mouth_left"],
        "landmark_b": LANDMARK_INDICES["mouth_right"],
    },
    "bizygomatic": {
        "mm": 135.0,
        "landmark_a": LANDMARK_INDICES["left_cheek"],
        "landmark_b": LANDMARK_INDICES["right_cheek"],
    },
}


class ScaleCalculator:
    """Computes scale factors from anatomical landmarks."""

    def compute_scale_factor(
        self,
        landmarks_3d: dict[int, tuple[float, float, float]],
        reference_measurements: dict[str, dict[str, object]] | None = None,
    ) -> ScaleCalibration:
        """Compute scale factor from multiple anatomical distance ratios.

        Uses the median of all available landmark pair ratios for robustness.

        Args:
            landmarks_3d: 3D landmark positions (from SfM triangulation or
                normalized coordinates scaled by image dimensions).
            reference_measurements: Custom reference measurements. Defaults to
                population averages.

        Returns:
            ScaleCalibration with computed scale factor.
        """
        refs = reference_measurements or REFERENCE_MEASUREMENTS
        scale_factors: list[float] = []
        fallback_chain: list[str] = []

        for name, ref in refs.items():
            idx_a = int(ref["landmark_a"])  # type: ignore[arg-type]
            idx_b = int(ref["landmark_b"])  # type: ignore[arg-type]
            ref_mm = float(ref["mm"])  # type: ignore[arg-type]

            if idx_a not in landmarks_3d or idx_b not in landmarks_3d:
                fallback_chain.append(f"{name}: landmarks not found")
                continue

            a = np.array(landmarks_3d[idx_a])
            b = np.array(landmarks_3d[idx_b])
            pixel_dist = float(np.linalg.norm(a - b))

            if pixel_dist < 1e-6:
                fallback_chain.append(f"{name}: zero distance")
                continue

            factor = ref_mm / pixel_dist
            scale_factors.append(factor)
            logger.debug(
                "%s: pixel_dist=%.4f, ref_mm=%.1f, factor=%.6f",
                name, pixel_dist, ref_mm, factor,
            )

        if not scale_factors:
            raise ValueError(
                "Cannot compute scale: no valid landmark pairs found. "
                f"Attempts: {fallback_chain}"
            )

        median_factor = median(scale_factors)
        best_idx = min(
            range(len(scale_factors)),
            key=lambda i: abs(scale_factors[i] - median_factor),
        )

        available_names = [
            n for n in refs
            if int(refs[n]["landmark_a"]) in landmarks_3d  # type: ignore[arg-type]
            and int(refs[n]["landmark_b"]) in landmarks_3d  # type: ignore[arg-type]
        ]
        best_name = available_names[best_idx] if best_idx < len(available_names) else "median"

        return ScaleCalibration(
            method=CalibrationMethod.AUTO_LANDMARK,
            landmark_type=best_name,
            pixel_distance=1.0,
            real_world_mm=median_factor,
            scale_factor=median_factor,
            confidence=min(1.0, len(scale_factors) / len(refs)),
            fallback_chain=fallback_chain,
        )

    def apply_scale(
        self,
        mesh_path: Path,
        scale_factor: float,
        output_path: Path,
    ) -> Path:
        """Apply uniform scale factor to a mesh and save.

        Multiplies all vertex positions by scale_factor. This converts
        the mesh from arbitrary AliceVision units to millimeters.
        Does NOT modify the input file (copy semantics).

        Args:
            mesh_path: Path to input OBJ mesh.
            scale_factor: Uniform scale multiplier (mm per unit).
            output_path: Path to save the scaled mesh.

        Returns:
            Path to the saved scaled mesh.
        """
        mesh = trimesh.load(str(mesh_path), process=False)
        mesh.vertices *= scale_factor  # type: ignore[union-attr]
        mesh.export(str(output_path))  # type: ignore[union-attr]
        logger.info(
            "Scaled mesh by %.6f: %s -> %s",
            scale_factor, mesh_path.name, output_path.name,
        )
        return output_path
