# Data Model: Face 3D Reconstruction from Photogrammetry

**Branch**: `001-face-3d-reconstruction` | **Date**: 2026-02-17
**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Entities

### 1. Project

The top-level container for a reconstruction session.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | str (UUID4) | Yes | Unique project identifier |
| name | str | Yes | User-facing display name |
| version | str | Yes | Project schema version (e.g. "1.0") |
| created_at | datetime | Yes | ISO 8601 creation timestamp |
| modified_at | datetime | Yes | ISO 8601 last-modified timestamp |
| project_dir | Path | Yes | Absolute path to project directory |
| input_set | InputSet | Yes | Input images/video reference |
| scale_calibration | ScaleCalibration | No | Scale calibration data (set after first reconstruction) |
| current_result | ReconstructionResult | No | Most recent reconstruction result |
| previous_result | ReconstructionResult | No | Second-most-recent result (for comparison) |

**Validation rules:**
- `name` must be non-empty, max 255 characters.
- `project_dir` must be an existing writable directory.
- At most 2 results retained at any time (FR-021).

**State transitions:**
```
CREATED --> INPUT_SET --> CALIBRATED --> HAS_RESULT --> HAS_COMPARISON
   |           |             |              |               |
   |           |             |              +-- re-process--+
   |           |             +------ re-process (rotates) --+
   |           +-- add images/video
   +-- create project
```

**Persistence**: Serialized as `project.json` in `project_dir`.

---

### 2. InputSet

A collection of input images or a single video file.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| input_type | enum("photos", "video") | Yes | Input source type |
| image_paths | list[Path] | Conditional | Absolute paths to input images (when type=photos) |
| video_path | Path | Conditional | Absolute path to video file (when type=video) |
| frame_extraction | FrameExtractionResult | No | Result of video frame extraction (set after extraction) |
| image_metadata | list[ImageMetadata] | No | Per-image EXIF and quality data |

**Validation rules:**
- If `input_type == "photos"`: `image_paths` required, min 1 path, each must exist on disk.
- If `input_type == "video"`: `video_path` required, must exist on disk.
- Accepted image formats: JPEG, PNG.
- Accepted video formats: MP4, MOV.

---

### 3. ImageMetadata

Per-image metadata extracted from EXIF and quality analysis.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| path | Path | Yes | Absolute path to image |
| width | int | Yes | Image width in pixels |
| height | int | Yes | Image height in pixels |
| focal_length_mm | float | No | EXIF focal length |
| camera_model | str | No | EXIF camera model string |
| face_detected | bool | Yes | Whether a face was detected |
| sharpness_score | float | No | Laplacian variance sharpness metric |
| head_yaw_deg | float | No | Estimated head yaw angle in degrees |
| head_pitch_deg | float | No | Estimated head pitch angle in degrees |

---

### 4. FrameExtractionResult

Result of extracting key frames from video input.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| total_frames_in_video | int | Yes | Total frame count in source video |
| candidates_evaluated | int | Yes | Number of frames evaluated |
| frames_selected | int | Yes | Number of frames selected for reconstruction |
| frames_rejected | int | Yes | Number of frames rejected (blur, no face, etc.) |
| selected_frame_indices | list[int] | Yes | Frame indices selected from video |
| extracted_image_paths | list[Path] | Yes | Paths to extracted frame images |
| angular_coverage_deg | float | Yes | Total yaw coverage achieved |
| extraction_params | dict | Yes | Parameters used for extraction |

---

### 5. ScaleCalibration

Scale calibration data linking pixel distances to real-world millimeters.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| method | enum("auto_landmark", "manual") | Yes | Calibration method used |
| landmark_type | str | No | Which landmark was used (e.g. "ipd", "nose_width") |
| pixel_distance | float | Yes | Measured distance in pixels |
| real_world_mm | float | Yes | Corresponding real-world distance in mm |
| scale_factor | float | Yes | Computed mm-per-unit scale factor |
| manual_override | bool | Yes | Whether user provided a manual measurement |
| confidence | float | No | Landmark detection confidence (0.0-1.0) |
| fallback_chain | list[str] | No | Which landmarks were attempted before success |

**Validation rules:**
- `scale_factor` must be positive and non-zero.
- `real_world_mm` must be positive.
- If `method == "auto_landmark"`: `landmark_type` required.

---

### 6. PipelineConfig

Configuration for a reconstruction run.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| preset | enum("draft", "standard", "high") | Yes | Quality preset |
| seed | int | Yes | Random seed for reproducibility |
| meshroom_params | dict[str, dict[str, Any]] | Yes | Per-node parameter overrides |
| force_cpu | bool | Yes | Force CPU-only processing |
| gpu_device_id | int | No | GPU device index (when GPU enabled) |
| max_threads | int | No | Max CPU threads (0 = auto) |

**Validation rules:**
- `seed` must be a non-negative integer.
- `meshroom_params` keys must be valid Meshroom node names.

---

### 7. ReconstructionResult

Output of a single reconstruction pipeline run.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | str (UUID4) | Yes | Unique result identifier |
| created_at | datetime | Yes | When reconstruction completed |
| pipeline_config | PipelineConfig | Yes | Full pipeline parameters used |
| mesh_file | Path | Yes | Relative path to output mesh (OBJ) |
| material_file | Path | No | Relative path to MTL file |
| texture_files | list[Path] | No | Relative paths to texture images |
| mesh_stats | MeshStats | Yes | Geometric statistics |
| ai_enhancement | AIEnhancementResult | No | AI enhancement data (if applied) |
| duration_seconds | float | Yes | Total processing time |
| pipeline_stages | list[StageResult] | Yes | Per-stage timing and status |
| result_dir | Path | Yes | Directory containing all result files |

