# Quickstart: Face 3D Reconstruction

**Branch**: `001-face-3d-reconstruction` | **Date**: 2026-02-17

## Prerequisites

### Required Software
- Python 3.10+ (CPython, Windows x64)
- Meshroom 2023.3.0+ (download from [AliceVision releases](https://github.com/alicevision/Meshroom/releases))
- NVIDIA GPU driver 525+ (for GPU acceleration and AI enhancement)

### Optional
- CUDA Toolkit 12.x (bundled with PyTorch; no separate install needed)

## Setup

### 1. Clone and install dependencies

```bash
git checkout 001-face-3d-reconstruction
pip install -r requirements.txt
```

### 2. Configure Meshroom path

Set the `MESHROOM_DIR` environment variable to the extracted Meshroom directory:

```bash
export MESHROOM_DIR="C:/tools/Meshroom-2023.3"
```

Or create a `.env` file in the project root:
```
MESHROOM_DIR=C:/tools/Meshroom-2023.3
```

### 3. Verify GPU detection

```bash
python -m src.utils.gpu_detector
```

Expected output:
```
GPU detected: NVIDIA GeForce RTX 3060 (8 GB VRAM)
CUDA available: True
AI enhancement: ENABLED
```

Or for CPU-only:
```
No compatible GPU detected.
AI enhancement: DISABLED (CPU-only mode)
Base reconstruction: AVAILABLE
```

## Running the Application

```bash
python -m src.main
```

## Quick Workflow

1. **Create a project**: File > New Project
2. **Import photos**: Click "Import" > select 20+ face photos (JPEG/PNG)
3. **Select quality preset**: Draft (fast) / Standard / High
4. **Start reconstruction**: Click "Reconstruct"
5. **View result**: 3D viewer opens automatically when done
6. **Export**: File > Export > choose OBJ, STL, or PLY

## Project Structure

```
src/
├── main.py                  # Application entry point
├── ui/                      # PySide6 GUI components
│   ├── main_window.py       # Main window
│   ├── viewer_3d.py         # 3D mesh viewer (VTK/PyVista)
│   ├── comparison_view.py   # Side-by-side comparison
│   └── ...
├── pipeline/                # Photogrammetry pipeline
│   ├── orchestrator.py      # Pipeline coordinator
│   ├── meshroom_wrapper.py  # Meshroom CLI integration
│   └── ...
├── enhancement/             # AI mesh enhancement (GPU-only)
├── mesh/                    # 3D mesh I/O and operations
├── project/                 # Project lifecycle management
├── models/                  # Pydantic data models
└── utils/                   # Shared utilities
```

## Key Dependencies

| Package | Purpose |
|---------|---------|
| PySide6 | Desktop GUI (Qt 6) |
| pyvista + pyvistaqt | 3D mesh viewer (VTK) |
| trimesh | Mesh loading and export |
| open3d | Geometry processing |
| mediapipe | Facial landmark detection |
| opencv-python | Video frame extraction |
| torch / onnxruntime-gpu | AI model inference (GPU-only) |
| pydantic | Data models and validation |

## Running Tests

```bash
# All tests
pytest tests/

# Unit tests only
pytest tests/unit/

# Integration tests (requires Meshroom)
pytest tests/integration/

# Contract tests
pytest tests/contract/
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `MESHROOM_DIR` | Yes | Path to Meshroom installation |
| `QT_API` | No | Set automatically to "pyside6" |
| `CUDA_VISIBLE_DEVICES` | No | GPU device selection |
