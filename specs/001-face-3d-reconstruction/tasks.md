# Tasks: Face 3D Reconstruction from Photogrammetry

**Input**: Design documents from `/specs/001-face-3d-reconstruction/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in spec. Test tasks omitted.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1–US5)
- Exact file paths included

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, dependencies, and directory structure

- [X] T001 Create project directory structure per plan.md layout (src/, src/models/, src/services/, src/services/pipeline/, src/services/validation/, src/services/scaling/, src/services/project/, src/services/export/, src/ui/, src/lib/, tests/, tests/unit/, tests/integration/, tests/contract/, vendor/)
- [X] T002 Create pyproject.toml with Python 3.10+ target and all dependencies: PySide6>=6.5, pyvista>=0.42, pyvistaqt>=0.11, vtk>=9.2, trimesh>=4.0, open3d>=0.17, mediapipe>=0.10, opencv-python>=4.8, pydantic>=2.0, numpy>=1.24, Pillow>=10.0
- [X] T003 [P] Create src/lib/paths.py with path resolution utilities: get_project_root(), get_vendor_dir(), get_temp_dir(), ensure_dir_exists()
- [X] T004 [P] Create src/lib/gpu_detector.py with detect_gpu() function that runs nvidia-smi and returns GPU info or None
- [X] T005 [P] Create src/lib/hashing.py with hash_file(path) -> str (SHA-256) and hash_directory(dir) -> str for input verification
- [X] T006 [P] Create mypy.ini with strict mode enabled for src/ directory
- [X] T007 Download and place Meshroom prebuilt Windows binaries into vendor/meshroom/ directory structure (bin/ and lib/)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data models and shared services that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [X] T008 Create src/models/dataset.py with Pydantic models: DatasetLabel (enum: "resting", "lip_retracted"), InputSet (input_type, image_paths, video_path, image_metadata), ImageMetadata (path, width, height, focal_length_mm, camera_model, face_detected, sharpness_score, head_yaw_deg, head_pitch_deg)
- [X] T009 [P] Create src/models/pipeline_config.py with Pydantic models: QualityPreset (enum: draft, standard, high), PipelineConfig (preset, seed, meshroom_params, force_cpu, gpu_device_id, max_threads)
- [X] T010 [P] Create src/models/session.py with Pydantic models: StageResult (stage_name, status enum, started_at, completed_at, duration_seconds, output_path, error_message, progress_pct), ReconstructionSession (id, created_at, datasets list, pipeline_config, stages, output_dir)
- [X] T011 [P] Create src/models/mesh_stats.py with Pydantic models: MeshStats (vertex_count, face_count, has_texture, bounding_box_mm, surface_area_mm2, watertight, boundary_edges), ScaleCalibration (method enum, landmark_type, pixel_distance, real_world_mm, scale_factor, manual_override, confidence, fallback_chain)
- [X] T012 [P] Create src/models/project.py with Pydantic model: Project (id, name, version, created_at, modified_at, project_dir, datasets, scale_calibration, current_result, previous_result) with JSON serialization/deserialization
- [X] T013 Create src/services/pipeline/presets.py with PRESET_PARAMS dict mapping QualityPreset to meshroom_batch --paramOverrides values (draft/standard/high as defined in research.md section 2)
- [X] T014 Create src/services/project/project_manager.py with ProjectManager class: create_project(name, base_dir) -> Project, load_project(project_dir) -> Project, save_project(project) -> None, list_projects(base_dir) -> list[Project]
- [X] T015 Create src/services/project/session_manager.py with SessionManager class: create_session(project) -> ReconstructionSession, generate_session_id() -> str (timestamp-based, no PII per FR-021), get_session_dir(project, session_id) -> Path, cleanup_temp_files(session) -> None

**Checkpoint**: Foundation ready — all data models defined, project management operational

---

## Phase 3: User Story 1 — Single Dataset 3D Reconstruction (Priority: P1) MVP

**Goal**: Import a folder of face photos or a video, run AliceVision pipeline, scale using anatomical landmarks, view and export textured 3D mesh

**Independent Test**: Import 20+ face photographs → start processing → verify textured OBJ mesh is produced and viewable in 3D viewer → export to user-chosen location

### Implementation for User Story 1

- [X] T016 [US1] Create src/services/pipeline/meshroom_wrapper.py with MeshroomWrapper class: find_meshroom_binary() -> Path, build_command(input_dir, output_dir, config) -> list[str], run_pipeline(input_dir, output_dir, config, progress_callback) -> Path using subprocess with meshroom_batch and --paramOverrides from PipelineConfig
- [X] T017 [US1] Create src/services/pipeline/frame_extractor.py with FrameExtractor class: extract_frames(video_path, output_dir, fps=2) -> list[Path] using cv2.VideoCapture, compute_sharpness(frame) -> float via Laplacian variance, select_best_frames(candidates, max_frames=60) -> list[Path]
- [X] T018 [US1] Create src/services/scaling/landmark_detector.py with LandmarkDetector class: detect_landmarks(image_path) -> dict mapping landmark IDs to (x,y,z) using MediaPipe Face Mesh with refine_landmarks=True (478 landmarks including iris centers 468/473)
- [X] T019 [US1] Create src/services/scaling/scale_calculator.py with ScaleCalculator class: compute_scale_factor(landmarks_3d, reference_measurements) -> ScaleCalibration using median of multiple population-average distance ratios (IPD=62.5mm, intercanthal=35.5mm, nose_width=30.0mm, mouth_width=50.0mm, bizygomatic=135.0mm), apply_scale(mesh_path, scale_factor, output_path) -> Path
- [X] T020 [US1] Create src/services/pipeline/orchestrator.py with PipelineOrchestrator class: start_reconstruction(input_set, config, output_dir, progress_callback) -> ReconstructionResult that sequences: (1) frame extraction if video, (2) meshroom_batch pipeline, (3) landmark detection + scaling, (4) save results and parameters JSON alongside output
- [X] T021 [US1] Create src/services/export/mesh_exporter.py with MeshExporter class: export_obj(source_mesh_path, destination_dir, session_id, dataset_label) -> Path that copies OBJ + MTL + texture files with anonymous naming (session_id + label, no PII per FR-021)
- [X] T022 [US1] Create src/ui/main_window.py with MainWindow(QMainWindow) class: central widget layout with import panel (left), 3D viewer (center), and action toolbar; menu bar with File > New Session, File > Export, File > Open Project Directory
- [X] T023 [US1] Create src/ui/import_panel.py with ImportPanel(QWidget) class: "Import Folder" button (QFileDialog.getExistingDirectory), "Import Video" button (QFileDialog.getOpenFileName with mp4/avi/mov/mkv filter), dataset label dropdown ("Resting" / "Lip Retracted"), "Start Processing" button
- [X] T024 [US1] Create src/ui/viewer_3d.py with Viewer3D(QWidget) class wrapping pyvistaqt.QtInteractor: load_mesh(obj_path) -> None (load via trimesh, convert to pyvista PolyData, display with texture), clear() -> None, set_label(text) -> None; set QT_API=pyside6 env var before import
- [X] T025 [US1] Create src/main.py as application entry point: create QApplication, instantiate MainWindow, wire ImportPanel signals to PipelineOrchestrator, wire completion signal to Viewer3D.load_mesh(), show window and exec app loop

**Checkpoint**: Single dataset photo-to-3D pipeline fully functional — user can import photos, process, view, and export

---

## Phase 4: User Story 2 — Dual Dataset Reconstruction (Priority: P1)

**Goal**: Import two datasets (resting + lip-retracted), process both independently, view and export each with labeled filenames

**Independent Test**: Import two labeled folders → process both → verify two separate OBJ meshes produced → switch between them in viewer → export both with dataset label in filename

### Implementation for User Story 2

- [ ] T026 [US2] Update src/ui/import_panel.py to support two dataset slots: "Dataset 1" and "Dataset 2" import areas, each with its own folder/video selector and label dropdown, "Start Processing" triggers sequential processing of both datasets
- [ ] T027 [US2] Update src/services/pipeline/orchestrator.py to accept list of (InputSet, DatasetLabel) pairs and process each independently, returning list[ReconstructionResult]
- [ ] T028 [US2] Update src/ui/viewer_3d.py to support model switching: add dataset_models dict mapping DatasetLabel to mesh data, add switch_model(label) -> None method, display dataset label in viewer overlay text
- [ ] T029 [US2] Update src/ui/main_window.py to add dataset toggle UI: radio buttons or tab bar for "Resting" / "Lip Retracted" model selection, connected to Viewer3D.switch_model()
- [ ] T030 [US2] Update src/services/export/mesh_exporter.py to export both models with clear naming: {session_id}_resting.obj and {session_id}_lip_retracted.obj with corresponding MTL and texture files

**Checkpoint**: Dual-dataset workflow functional — both resting and lip-retracted models produced, viewable, and exportable independently

---

## Phase 5: User Story 3 — Data Import and Validation (Priority: P2)

**Goal**: Validate input data before processing — check formats, image count, quality indicators; accept head coverings without warnings

**Independent Test**: Import datasets with various issues (too few images, wrong format, blurry, head covering) → verify appropriate feedback messages for each case

### Implementation for User Story 3

- [ ] T031 [P] [US3] Create src/services/validation/input_validator.py with InputValidator class: validate_image_folder(folder_path) -> ValidationResult checking: supported formats (JPEG/PNG/TIFF), minimum image count (20), file readability; validate_video_file(video_path) -> ValidationResult checking: supported formats (MP4/AVI/MOV/MKV), file readability, estimated frame count
- [ ] T032 [P] [US3] Create src/services/validation/quality_scorer.py with QualityScorer class: compute_sharpness(image_path) -> float (Laplacian variance), detect_face(image_path) -> bool (MediaPipe face detection), compute_brightness_uniformity(image_path) -> float, score_image(image_path) -> ImageMetadata with all quality metrics populated
- [ ] T033 [US3] Create src/models/validation_result.py with Pydantic models: ValidationIssue (severity enum: error/warning/info, message, affected_files), ValidationResult (is_valid, issues list, valid_image_count, rejected_image_count, unsupported_files list, estimated_frame_count for video)
- [ ] T034 [US3] Update src/ui/import_panel.py to run validation on import, display ValidationResult in a status area: show errors as red messages, warnings as yellow, info as gray; block "Start Processing" button if is_valid is False; show supported/rejected file counts
- [ ] T035 [US3] Update src/services/validation/input_validator.py to handle head coverings: when face detection returns partial landmarks (low visibility in forehead/ear regions), report as info message "Face detected — some regions have limited visibility; reconstruction will cover the visible face area" (neutral language per research.md section 7)

**Checkpoint**: Input validation prevents processing of bad data — clear feedback for format errors, insufficient images, quality issues

---

## Phase 6: User Story 4 — Processing Progress and Pipeline Control (Priority: P2)

**Goal**: Show pipeline stage progress, estimated time, and cancel capability during reconstruction

**Independent Test**: Start reconstruction → verify progress bar updates with stage names → cancel mid-process → verify cleanup and return to import screen

### Implementation for User Story 4

- [ ] T036 [US4] Create src/ui/progress_panel.py with ProgressPanel(QWidget) class: stage progress bar (QProgressBar), current stage label, estimated time remaining label, "Cancel" button; update_stage(stage_result: StageResult) method, set_estimated_time(seconds: float) method
- [ ] T037 [US4] Update src/services/pipeline/orchestrator.py to emit progress signals: define PipelineSignals(QObject) with stage_started(StageResult), stage_completed(StageResult), pipeline_failed(StageResult), pipeline_completed(ReconstructionResult) signals; monitor meshroom_batch subprocess output for stage transitions
- [ ] T038 [US4] Update src/services/pipeline/orchestrator.py to support cancellation: add cancel() method that terminates meshroom_batch subprocess (process.terminate()), cleans up temp directory via session_manager.cleanup_temp_files(), emits pipeline_cancelled signal
- [ ] T039 [US4] Update src/ui/main_window.py to integrate ProgressPanel: show progress panel when processing starts (hide import panel), connect PipelineSignals to ProgressPanel.update_stage(), connect Cancel button to orchestrator.cancel(), on pipeline_completed show Viewer3D, on pipeline_cancelled return to import panel
- [ ] T040 [US4] Update src/services/pipeline/orchestrator.py to generate error messages with corrective suggestions: map known AliceVision error patterns to user-friendly messages (e.g., "Not enough feature matches" → "Try capturing more overlapping photos from different angles")

**Checkpoint**: User sees real-time pipeline progress, can cancel at any stage, and gets actionable error messages on failure

---

## Phase 7: User Story 5 — Pipeline Parameter Configuration (Priority: P3)

**Goal**: Settings panel for reconstruction parameters with sensible defaults, stored alongside output for reproducibility

**Independent Test**: Open settings → change texture resolution → run reconstruction → verify output reflects change and parameters.json saved alongside

### Implementation for User Story 5

- [ ] T041 [P] [US5] Create src/ui/settings_dialog.py with SettingsDialog(QDialog) class: quality preset dropdown (Draft/Standard/High), advanced section with per-parameter controls (mesh density spinbox, texture resolution dropdown, frame extraction FPS slider, force CPU checkbox), each parameter shows current value, default, and tooltip description
- [ ] T042 [US5] Update src/services/pipeline/presets.py to support parameter override merging: get_effective_params(preset, user_overrides) -> dict that starts from preset defaults and applies user customizations
- [ ] T043 [US5] Update src/ui/main_window.py to add Settings button in toolbar, open SettingsDialog before processing, pass resulting PipelineConfig to orchestrator
- [ ] T044 [US5] Update src/services/pipeline/orchestrator.py to save full PipelineConfig as parameters.json alongside output mesh in the session result directory (FR-017), including preset name, all effective parameter values, seed, GPU/CPU mode, and input file hashes

**Checkpoint**: Advanced users can tune parameters; all settings saved for reproducibility alongside every output

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that span multiple user stories

- [ ] T045 [P] Add disk space check in src/services/validation/input_validator.py: estimate required temp space based on image count and preset, warn user if insufficient
- [ ] T046 [P] Add large dataset warning in src/services/validation/input_validator.py: if image count > 100, show estimated processing time and memory usage
- [ ] T047 Create src/ui/project_browser.py with ProjectBrowser(QWidget) class: list previously completed sessions from project directory (FR-023), show session date, dataset labels, and thumbnail; double-click to load model in Viewer3D
- [ ] T048 Update src/ui/main_window.py to integrate ProjectBrowser as a sidebar or separate view accessible from File > Browse Projects
- [ ] T049 Add temp file cleanup on application close in src/main.py: connect QApplication.aboutToQuit to session_manager.cleanup_temp_files() for all active sessions (FR-019)
- [ ] T050 Run mypy --strict on all src/ modules and fix any type errors
- [ ] T051 Verify end-to-end workflow per quickstart.md: new project → import 20+ photos → process with default settings → view 3D model → export OBJ → verify OBJ opens in external 3D software

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 completion — BLOCKS all user stories
- **Phase 3 (US1)**: Depends on Phase 2 — core MVP
- **Phase 4 (US2)**: Depends on Phase 3 (extends US1 components for dual-dataset)
- **Phase 5 (US3)**: Depends on Phase 2 — can run in parallel with Phase 3/4
- **Phase 6 (US4)**: Depends on Phase 3 (extends orchestrator with progress/cancel)
- **Phase 7 (US5)**: Depends on Phase 3 (extends orchestrator and UI with settings)
- **Phase 8 (Polish)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: Foundation only — no other story dependencies
- **US2 (P1)**: Depends on US1 (extends its components for dual-dataset support)
- **US3 (P2)**: Foundation only — can start in parallel with US1
- **US4 (P2)**: Depends on US1 (extends orchestrator with progress signals)
- **US5 (P3)**: Depends on US1 (extends orchestrator and presets with settings UI)

### Within Each User Story

- Models before services (data contracts first)
- Services before UI (business logic first)
- Core pipeline before export/viewing
- Service layer before UI integration

### Parallel Opportunities

- T003, T004, T005, T006 can run in parallel (Phase 1 utilities)
- T008, T009, T010, T011, T012 can run in parallel (Phase 2 models)
- T031, T032 can run in parallel (Phase 5 validators)
- T041 can run in parallel with T042 (Phase 7 settings UI vs service)
- T045, T046 can run in parallel (Phase 8 edge cases)
- US3 (Phase 5) can run in parallel with US1 (Phase 3) once foundation is complete

---

## Parallel Example: User Story 1

```bash
# Phase 2 models (all parallel):
T008: "Create dataset models in src/models/dataset.py"
T009: "Create pipeline config models in src/models/pipeline_config.py"
T010: "Create session models in src/models/session.py"
T011: "Create mesh stats models in src/models/mesh_stats.py"
T012: "Create project model in src/models/project.py"

