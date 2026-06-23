# Research: Face 3D Reconstruction from Photogrammetry

**Branch**: `001-face-3d-reconstruction` | **Date**: 2026-02-17
**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Table of Contents

1. [AliceVision / Meshroom CLI Integration](#1-alicevision--meshroom-cli-integration)
2. [Quality Presets Configuration](#2-quality-presets-configuration)
3. [Reproducibility and Random Seeds](#3-reproducibility-and-random-seeds)
4. [CPU-Only vs GPU-Accelerated Modes](#4-cpu-only-vs-gpu-accelerated-modes)
5. [Facial Landmark Detection](#5-facial-landmark-detection)
6. [Scale Calibration Accuracy](#6-scale-calibration-accuracy)
7. [Head Covering Detection](#7-head-covering-detection)
8. [Video Frame Extraction and Selection](#8-video-frame-extraction-and-selection)
9. [AI Mesh Enhancement Models](#9-ai-mesh-enhancement-models)
10. [AI Hole Filling / Mesh Completion](#10-ai-hole-filling--mesh-completion)
11. [3D Viewer Integration (PySide6)](#11-3d-viewer-integration-pyside6)
12. [Project File Format and Result Retention](#12-project-file-format-and-result-retention)
13. [Output Formats and Export](#13-output-formats-and-export)
14. [System Resource Requirements](#14-system-resource-requirements)

---

## 1. AliceVision / Meshroom CLI Integration

### Decision
Use `meshroom_batch` as the primary CLI entry point for full-pipeline runs. Use `--paramOverrides` for per-node parameter tuning. Individual AliceVision binaries (`aliceVision_*`) available for fine-grained control if needed.

### Rationale
Meshroom provides three CLI levels:
- **`meshroom_batch`**: Headless pipeline runner. Accepts `--input`, `--output`, `--paramOverrides`, `--cache`, `--forceCompute`. Ideal for programmatic invocation.
- **`meshroom_compute`**: Executes a pre-configured `.mg` graph file. Useful for running saved pipeline configurations.
- **Individual binaries**: `aliceVision_cameraInit`, `aliceVision_featureExtraction`, `aliceVision_imageMatching`, `aliceVision_featureMatching`, `aliceVision_structureFromMotion`, `aliceVision_prepareDenseScene`, `aliceVision_depthMapEstimation`, `aliceVision_depthMapFiltering`, `aliceVision_meshing`, `aliceVision_meshFiltering`, `aliceVision_texturing`.

`meshroom_batch` with `--paramOverrides "NodeName:paramName=value"` provides the right balance of simplicity and control for quality presets.

**Bundling**: Ship the Meshroom directory alongside the application (~2-3 GB). The binaries are portable on Windows -- no installer step required. Recommended version: 2023.3.0+ (improved CPU fallback, CUDA 12 support).

### Alternatives Considered
| Alternative | Verdict |
|-------------|---------|
| COLMAP | More mature CLI but lacks built-in texturing; would require separate MVS-Texturing |
| OpenMVG + OpenMVS | More modular but harder to package; more integration glue needed |
| Reality Capture | Superior quality but proprietary; license fee per export |

---

## 2. Quality Presets Configuration

### Decision
Map Draft/Standard/High presets to specific parameter combinations across FeatureExtraction, DepthMapEstimation, Meshing, MeshFiltering, and Texturing nodes.

### Rationale
Meshroom has no built-in named presets in CLI mode. Custom mapping:

| Parameter | Draft | Standard | High |
|-----------|-------|----------|------|
| FeatureExtraction.describerPreset | `low` | `normal` | `high` |
| DepthMapEstimation.downscale | `4` | `2` | `1` |
| DepthMapEstimation.sgmMaxTCams | `4` | `10` | `14` |
| DepthMapEstimation.refineMaxTCams | `2` | `6` | `10` |
| Meshing.maxInputPoints | `5000000` | `50000000` | `500000000` |
| Meshing.maxPoints | `500000` | `5000000` | `50000000` |
| MeshFiltering.smoothingIterations | `10` | `5` | `3` |
| Texturing.textureSide | `4096` | `8192` | `16384` |
| Texturing.downscale | `4` | `2` | `1` |

Approximate processing times for 30 images (GPU, RTX 3060+):
- **Draft**: 2-5 minutes
- **Standard**: 8-15 minutes
- **High**: 20-45 minutes

On CPU-only, multiply by 5-15x. Draft remains practical; High is impractical on CPU.

### Alternatives Considered
- Pre-configured `.mg` template files (one per preset) instead of inline `--paramOverrides`. Cleaner for distribution but harder to customize at runtime.

---

## 3. Reproducibility and Random Seeds

### Decision
Set `--seed` on FeatureMatching and StructureFromMotion nodes. Use `--forceCompute` or managed cache to guarantee fresh runs. Store the complete parameter set alongside each result.

### Rationale
Non-determinism sources:
1. **FeatureMatching**: RANSAC random sampling. Pin via `FeatureMatching:seed=42`.
2. **StructureFromMotion**: Incremental SfM RANSAC. Pin via `StructureFromMotion:seed=42`.
3. **DepthMapEstimation**: GPU floating-point non-determinism. Cannot be fully eliminated on GPU; CPU mode is more deterministic.

For strict reproducibility, CPU-mode with pinned seeds and `--maxThreads 1` is bitwise reproducible but extremely slow. Recommended: accept near-reproducibility (same params + seeds + hardware = visually identical output).

### Alternatives Considered
- Bitwise reproducibility via CPU-only + single thread: impractical for Standard/High presets.

---

## 4. CPU-Only vs GPU-Accelerated Modes

### Decision
Use `forceCpuExtraction=True` for FeatureExtraction on CPU-only machines. DepthMapEstimation falls back to CPU with reduced parameters (`sgmScale=4`, `sgmMaxTCams=2-4`). All other stages are CPU-native.

### Rationale
GPU usage is concentrated in two stages:

| Stage | GPU Usage | CPU Fallback |
|-------|-----------|-------------|
| FeatureExtraction | PopSIFT (CUDA) | `forceCpuExtraction=True` uses VLFeat CPU SIFT |
| DepthMapEstimation | CUDA required by default | Reduce scale/cams; 10-30x slower |
| All other stages | CPU only | N/A |

GPU detection strategy:
```python
subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], ...)
```

AliceVision binaries require CUDA 11.x/12.x with compute capability 3.5+ (Maxwell or newer).

### Alternatives Considered
- COLMAP for CPU-only dense reconstruction: also requires CUDA for `patch_match_stereo`.
- Hybrid: SfM on CPU, GPU depth maps only when GPU detected, sparse mesh from point cloud if no GPU.

---

## 5. Facial Landmark Detection

### Decision
**MediaPipe Face Mesh** (primary) with **dlib 68-point** as fallback. MediaPipe's iris refinement model (`refine_landmarks=True`) provides 478 landmarks including direct iris center placement.

### Rationale

| Library | Landmarks | Speed (CPU) | Model Size | License |
|---------|-----------|-------------|------------|---------|
| MediaPipe Face Mesh | 468 (478 with iris) | ~10-15ms | ~2 MB (bundled) | Apache 2.0 |
| dlib | 68 | ~30-50ms | ~100 MB (.dat file) | Boost |
| face-alignment | 68 | ~50-80ms | ~700 MB (needs PyTorch) | BSD-3 |

MediaPipe provides 3D coordinates for all landmarks, detects iris centers directly (landmarks 468/473), and is fully offline (TFLite models bundled in pip package).

**Key landmark indices for measurements:**
- IPD (iris centers): 468, 473
- Inner canthal distance: 133, 362
- Nose width: 129, 358
- Mouth width: 61, 291

dlib fallback for edge cases (extreme angles, poor lighting) uses its battle-tested HOG+SVM face detector.

### Alternatives Considered
| Alternative | Verdict |
|-------------|---------|
| face-alignment | Excellent accuracy but adds ~700 MB PyTorch dependency |
| InsightFace | Optimized for recognition, not measurement |
| OpenCV DNN face detector | Only 5 landmarks, insufficient for calibration |

---

## 6. Scale Calibration Accuracy

### Decision
Use interpupillary distance (IPD = 63.0 mm population average) as primary scale reference. Fallback chain: IPD -> inner canthal distance -> mouth width -> nose width. **Manual override is essential** for sub-millimeter accuracy.

### Rationale
Population-average measurements (from Dodgson 2004, Farkas 1994, ANSUR II):

| Measurement | Mean (mm) | Std Dev (mm) | CV (%) |
|-------------|-----------|-------------|--------|
| IPD | 63.0 | 3.5 | 5.6% |
| Inner canthal distance | 33.0 | 2.5 | 7.6% |
| Mouth width | 51.5 | 3.5 | 6.8% |
| Nose width | 35.0 | 3.5 | 10.0% |

**Accuracy analysis for SC-002 (0.5 mm target):**
- Landmark localization error: ~1.4 mm on IPD -> ~2.2% scale error
- Population-average assumption (1 sigma): ~3.5 mm on IPD -> ~5.6% scale error
- Combined on a 150 mm mesh: ~9 mm positional error

**Conclusion**: The 0.5 mm target in SC-002 is achievable for **relative surface accuracy** (photogrammetry self-consistency) but NOT for absolute scale with population averages alone. With user-measured IPD, absolute scale error reduces to ~2% (~3 mm on full face width). A calibration target in the photo set could achieve sub-millimeter absolute scale.

**Recommendation**: Interpret SC-002 as relative accuracy (mesh self-consistency). Document absolute scale limitations. The manual override (FR-004) is the path to high absolute accuracy.

### Alternatives Considered
- Multi-measurement weighted averaging: reduces error ~30% vs single measurement but still cannot reach 0.5 mm absolute.

---

## 7. Head Covering Detection

### Decision
Use **landmark visibility scoring and face mesh boundary analysis** rather than explicit head covering classification. Detect which regions have low landmark confidence, report coverage extent, use neutral language.

### Rationale
Instead of classifying garment types (ethically sensitive, technically brittle), the system is agnostic to the cause of occlusion:

1. MediaPipe landmarks have visibility/presence scores per landmark.
2. Group landmarks into regions: forehead, left ear, right ear, jawline, cheeks.
3. Regions with low average visibility -> marked as "limited visibility."
4. Report to user: "Face detected. Some regions have limited visibility -- reconstruction will cover the visible face area."

**Rules:**
- Do NOT classify or label the type of head covering.
- Do NOT require users to declare they are wearing a head covering.
- Use neutral language: "visible area" vs. "covered area."
- Treat all causes of occlusion identically (hijab, hat, turban, alopecia, shaved head).

### Alternatives Considered
- Semantic segmentation (DeepLabV3): ethically questionable and technically unnecessary.
- Hair detection models: irrelevant -- system should not care about the cause of absence.

---

## 8. Video Frame Extraction and Selection

### Decision
**OpenCV `cv2.VideoCapture`** with a two-pass approach: fast pre-scan at 5 fps equivalent, then quality-based selection with angular diversity enforcement. Target 30-60 frames.

### Rationale

**Pass 1 -- Candidate Extraction:**
- Sample every 200ms (5 fps equivalent) from the video.
- For each candidate: detect face, compute quality score.
- Reject: no face detected, sharpness below threshold.
- Result: ~100-120 viable candidates from a 30-second video.

**Pass 2 -- Diversity-Aware Selection:**
- Compute head pose (yaw, pitch) via MediaPipe landmarks + `cv2.solvePnP`.
- Bin by 15-degree yaw sectors.
- Select top-K highest quality frames per bin (K=3).
- Validate minimum 120-degree angular coverage.

**Quality metrics (composite score):**
- Sharpness (Laplacian variance): 50% weight
- Face detection confidence: 20% weight
- Brightness uniformity: 15% weight
- Face size ratio: 15% weight

Sharpness threshold: ~100 (Laplacian variance on 256x256 ROI).

**Performance**: Candidate extraction + quality assessment for a 30-second 1080p video takes ~1-2 seconds.

### Alternatives Considered
| Alternative | Verdict |
|-------------|---------|
| Fixed-interval sampling | Wastes quality signal; can't handle variable rotation speed |
| FFmpeg subprocess | Faster decode but harder to integrate with quality assessment |
| PyAV | Strong alternative for 4K video but adds a dependency |
| Optical flow-based | Geometrically principled but slower than head-pose binning |

---

## 9. AI Mesh Enhancement Models

### Decision
**Two-stage approach**: (A) DECA/HRN for geometric detail displacement maps, (B) GFPGAN/Real-ESRGAN for texture super-resolution. **Texture enhancement is the primary value-add** (zero geometric risk). Geometric enhancement is clamped to 0.01 mm tolerance.

### Rationale

**Recommended models:**

| Model | Task | Weights | VRAM (Inference) | License |
|-------|------|---------|-----------------|---------|
| DECA | Face detail displacement | ~150 MB | ~2 GB | Non-commercial (FLAME) |
| HRN | High-res face recon | ~300 MB | ~3 GB | Apache 2.0 |
| GFPGAN | Face texture enhancement | ~350 MB | ~1.5 GB | Apache 2.0 |
| Real-ESRGAN | General texture upscale | ~65 MB | ~1 GB | BSD-3 |

**Inference framework**: PyTorch (CUDA) primary, ONNX Runtime (CUDA EP) for deployment optimization.

**Critical: 0.01 mm tolerance architecture:**
- Texture-only enhancement has zero geometric impact (safest path to visual improvement).
- Geometric enhancement requires per-vertex displacement clamping:
  - Compute displacement vector for each vertex.
  - If `||displacement|| > 0.01 mm`, scale to exactly 0.01 mm.
  - This means AI-suggested wrinkle depths (~0.05-0.5 mm) are reduced to 0.01 mm.
- At 0.01 mm, geometric detail is sub-visual. **The practical value of AI geometric enhancement is limited by the constitution's tolerance.**
- **Default AI enhancement should be texture-only.** Geometric enhancement is opt-in.

**Copy-on-write architecture**: All AI operations on a deep copy; authoritative mesh untouched. Deviation report (max, mean, p95, clamped count) stored alongside enhanced mesh.

**End-to-end AI timing** (30-50s on GTX 1060, 15-25s on RTX 3060):

| Step | Operation | Time |
|------|-----------|------|
| 1 | Model loading (cached) | 3-8s |
| 2 | Face landmark detection | <1s |
| 3 | FLAME fitting | 3-8s |
| 4 | Geometric displacement | 2-10s |
| 5 | Displacement clamping | <1s |
| 6 | Hole filling | 2-8s |
| 7 | Texture enhancement (GFPGAN) | 2-8s |
| 8 | UV re-projection | 1-3s |

### Alternatives Considered
| Approach | Verdict |
|----------|---------|
| NeRF/NeuS2/Instant-NGP | Replaces AliceVision entirely; not an enhancement step |
| Diffusion-based (DreamCraft3D, Magic3D) | Too generative; uncontrollable for dimensional accuracy |
| CodeFormer | Good face restoration but non-commercial license |

---

## 10. AI Hole Filling / Mesh Completion

### Decision
**Hybrid approach**: (A) Classical Poisson/advancing-front for small holes (<5 mm), (B) 3DMM-guided completion (FLAME/BFM fitting) for larger anatomical regions.

### Rationale

**Small holes**: Trimesh `fill_holes()` or Open3D Poisson reconstruction. Deterministic, preserves existing geometry exactly, zero AI overhead.

**Large holes** (missing ear area, under-chin, nose tip): Fit FLAME model to existing mesh + input photos, extract FLAME surface in the hole region, Laplacian-blend at boundary.

**Pipeline:**
1. Detect holes via boundary-edge detection (Open3D/Trimesh).
2. Classify by size: small (<5 mm diameter) vs. large.
3. Small holes: advancing-front fill.
4. Large holes: FLAME model completion + Laplacian boundary blending.
5. Mark all new vertices with `is_synthesized = True` metadata flag.
6. Original vertices remain fixed (0.00 mm displacement).

### Alternatives Considered
| Approach | Verdict |
|----------|---------|
| IF-Nets / ShapeFormer | General shape completion; prefer face-specific 3DMM priors |
| Symmetry-based (mirror) | Good for unilateral occlusion; fails for bilateral |
| Diffusion-based completion | Unpredictable output; unsuitable for dimensional precision |

---

## 11. 3D Viewer Integration (PySide6)

### Decision
**VTK via PyVista + pyvistaqt** for the 3D viewer. NOT Open3D viewer, NOT Qt3D.

### Rationale

**Open3D viewer** (`o3d.visualization.Visualizer`): Runs its own GLFW window. Cannot be embedded as a QWidget in PySide6. The experimental `WebVisualizer` adds a web stack dependency. **Rejected for viewer; use Open3D only for geometry processing.**

**Qt3D**: In maintenance mode since Qt 6.0 (no new features). Struggles with 2M-triangle meshes. Python bindings are thin. **Rejected.**

**VTK/PyVista**: Industry standard for scientific/medical visualization.
- `pyvistaqt.QtInteractor` is a native QWidget that hosts a VTK render window.
- Handles 2M+ triangles at 60 fps with textures.
- Set `os.environ["QT_API"] = "pyside6"` before import.
- Built-in trackball camera (rotate, zoom, pan).
- Side-by-side comparison via `QtInteractor(shape=(1, 2))` + `link_views()`.

**Texture rendering pipeline**: Load OBJ via Trimesh -> convert to PyVista `PolyData` -> set `active_texture_coordinates` from UV data -> create `pv.Texture` from image -> `plotter.add_mesh(mesh, texture=tex)`.

**Performance**: 2M-triangle mesh with 4096x4096 texture: ~150-200 MB GPU memory, initial upload ~50-200ms, then 60 fps. Two meshes in comparison view: ~400-500 MB GPU memory total.

### Dependencies
```
PySide6>=6.5
vtk>=9.2
pyvista>=0.42
pyvistaqt>=0.11
```

### Alternatives Considered
| Alternative | Verdict |
|-------------|---------|
| Open3D Visualizer | Cannot embed in PySide6 |
| Qt3D | Maintenance mode; poor performance at 2M triangles |
| Custom QOpenGLWidget | Enormous effort; reinventing VTK |
| Three.js in QWebEngineView | Web stack overhead; JS/Python bridge complexity |
| Raw VTK (no PyVista) | Viable but 3-5x more boilerplate; reserve for edge cases |

---

## 12. Project File Format and Result Retention

### Decision
**JSON manifest + directory-based file structure**. Inputs referenced by path (not copied). Results stored as files. Two-result retention via crash-safe rotation with staging directory.

### Rationale

**Project structure:**
```
project_dir/
  project.json          # Manifest: metadata, parameters, input refs, result refs
  results/
    current/
      mesh.obj
      mesh.mtl
      texture.png
      metadata.json
    previous/
      mesh.obj
      mesh.mtl
      texture.png
      metadata.json
```

**Why JSON + directory (not SQLite, not ZIP):**
- Mesh files are 50-200+ MB binary files that must live on disk as files.
- JSON manifest is human-readable, debuggable, trivially extensible.
- Referencing inputs by path avoids duplicating gigabytes of photos.
- SQLite: overkill for 2 results + flat parameters. Mesh BLOBs make DB huge.
- ZIP: too slow for 200 MB+ meshes; prevents in-place rendering.

**Crash-safe result rotation (FR-021):**
1. New results written to `results/_in_progress/` (staging).
2. On successful completion: `previous/` -> `_deleting/`, `current/` -> `previous/`, `_in_progress/` -> `current/`.
3. Delete `_deleting/` contents.
4. JSON manifest updated via atomic write-to-temp-then-`os.replace`.
5. On startup: clean up `_deleting/` and `_in_progress/` if present.

All renames are atomic on NTFS.

### Alternatives Considered
| Alternative | Verdict |
|-------------|---------|
| SQLite | Overkill; mesh BLOBs make DB huge and slow |
| ZIP archive | Too slow to re-zip 200 MB+ meshes; blocks in-place rendering |
| Copy inputs into project | Wastes gigabytes of storage; images can be 5-10 GB total |

---

## 13. Output Formats and Export

### Decision
Meshroom natively produces OBJ (with MTL + texture PNG). For STL and PLY exports (FR-008), post-process with Trimesh/Open3D.

### Rationale

**Native Meshroom output**: `texturedMesh.obj` + `texturedMesh.mtl` + `texture_*.png`.

**Export pipeline:**
- **OBJ**: Native. Preserves geometry + UV + texture.
- **PLY**: Use Trimesh or Open3D conversion. Can include vertex colors.
- **STL**: Use Trimesh `mesh.export("output.stl")`. STL has no texture/UV support (geometry only).

Texturing node parameters: `--outputMeshFileType "obj"`, `--outputTextureFileType "png"`.

### Alternatives Considered
- `assimp` for broader format support (GLTF, FBX, DAE): future enhancement.

---

## 14. System Resource Requirements

### Decision
Plan for 8-16 GB RAM minimum, 10-50 GB temporary disk, 50-500 MB final output depending on preset.

### Rationale

**Memory (RAM) for 30 images:**

| Preset | RAM Required |
|--------|-------------|
| Draft | 4-6 GB |
| Standard | 8-12 GB |
| High | 12-16 GB |

**GPU VRAM** (for DepthMapEstimation): Minimum 4 GB (downscale>=2), recommended 8 GB.

**Temporary disk for 30 images:**

| Preset | Temp Disk |
|--------|-----------|
| Draft | 2-5 GB |
| Standard | 5-15 GB |
| High | 15-30 GB |

**Final output sizes:**

| Preset | Vertices | Texture | Total |
|--------|----------|---------|-------|
| Draft | 50K-200K | 4096x4096 (~20 MB) | 30-80 MB |
| Standard | 500K-2M | 8192x8192 (~80 MB) | 100-250 MB |
| High | 2M-10M | 16384x16384 (~300 MB) | 300-800 MB |

**Recommended system requirements:**
- Minimum (CPU-only, Draft): 8 GB RAM, 20 GB free disk, quad-core CPU
- Recommended (GPU, Standard): 16 GB RAM, 50 GB free disk, NVIDIA GPU 6+ GB VRAM
- Ideal (GPU, High): 32 GB RAM, 100 GB free disk, NVIDIA GPU 8+ GB VRAM, NVMe SSD

**AI component bundle:**
- PyTorch + CUDA: ~2.5 GB
- Model weights (DECA + GFPGAN + FLAME + MediaPipe): ~520 MB
- Total AI: ~3.0 GB (or ~1.0 GB with ONNX Runtime instead of PyTorch)

---

## Full Dependency List

```
# Core GUI
PySide6>=6.5

# 3D Visualization
vtk>=9.2
pyvista>=0.42
pyvistaqt>=0.11

# 3D Processing
trimesh>=4.0
open3d>=0.17          # geometry processing only, NOT visualization

# Landmark Detection
mediapipe>=0.10
dlib>=19.24           # fallback

# Video Processing
opencv-python>=4.8

# AI Enhancement (GPU-only)
torch>=2.0            # or onnxruntime-gpu>=1.16
# Model weights bundled separately

# Data & Utilities
pydantic>=2.0
numpy>=1.24
Pillow>=10.0
```

---

## Open Questions / Design Notes

1. **FLAME license**: Non-commercial. If the app is commercial, use BFM (Basel Face Model) instead, or license FLAME separately.
2. **SC-002 interpretation**: Recommend clarifying as relative surface accuracy (0.5 mm mesh self-consistency), not absolute scale accuracy.
3. **GPU reproducibility**: Document that GPU depth estimation may produce slightly different results across GPU architectures. Pin to CPU for strict reproducibility mode.
4. **0.01 mm geometric tolerance vs. visual impact**: At 0.01 mm max displacement, AI geometric detail is sub-visual. Consider offering a user-configurable tolerance (0.01-0.1 mm) with clear warnings. Default to 0.01 mm per constitution.
