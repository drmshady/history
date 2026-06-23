"""Data models for input datasets, images, and frame extraction."""

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class DatasetLabel(str, Enum):
    """Label identifying a face dataset position."""

    RESTING = "resting"
    LIP_RETRACTED = "lip_retracted"


class InputType(str, Enum):
    """Type of input source."""

    PHOTOS = "photos"
    VIDEO = "video"


class ImageMetadata(BaseModel):
    """Per-image metadata from EXIF and quality analysis."""

    path: Path
    width: int
    height: int
    focal_length_mm: float | None = None
    camera_model: str | None = None
    face_detected: bool = False
    sharpness_score: float | None = None
    head_yaw_deg: float | None = None
    head_pitch_deg: float | None = None


class FrameExtractionResult(BaseModel):
    """Result of extracting key frames from video input."""

    total_frames_in_video: int
    candidates_evaluated: int
    frames_selected: int
    frames_rejected: int
    selected_frame_indices: list[int] = Field(default_factory=list)
    extracted_image_paths: list[Path] = Field(default_factory=list)
    angular_coverage_deg: float = 0.0
    extraction_params: dict[str, object] = Field(default_factory=dict)


class InputSet(BaseModel):
    """A collection of input images or a single video file."""

    input_type: InputType
    image_paths: list[Path] = Field(default_factory=list)
    video_path: Path | None = None
    frame_extraction: FrameExtractionResult | None = None
    image_metadata: list[ImageMetadata] = Field(default_factory=list)