# Phase 3 US1 services (sequential — each depends on models):
T016: meshroom_wrapper.py (depends on T009 PipelineConfig)
T017: frame_extractor.py (independent)
T018: landmark_detector.py (independent)
T019: scale_calculator.py (depends on T011 ScaleCalibration)
T020: orchestrator.py (depends on T016, T017, T018, T019)
T021: mesh_exporter.py (depends on T010 session, T012 project)

# Phase 3 US1 UI (after services):
T022: main_window.py
T023: import_panel.py
T024: viewer_3d.py (independent from T022/T023)
T025: main.py (depends on all UI + services)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T007)
2. Complete Phase 2: Foundational (T008–T015)
3. Complete Phase 3: User Story 1 (T016–T025)
4. **STOP and VALIDATE**: Import 20+ photos → process → view → export OBJ
5. Demo/deliver MVP

### Incremental Delivery

1. Setup + Foundation → project structure ready
2. Add US1 → photo-to-3D pipeline works (MVP!)
3. Add US2 → dual dataset support (resting + lip-retracted)
4. Add US3 → input validation prevents bad data
5. Add US4 → progress display and cancel support
6. Add US5 → advanced parameter configuration
7. Polish → project browser, cleanup, mypy, end-to-end validation

---

## Notes

- [P] tasks can run in parallel (different files, no dependencies)
- [Story] label maps task to specific user story
- No test tasks generated (not requested in spec)
- All file paths match plan.md project structure
- 51 total tasks across 8 phases
- Session IDs use timestamps — no patient-identifiable information (FR-021)
- Parameters saved as JSON alongside output (FR-017, FR-020)
