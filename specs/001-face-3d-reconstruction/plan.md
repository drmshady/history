# Implementation Plan: Face 3D Reconstruction from Photogrammetry

**Branch**: `001-face-3d-reconstruction` | **Date**: 2026-02-17 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-face-3d-reconstruction/spec.md`

## Summary

Build a PySide6 desktop application that accepts face photogrammetry data (image folders or video), processes it through a bundled AliceVision/Meshroom pipeline, and produces dimensionally accurate textured 3D face meshes. Supports two datasets per session (resting + lip-retracted) with automatic anatomical landmark scaling, anonymous session IDs, and persistent project storage.

## Technical Context

**Language/Version**: Python 3.10+ (CPython, Windows x64)
**Primary Dependencies**: PySide6 (Qt 6 GUI), AliceVision/Meshroom (photogrammetry CLI), VTK/PyVista/pyvistaqt (3D viewer), MediaPipe (landmark detection), Open3D + Trimesh (mesh processing), OpenCV (video frame extraction), Pydantic (data models)
**Storage**: Filesystem-based — JSON manifests + OBJ/MTL/PNG files in project directories
**Testing**: pytest + mypy --strict
**Target Platform**: Windows 10+ (x64), standalone installer or portable archive
**Project Type**: Single desktop application
**Performance Goals**: 30-image dataset completes all pipeline stages without manual intervention; 3D viewer at 60 FPS for 100k+ face meshes
**Constraints**: Fully offline (no network calls), 0.01 mm precision per pipeline stage, deterministic output, no patient-identifiable information in filenames
**Scale/Scope**: Single-user desktop app, 1-2 datasets per session, ~20-100 images per dataset

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Accuracy is Paramount

| Requirement | Plan Compliance |
|---|---|
| 1:1 millimetric scale preservation | MediaPipe anatomical landmarks + population-average scaling (FR-009). Multi-distance median for robustness. |
| 0.01 mm cumulative drift bound | AliceVision operates in consistent coordinate space. Scale applied once as uniform factor post-reconstruction. Single multiplication = no cumulative drift. |
| Rendering on copy; authoritative mesh untouched | VTK/PyVista displays loaded mesh in read-only mode. Export reads from authoritative file. |
| Dimensional faithfulness | Anatomical landmark scaling + user option for manual override. Accuracy limited by population averages (~5% scale error); documented in research.md. |
| Validation against known reference distance | Automated: landmark-based distance comparison. Mesh stats (bounding box, surface area) logged per result. |

**Gate**: PASS

### II. Privacy First

| Requirement | Plan Compliance |
|---|---|
| Fully offline | FR-018: No network calls. AliceVision bundled. MediaPipe models bundled in pip package. |
| Temp artifacts deleted on session end | FR-019: Temporary pipeline files cleaned up. Completed models persist in project directory. |
| No patient-identifiable info in filenames | FR-021: Auto-generated anonymous session IDs (timestamp-based). |
| Encryption at rest | Not required (constitution permits deferral). |

**Gate**: PASS

### III. Reproducible Pipeline

| Requirement | Plan Compliance |
|---|---|
| Bit-identical output | Fixed random seeds on FeatureMatching and SfM nodes. Input images sorted by filename. GPU floating-point variance documented and bounded. |
| Parameters stored alongside output | FR-017: Full parameter JSON saved with each result. |
| No external service dependency | Fully offline. Bundled binaries. No machine-specific paths (relative paths within project). |

**Gate**: PASS (with GPU variance documented)

### Tech Stack Constraints

| Constraint | Compliance |
|---|---|
| Python 3.10+ (CPython, Windows x64) | Yes |
| PySide6 (Qt 6) desktop GUI | Yes — main window, dialogs, progress UI |
| AliceVision via Meshroom CLI | Yes — `meshroom_batch` with `--paramOverrides` |
| Open3D + Trimesh only for geometry | Yes — Open3D for processing, Trimesh for I/O |
| Open3D visualizer or Qt-embedded OpenGL | VTK/PyVista used instead (Open3D cannot embed in PySide6). Constitution says "or"; VTK is Qt-embeddable OpenGL. |
| Windows 10+ standalone distribution | Yes — portable archive with bundled Meshroom |

### Coding Standards

| Standard | Compliance |
|---|---|
| Type hints + Pydantic for DTOs | All data models defined as Pydantic BaseModel in `src/models/` |
| `mypy --strict` on all `src/` | CI/test configuration will enforce |
| 3D math docstrings (coord system, units, in-place vs copy) | Required for all mesh operations in `src/mesh/` and `src/pipeline/` |

## Project Structure

### Documentation (this feature)

```text
specs/001-face-3d-reconstruction/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0: Technology research and decisions
├── data-model.md        # Phase 1: Entity definitions
├── quickstart.md        # Phase 1: Developer setup guide
├── contracts/           # Phase 1: Internal API contracts
│   ├── pipeline-api.md
│   ├── project-api.md
│   ├── mesh-api.md
│   ├── enhancement-api.md
│   └── ui-api.md
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── main.py                    # Application entry point
├── models/                    # Pydantic data models (DTOs)
│   ├── dataset.py             # Dataset, InputSet, ImageMetadata
│   ├── session.py             # ReconstructionSession, StageResult
│   ├── pipeline_config.py     # PipelineConfig, quality presets
│   ├── mesh_stats.py          # MeshStats, ScaleCalibration
│   └── project.py             # Project manifest
├── services/                  # Business logic
│   ├── pipeline/
│   │   ├── orchestrator.py    # Pipeline coordinator (stage sequencing, progress)
│   │   ├── meshroom_wrapper.py # AliceVision CLI interface
│   │   ├── frame_extractor.py # Video → frames (OpenCV)
│   │   └── presets.py         # Quality preset parameter mappings
│   ├── validation/
│   │   ├── input_validator.py # Image/video format, count, quality checks
│   │   └── quality_scorer.py  # Blur detection, brightness, face detection
│   ├── scaling/
│   │   ├── landmark_detector.py  # MediaPipe face landmark detection
│   │   └── scale_calculator.py   # Population-average scaling algorithm
│   ├── project/
│   │   ├── project_manager.py # Create, load, save projects
│   │   └── session_manager.py # Session lifecycle, temp cleanup
│   └── export/
│       └── mesh_exporter.py   # OBJ export with texture files
├── ui/                        # PySide6 GUI
│   ├── main_window.py         # Main application window
│   ├── import_panel.py        # Dataset import + labeling UI
│   ├── progress_panel.py      # Pipeline progress + cancel
│   ├── viewer_3d.py           # VTK/PyVista 3D mesh viewer
│   ├── settings_dialog.py     # Pipeline parameter configuration
│   └── project_browser.py     # Browse previous sessions
└── lib/                       # Shared utilities
    ├── paths.py               # Path resolution, temp directory management
    ├── hashing.py             # Input file hashing (SHA-256)
    └── gpu_detector.py        # NVIDIA GPU detection

