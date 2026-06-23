"""Quality preset parameter mappings for Meshroom pipeline.

Maps QualityPreset enum values to Meshroom built-in pipeline names and
essential --paramOverrides values.

Note: Meshroom 2025.1.0 on Windows silently fails when given multiple
--paramOverrides values (exits in ~2s without running the pipeline).
Quality selection uses --pipeline flag instead of individual overrides.
"""

from typing import Any

from src.models.pipeline_config import QualityPreset

# Map quality presets to Meshroom built-in pipeline names.
# None means use the default pipeline (photogrammetry / standard quality).
PIPELINE_NAMES: dict[QualityPreset, str | None] = {
    QualityPreset.DRAFT: "photogrammetryDraft",
    QualityPreset.STANDARD: None,
    QualityPreset.HIGH: None,
}

# Meshroom node parameter overrides per quality preset (reference only —
# NOT passed via CLI due to the multi-override bug).
PRESET_PARAMS: dict[QualityPreset, dict[str, dict[str, Any]]] = {
    QualityPreset.DRAFT: {
        "FeatureExtraction": {"describerPreset": "low"},
        "DepthMapEstimation": {
            "downscale": 4,
            "sgmMaxTCams": 4,
            "refineMaxTCams": 2,
        },
        "Meshing": {
            "maxInputPoints": 5_000_000,
            "maxPoints": 500_000,
        },
        "MeshFiltering": {"smoothingIterations": 10},
        "Texturing": {
            "textureSide": 4096,
            "downscale": 4,
        },
    },
    QualityPreset.STANDARD: {
        "FeatureExtraction": {"describerPreset": "normal"},
        "DepthMapEstimation": {
            "downscale": 2,
            "sgmMaxTCams": 10,
            "refineMaxTCams": 6,
        },
        "Meshing": {
            "maxInputPoints": 50_000_000,
            "maxPoints": 5_000_000,
        },
        "MeshFiltering": {"smoothingIterations": 5},
        "Texturing": {
            "textureSide": 8192,
            "downscale": 2,
        },
    },
    QualityPreset.HIGH: {
        "FeatureExtraction": {"describerPreset": "high"},
        "DepthMapEstimation": {
            "downscale": 1,
            "sgmMaxTCams": 14,
            "refineMaxTCams": 10,
        },
        "Meshing": {
            "maxInputPoints": 500_000_000,
            "maxPoints": 50_000_000,
        },
        "MeshFiltering": {"smoothingIterations": 3},
        "Texturing": {
            "textureSide": 16384,
            "downscale": 1,
        },
    },
}

# Fixed seeds for reproducibility (research.md section 3)
REPRODUCIBILITY_SEEDS: dict[str, int] = {
    "FeatureMatching": 42,
    "StructureFromMotion": 42,
}


def get_pipeline_name(preset: QualityPreset) -> str | None:
    """Return the Meshroom --pipeline name for the given preset, or None for default."""
    return PIPELINE_NAMES[preset]


def get_preset_params(preset: QualityPreset) -> dict[str, dict[str, Any]]:
    """Return the Meshroom parameter overrides for the given quality preset."""
    return PRESET_PARAMS[preset]


def build_essential_overrides(force_cpu: bool = False) -> list[str]:
    """Build the minimal --paramOverrides that are safe to pass via CLI.

    Meshroom 2025.1.0 on Windows only reliably applies a single
    --paramOverrides value. We keep only the essential fixes here.
    """
    overrides: list[str] = [
        "StructureFromMotion:useAutoTransform=False",
    ]
    if force_cpu:
        overrides.append("DepthMapEstimation:useCuda=False")
    return overrides


def build_param_overrides(preset: QualityPreset, seed: int = 42) -> list[str]:
    """Build --paramOverrides argument strings for meshroom_batch.

    Returns a list of 'NodeName:paramName=value' strings.

    WARNING: Meshroom 2025.1.0 silently ignores most of these when passed
    as multiple CLI args. Use build_essential_overrides() + --pipeline flag
    instead. This function is kept for reference and potential future use
    with Meshroom config files.
    """
    params = get_preset_params(preset)
    overrides: list[str] = []

    for node_name, node_params in params.items():
        for param_name, value in node_params.items():
            overrides.append(f"{node_name}:{param_name}={value}")

    # Add reproducibility seeds
    overrides.append(f"FeatureMatching:seed={seed}")
    overrides.append(f"StructureFromMotion:seed={seed}")

    return overrides
