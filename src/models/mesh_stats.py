"""Data models for mesh statistics and scale calibration."""

from enum import Enum

from pydantic import BaseModel, Field


class CalibrationMethod(str, Enum):
    """Method used for scale calibration."""

    AUTO_LANDMARK = "auto_landmark"
    MANUAL = "manual"


class MeshStats(BaseModel):
    """Geometric statistics for a reconstructed mesh."""

    vertex_count: int
    face_count: int
    has_texture: bool = False
    has_vertex_colors: bool = False
    bounding_box_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    surface_area_mm2: float | None = None
    watertight: bool | None = None
    boundary_edges: int | None = None


class ScaleCalibration(BaseModel):
    """Scale calibration data linking pixel distances to real-world millimeters."""

    method: CalibrationMethod
    landmark_type: str | None = None
    pixel_distance: float
    real_world_mm: float = Field(gt=0)
    scale_factor: float = Field(gt=0)
    manual_override: bool = False
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    fallback_chain: list[str] = Field(default_factory=list)
