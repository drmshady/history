"""Project lifecycle management: create, load, save, list projects."""

import uuid
from datetime import datetime
from pathlib import Path

from src.lib.paths import ensure_dir_exists
from src.models.project import Project


class ProjectManager:
    """Manages project creation, persistence, and retrieval."""

    def create_project(self, name: str, base_dir: Path) -> Project:
        """Create a new project with a unique directory under base_dir."""
        project_id = str(uuid.uuid4())
        project_dir = ensure_dir_exists(base_dir / project_id)

        project = Project(
            id=project_id,
            name=name,
            project_dir=project_dir,
        )
        project.save()
        return project

    def load_project(self, project_dir: Path) -> Project:
        """Load a project from its directory."""
        return Project.load(project_dir)

    def save_project(self, project: Project) -> None:
        """Save a project to disk, updating modified_at."""
        project.modified_at = datetime.now()
        project.save()

    def list_projects(self, base_dir: Path) -> list[Project]:
        """List all projects found under base_dir."""
        projects: list[Project] = []
        if not base_dir.exists():
            return projects

        for child in sorted(base_dir.iterdir()):
            manifest = child / "project.json"
            if child.is_dir() and manifest.exists():
                try:
                    projects.append(Project.load(child))
                except Exception:
                    continue

        return projects