tests/
├── unit/
│   ├── test_models.py
│   ├── test_input_validator.py
│   ├── test_quality_scorer.py
│   ├── test_scale_calculator.py
│   └── test_project_manager.py
├── integration/
│   ├── test_meshroom_wrapper.py
│   ├── test_frame_extractor.py
│   └── test_pipeline_orchestrator.py
└── contract/
    └── test_pipeline_api.py

vendor/
└── meshroom/                  # Bundled Meshroom binaries
    ├── bin/
    │   ├── meshroom_batch.exe
    │   └── aliceVision_*.exe
    └── lib/
```

**Structure Decision**: Single desktop application. All source under `src/`, tests under `tests/`, bundled Meshroom under `vendor/`. No frontend/backend split — this is a monolithic desktop app.

## Architecture Overview

### Data Flow

```
Input (photos/video)
  → Validation (format, count, quality)
  → [Video only] Frame Extraction (OpenCV)
  → AliceVision Pipeline (meshroom_batch)
    → Feature Extraction
    → Image Matching
    → Feature Matching
    → Structure-from-Motion
    → Dense Scene Preparation
    → Depth Map Estimation
    → Depth Map Filtering
    → Meshing
    → Texturing
  → Anatomical Landmark Scaling (MediaPipe + SfM poses)
  → Save to Project Directory
  → Display in 3D Viewer (VTK/PyVista)
```

### Key Design Decisions

1. **Pipeline orchestration**: `meshroom_batch` subprocess with `--paramOverrides` for parameter control. Progress tracked by monitoring stage output directories.

2. **Dual dataset handling**: Each dataset processed as an independent pipeline run. Session object holds 1-2 datasets with labels. No cross-dataset operations.

3. **Scaling pipeline**: Run MediaPipe Face Mesh on a subset of input images → detect landmark positions → use SfM camera poses to triangulate 3D positions → compute scale factor from median of multiple population-average distance ratios → apply uniform scale to mesh vertices.

4. **Session persistence**: Completed models stored in project directory under timestamp-based session IDs. Temporary AliceVision cache deleted on session end. JSON manifest tracks all metadata.

5. **3D viewer**: `pyvistaqt.QtInteractor` embedded in PySide6 main window. Load OBJ via Trimesh → convert to PyVista PolyData → display with texture. Switch between resting/retracted models via UI toggle.

## Complexity Tracking

No constitution violations requiring justification. VTK/PyVista replaces Open3D for visualization (constitution allows "Qt-embedded OpenGL" which VTK provides).
