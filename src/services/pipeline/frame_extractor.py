"""Video frame extraction using OpenCV.

AliceVision does not natively handle video input, so frames must be
extracted first. Selects the best frames based on sharpness scoring.
"""

import logging
from pathlib import Path

import cv2
import numpy as np

from src.lib.paths import ensure_dir_exists

logger = logging.getLogger(__name__)


class FrameExtractor:
    """Extracts and selects the best frames from a video file."""

    def extract_frames(
        self,
        video_path: Path,
        output_dir: Path,
        fps: float = 2.0,
    ) -> list[Path]:
        """Extract frames from a video at the given frame rate.

        Args:
            video_path: Path to the input video file.
            output_dir: Directory to save extracted frame images.
            fps: Target frames per second to extract.

        Returns:
            List of paths to extracted frame images (JPEG).
        """
        ensure_dir_exists(output_dir)

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        video_fps = cap.get(cv2.CAP_PROP_FPS)
        if video_fps <= 0:
            video_fps = 30.0

        frame_interval = max(1, int(video_fps / fps))
        extracted: list[Path] = []
        frame_idx = 0

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % frame_interval == 0:
                    filename = f"frame_{frame_idx:06d}.jpg"
                    frame_path = output_dir / filename
                    cv2.imwrite(str(frame_path), frame)
                    extracted.append(frame_path)

                frame_idx += 1
        finally:
            cap.release()

        logger.info(
            "Extracted %d frames from %s (interval=%d)",
            len(extracted), video_path.name, frame_interval,
        )
        return extracted

    def compute_sharpness(self, frame: np.ndarray) -> float:
        """Compute sharpness score using Laplacian variance.

        Higher values indicate sharper images.

        Args:
            frame: BGR image as numpy array.

        Returns:
            Sharpness score (Laplacian variance).
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        return float(laplacian.var())

    def select_best_frames(
        self,
        candidates: list[Path],
        max_frames: int = 60,
    ) -> list[Path]:
        """Select the best frames from candidates based on sharpness.

        Args:
            candidates: List of frame image paths to evaluate.
            max_frames: Maximum number of frames to keep.

        Returns:
            List of selected frame paths, sorted by original order.
        """
        if len(candidates) <= max_frames:
            return candidates

        scored: list[tuple[float, int, Path]] = []
        for idx, path in enumerate(candidates):
            frame = cv2.imread(str(path))
            if frame is None:
                continue
            score = self.compute_sharpness(frame)
            scored.append((score, idx, path))

        scored.sort(key=lambda x: x[0], reverse=True)
        selected = scored[:max_frames]
        selected.sort(key=lambda x: x[1])

        return [path for _, _, path in selected]
