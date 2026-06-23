"""Data models for reconstruction sessions and pipeline stages."""

from datetime import datetime
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

from src.models.dataset import DatasetLabel, InputSet
from src.models.pipeline_config import PipelineConfig


class StageStatus(str, Enum):
    """Status of a pipeline stage."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class StageResult(BaseModel):
    """Result of a single pipeline stage."""

    stage_name: str
    status: StageStatus = StageStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: float | None = None
    output_path: Path | None = None
    error_message: str | None = None
    progress_pct: float | None = None


class DatasetEntry(BaseModel):
    """A labeled dataset within a session."""

    label: DatasetLabel
    input_set: InputSet


class ReconstructionSession(BaseModel):
    """A reconstruction processing session."""

    id: str
    created_at: datetime = Field(default_factory=datetime.now)
    datasets: list[DatasetEntry] = Field(default_factory=list)
    pipeline_config: PipelineConfig = Field(default_factory=PipelineConfig)
    stages: list[StageResult] = Field(default_factory=list)
    output_dir: Path | None = None
