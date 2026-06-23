"""Data model for the top-level Project manifest."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from src.models.dataset import DatasetLabel, InputSet
from src.models.mesh_stats import MeshStats, ScaleCalibration
from src.models.pipeline_config import PipelineConfig
from src.models.session import StageResult


class ReconstructionResult(BaseModel):
    """Output of a single reconstruction pipeline run."""

    id: str
    created_at: datetime = Field(default_factory=datetime.now)
    dataset_label: DatasetLabel = DatasetLabel.RESTING
    pipeline_config: PipelineConfig = Field(default_factory=PipelineConfig)
    mesh_file: Path
    material_file: Path | None = None
    texture_files: list[Path] = Field(default_factory=list)
    mesh_stats: MeshStats = Field(default_factory=MeshStats)
    duration_seconds: float = 0.0
    pipeline_stages: list[StageResult] = Field(default_factory=list)
    result_dir: Path | None = None


class Project(BaseModel):
    """Top-level project manifest."""

    id: str
    name: str = Field(max_length=255, min_length=1)
    version: str = "1.0"
    created_at: datetime = Field(default_factory=datetime.now)
    modified_at: datetime = Field(default_factory=datetime.now)
    project_dir: Path
    datasets: dict[DatasetLabel, InputSet] = Field(default_factory=dict)
    scale_calibration: ScaleCalibration | None = None
    current_result: dict[DatasetLabel, ReconstructionResult] = Field(default_factory=dict)
    previous_result: dict[DatasetLabel, ReconstructionResult] = Field(default_factory=dict)

    def save(self) -> None:
        """Serialize project to project.json in the project directory."""
        manifest = self.project_dir / "project.json"
        manifest.write_text(
            self.model_dump_json(indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, project_dir: Path) -> "Project":
        """Deserialize project from project.json in the given directory."""
        manifest = project_dir / "project.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        return cls.model_validate(data)
