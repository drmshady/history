"""Facial landmark detection using MediaPipe Face Landmarker (Tasks API).

Uses the 478-point face mesh model for detecting anatomical landmarks
including iris centers (indices 468, 473).
"""

import logging
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    FaceLandmarker,
    FaceLandmarkerOptions,
    RunningMode,
)

from src.lib.paths import get_project_root

logger = logging.getLogger(__name__)

# Key landmark indices in MediaPipe Face Mesh (478 points)
LANDMARK_INDICES = {
    "left_iris_center": 468,
    "right_iris_center": 473,
    "left_eye_inner": 133,
    "right_eye_inner": 362,
    "left_eye_outer": 33,
    "right_eye_outer": 263,
    "nose_tip": 1,
    "nose_left": 79,
    "nose_right": 309,
    "mouth_left": 61,
    "mouth_right": 291,
    "left_cheek": 234,
    "right_cheek": 454,
}

MODEL_PATH = get_project_root() / "vendor" / "models" / "face_landmarker.task"


class LandmarkDetector:
    """Detects facial landmarks using MediaPipe FaceLandmarker."""

    def __init__(self, model_path: Path | None = None) -> None:
        model = model_path or MODEL_PATH
        if not model.exists():
            raise FileNotFoundError(
                f"Face landmarker model not found at {model}. "
                "Download from https://storage.googleapis.com/mediapipe-models/"
                "face_landmarker/face_landmarker/float16/latest/face_landmarker.task"
            )

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model)),
            running_mode=RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
        )
        self._landmarker = FaceLandmarker.create_from_options(options)

    def detect_landmarks(
        self, image_path: Path
    ) -> dict[int, tuple[float, float, float]]:
        """Detect face landmarks in an image.

        Args:
            image_path: Path to the input image.

        Returns:
            Dict mapping landmark indices to normalized (x, y, z) coordinates.
            Empty dict if no face detected.
        """
        image = cv2.imread(str(image_path))
        if image is None:
            logger.warning("Cannot read image: %s", image_path)
            return {}

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        result = self._landmarker.detect(mp_image)

        if not result.face_landmarks:
            logger.debug("No face detected in %s", image_path.name)
            return {}

        face = result.face_landmarks[0]
        landmarks: dict[int, tuple[float, float, float]] = {}

        for idx, lm in enumerate(face):
            landmarks[idx] = (float(lm.x), float(lm.y), float(lm.z))

        return landmarks

    def get_pixel_coordinates(
        self,
        landmarks: dict[int, tuple[float, float, float]],
        image_width: int,
        image_height: int,
    ) -> dict[int, tuple[float, float]]:
        """Convert normalized landmarks to pixel coordinates.

        Args:
            landmarks: Normalized landmark coordinates from detect_landmarks().
            image_width: Image width in pixels.
            image_height: Image height in pixels.

        Returns:
            Dict mapping landmark indices to (x_px, y_px) pixel coordinates.
        """
        pixel_coords: dict[int, tuple[float, float]] = {}
        for idx, (nx, ny, _nz) in landmarks.items():
            pixel_coords[idx] = (nx * image_width, ny * image_height)
        return pixel_coords

    def get_named_landmarks(
        self, landmarks: dict[int, tuple[float, float, float]]
    ) -> dict[str, tuple[float, float, float]]:
        """Extract named landmarks from full landmark set.

        Returns:
            Dict mapping landmark names to (x, y, z) normalized coordinates.
        """
        named: dict[str, tuple[float, float, float]] = {}
        for name, idx in LANDMARK_INDICES.items():
            if idx in landmarks:
                named[name] = landmarks[idx]
        return named

    def close(self) -> None:
        """Release MediaPipe resources."""
        self._landmarker.close()
