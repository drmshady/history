"""Data models for pipeline configuration and quality presets."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class QualityPreset(str, Enum):
    """Reconstruction quality preset level."""

    DRAFT = "draft"
    STANDARD = "standard"
    HIGH = "high"


class PipelineConfig(BaseModel):
    """Configuration for a reconstruction pipeline run."""

    preset: QualityPreset = QualityPreset.STANDARD
    seed: int = Field(default=42, ge=0)
    meshroom_params: dict[str, dict[str, Any]] = Field(default_factory=dict)
    force_cpu: bool = False
    gpu_device_id: int | None = None
    max_threads: int | None = None