---

### 8. MeshStats

Geometric statistics for a mesh.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| vertex_count | int | Yes | Number of vertices |
| face_count | int | Yes | Number of triangles |
| has_texture | bool | Yes | Whether texture/UV data present |
| has_vertex_colors | bool | Yes | Whether vertex colors present |
| bounding_box_mm | tuple[float, float, float] | Yes | Width, height, depth in mm |
| surface_area_mm2 | float | No | Total surface area in mm^2 |
| watertight | bool | No | Whether mesh is watertight |
| boundary_edges | int | No | Number of boundary (open) edges |

---

### 9. StageResult

Result of a single pipeline stage.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| stage_name | str | Yes | Pipeline stage name |
| status | enum("pending", "running", "completed", "failed", "skipped") | Yes | Stage status |
| started_at | datetime | No | Stage start time |
| completed_at | datetime | No | Stage completion time |
| duration_seconds | float | No | Stage processing time |
| output_path | Path | No | Path to stage output |
| error_message | str | No | Error description if failed |
| progress_pct | float | No | Progress percentage (0-100) |

---

### 10. AIEnhancementResult

Result of AI-based mesh enhancement.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| applied | bool | Yes | Whether enhancement was applied |
| texture_enhanced | bool | Yes | Whether texture was enhanced |
| geometry_enhanced | bool | Yes | Whether geometric detail was added |
| holes_filled | bool | Yes | Whether holes were filled |
| deviation_report | DeviationReport | No | Geometric deviation analysis |
| models_used | list[str] | Yes | Names/versions of AI models used |
| duration_seconds | float | Yes | Enhancement processing time |
| synthesized_vertex_count | int | No | Number of new vertices from hole filling |

---

### 11. DeviationReport

Geometric deviation analysis between base and enhanced mesh.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| max_deviation_mm | float | Yes | Maximum vertex displacement |
| mean_deviation_mm | float | Yes | Mean vertex displacement |
| p95_deviation_mm | float | Yes | 95th percentile displacement |
| vertices_clamped_count | int | Yes | Vertices that hit tolerance limit |
| vertices_clamped_pct | float | Yes | Percentage of vertices clamped |
| tolerance_mm | float | Yes | Configured tolerance (default 0.01) |
| passed | bool | Yes | True if max_deviation <= tolerance |

---

### 12. FaceBoundaryInfo

Information about face mesh boundary and coverage regions.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| total_coverage_deg | float | Yes | Estimated angular coverage |
| regions | dict[str, RegionCoverage] | Yes | Per-region coverage data |

**Region keys**: "forehead", "left_cheek", "right_cheek", "left_ear_region", "right_ear_region", "jawline", "chin", "nose".

---

### 13. RegionCoverage

Coverage information for a single face region.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| visibility_score | float | Yes | Average landmark visibility (0.0-1.0) |
| status | enum("visible", "partial", "absent") | Yes | Coverage status |
| intentionally_absent | bool | Yes | True if marked as covered (head covering) |

---

## Entity Relationships

```
Project (1) -----> (1) InputSet
   |                      |
   |                      +-----> (*) ImageMetadata
   |                      +-----> (0..1) FrameExtractionResult
   |
   +-----> (0..1) ScaleCalibration
   |
   +-----> (0..1) ReconstructionResult [current]
   |            |
   |            +-----> (1) PipelineConfig
   |            +-----> (1) MeshStats
   |            +-----> (*) StageResult
   |            +-----> (0..1) AIEnhancementResult
   |            |            +-----> (0..1) DeviationReport
   |            +-----> (0..1) FaceBoundaryInfo
   |                         +-----> (*) RegionCoverage
   |
   +-----> (0..1) ReconstructionResult [previous]
```

## State Machine: Project Lifecycle

```
       create
         |
         v
    +---------+    import     +------------+    calibrate    +------------+
    | CREATED | -----------> | INPUT_READY | ------------> | CALIBRATED |
    +---------+              +------------+                +------------+
                                                                |
                              +---------- reconstruct ----------+
                              v
                      +---------------+     enhance      +----------+
                      | RECONSTRUCTED | ------------->  | ENHANCED |
                      +---------------+                 +----------+
                              |                               |
                              +--- re-process (any state) ----+
                              |   (rotates current->previous) |
                              v                               v
                      +---------------+                +----------+
                      | RECONSTRUCTED |                | ENHANCED |
                      +---------------+                +----------+
```

## State Machine: Pipeline Stages

```
    IDLE --> FEATURE_EXTRACTION --> IMAGE_MATCHING --> FEATURE_MATCHING
                                                            |
     TEXTURING <-- MESH_FILTERING <-- MESHING <-- DEPTH_FILTERING
         |                                              |
         |                                    DEPTH_ESTIMATION
         v
      COMPLETE --> (optional) AI_ENHANCEMENT --> DONE
```

Each stage transitions: `pending -> running -> completed | failed`.
On failure: pipeline halts, intermediate state saved for resume (FR-013).
