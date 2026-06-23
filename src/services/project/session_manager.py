"""Session lifecycle management with anonymous timestamp-based IDs (FR-021)."""

import shutil
from datetime import datetime
from pathlib import Path

from src.lib.paths import ensure_dir_exists
from src.models.project import Project
from src.models.session import ReconstructionSession


class SessionManager:
    """Manages reconstruction session lifecycle and temp cleanup."""

    def create_session(self, project: Project) -> ReconstructionSession:
        """Create a new reconstruction session with anonymous timestamp ID."""
        session_id = self.generate_session_id()
        session_dir = self.get_session_dir(project, session_id)
        ensure_dir_exists(session_dir)

        return ReconstructionSession(
            id=session_id,
            output_dir=session_dir,
        )

    def generate_session_id(self) -> str:
        """Generate a timestamp-based anonymous session ID (no PII per FR-021)."""
        return datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    def get_session_dir(self, project: Project, session_id: str) -> Path:
        """Return the directory for a given session within a project."""
        return project.project_dir / "sessions" / session_id

    def cleanup_temp_files(self, session: ReconstructionSession) -> None:
        """Delete temporary pipeline working files for a session (FR-019).

        Removes the 'temp' subdirectory within the session output directory.
        Completed model files in the session directory are preserved.
        """
        if session.output_dir is None:
            return

        temp_dir = session.output_dir / "temp"
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
