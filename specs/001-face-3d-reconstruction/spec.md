# Feature Specification: Face 3D Reconstruction from Photogrammetry

**Feature Branch**: `001-face-3d-reconstruction`
**Created**: 2026-02-17
**Status**: Draft
**Input**: User description: "The app should accept photogrammetry data as input (images or video of a face). There will be 2 datasets of the same face: one during rest (resting position) and one with lip retracted. The app should analyze the data with AliceVision to produce accurate, detailed 3D models of the face - one retracted and one resting, or one of them according to the data input provided."

## Clarifications

### Session 2026-02-17

- Q: How should the system establish real-world scale for dimensional accuracy? → A: Automatic detection of anatomical landmarks with population-average measurements applied for scaling.
- Q: Should the system use patient identifiers in session/file naming? → A: No patient identifiers — system uses auto-generated anonymous session IDs (timestamp or sequential).
- Q: Should AliceVision be bundled or installed separately? → A: App bundles AliceVision binaries in the installer/archive.
- Q: Should the system handle subjects wearing head coverings? → A: System reconstructs the visible face region only; head coverings are acceptable and do not trigger validation warnings.
- Q: Are completed models persisted or ephemeral? → A: Completed models persist in a project directory; only temporary pipeline artifacts are deleted on session end.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Single Dataset 3D Reconstruction (Priority: P1)

A practitioner has captured a set of photographs (or a video) of a patient's face in one position (either resting or lip-retracted). They open the application, select a folder of images or a video file, label the dataset as "Resting" or "Lip Retracted", and start processing. The system runs the AliceVision photogrammetry pipeline, produces a detailed 3D mesh of the face, and automatically scales it to real-world dimensions using detected anatomical landmarks. The practitioner previews the result in an interactive 3D viewer and exports the model.

**Why this priority**: This is the core value proposition — converting raw photogrammetry captures into a usable, dimensionally accurate 3D face model. Without this, the application has no function.

**Independent Test**: Can be fully tested by importing a folder of face photographs, running the pipeline, and verifying a textured, real-world-scaled 3D mesh is produced and viewable.

**Acceptance Scenarios**:

1. **Given** a folder containing 20+ overlapping face photographs, **When** the user imports the folder and starts processing, **Then** the system produces a textured 3D mesh within the viewer.
2. **Given** a video file of a face recorded from multiple angles, **When** the user imports the video, **Then** the system extracts frames and processes them through the same pipeline to produce a 3D mesh.
3. **Given** processing completes successfully, **When** the user views the result, **Then** the 3D model is displayed in an interactive viewer with rotation, zoom, and pan controls.
4. **Given** a completed 3D model, **When** the user exports it, **Then** the system saves the mesh in a standard 3D format (OBJ with texture) to a user-chosen location.
5. **Given** a completed reconstruction, **When** the system applies anatomical landmark scaling, **Then** the output mesh dimensions correspond to real-world measurements based on population-average landmark distances.

---

### User Story 2 - Dual Dataset Reconstruction (Priority: P1)

A practitioner has captured two separate sets of photographs (or videos) of the same patient's face — one at rest and one with lips retracted. They open the application, import both datasets, label each one ("Resting" and "Lip Retracted"), and start processing. The system reconstructs both 3D models independently using AliceVision, scales each to real-world dimensions, and persists both in the project directory. Both models are available for preview and export.

**Why this priority**: The dual-dataset workflow is the primary intended use case. Producing both resting and retracted models enables clinical comparison.

**Independent Test**: Can be tested by importing two labeled folders of face photos, processing both, and verifying two separate 3D meshes are produced and persisted.

**Acceptance Scenarios**:

1. **Given** two folders of face photographs labeled "Resting" and "Lip Retracted", **When** the user imports both datasets and starts processing, **Then** the system produces two separate textured 3D meshes.
2. **Given** both models are reconstructed, **When** the user switches between them in the viewer, **Then** each model is displayed independently with its label.
3. **Given** both models are complete, **When** the user exports, **Then** each model is saved as a separate file with clear naming indicating the dataset label and the anonymous session ID.

---

### User Story 3 - Data Import and Validation (Priority: P2)

A practitioner selects input data (image folder or video file). The system validates the input — checking that images are in supported formats, there are enough images for reconstruction, and images are of sufficient quality (not blurry, not overexposed). Subjects wearing head coverings (hijab, hat, surgical cap) are accepted; the system reconstructs the visible face region. If validation fails, the system reports specific issues so the practitioner can re-capture.

**Why this priority**: Input validation prevents wasted processing time on data that cannot produce a good result, but the core pipeline must work first.

**Independent Test**: Can be tested by importing various data sets (valid, too few images, wrong format, blurry images, subject with head covering) and verifying appropriate feedback.

**Acceptance Scenarios**:

1. **Given** a folder with fewer than the minimum required images, **When** the user imports it, **Then** the system displays a clear message stating how many more images are needed.
2. **Given** a folder containing unsupported file formats mixed with valid images, **When** the user imports it, **Then** the system identifies and lists the unsupported files while proceeding with valid ones.
3. **Given** a video file in a supported format, **When** the user imports it, **Then** the system confirms the video is usable and shows the estimated frame count that will be extracted.
4. **Given** images of a subject wearing a head covering, **When** the user imports them, **Then** the system accepts the input without warnings and proceeds to reconstruct the visible face region.

---

### User Story 4 - Processing Progress and Pipeline Control (Priority: P2)

While the AliceVision pipeline is running, the practitioner sees a progress indicator showing which stage is active (feature extraction, matching, structure-from-motion, meshing, texturing, landmark scaling), estimated time remaining, and the ability to cancel. If processing fails at any stage, the system reports which stage failed and why.

**Why this priority**: Long-running photogrammetry pipelines need user feedback, but the pipeline itself must function first.

**Independent Test**: Can be tested by starting a reconstruction and verifying progress updates appear, then cancelling mid-process and verifying the system stops cleanly.

**Acceptance Scenarios**:

1. **Given** a reconstruction is in progress, **When** the user views the application, **Then** a progress bar shows the current pipeline stage and estimated completion time.
2. **Given** a reconstruction is in progress, **When** the user clicks "Cancel", **Then** the system stops processing, cleans up temporary files, and returns to the import screen.
3. **Given** the pipeline fails at a specific stage, **When** the failure occurs, **Then** the system displays the stage name, error description, and suggests corrective action (e.g., "Not enough feature matches — try capturing more overlapping photos").

---

### User Story 5 - Pipeline Parameter Configuration (Priority: P3)

An advanced practitioner wants to adjust reconstruction parameters (e.g., mesh density, texture resolution, number of frames to extract from video). The system provides a settings panel with sensible defaults and descriptions for each parameter. Modified parameters are stored alongside the output for reproducibility.

**Why this priority**: Most users will rely on defaults; advanced tuning is a secondary concern after the core pipeline and feedback work reliably.

**Independent Test**: Can be tested by changing a parameter (e.g., texture resolution), running reconstruction, and verifying the output reflects the changed setting and the parameter file is saved.

**Acceptance Scenarios**:

1. **Given** the settings panel is open, **When** the user views available parameters, **Then** each parameter shows its current value, default value, and a brief description.
2. **Given** the user modifies a parameter, **When** reconstruction completes, **Then** a parameter file is saved alongside the output recording all settings used.
3. **Given** the user has not changed any settings, **When** reconstruction runs, **Then** sensible defaults produce a good-quality result without manual tuning.

---

### Edge Cases

- What happens when the user provides a video with constant camera angle (no movement around the face)?
  - System detects insufficient viewpoint variation and warns the user before processing.
- What happens when the face is partially occluded in some images (e.g., hands, hair)?
  - System proceeds with available data; occluded regions may have gaps in the final mesh.
- What happens when the subject wears a head covering (hijab, hat, surgical cap)?
  - System reconstructs the visible face region only; no warnings are triggered for covered non-face areas.
- What happens when the user provides images of two different people across datasets?
  - System processes each dataset independently; no cross-dataset validation is performed (each dataset is self-contained).
- What happens when disk space is insufficient for temporary processing files?
  - System checks available disk space before starting and warns the user if space may be insufficient.
- What happens when the user provides extremely large datasets (hundreds of high-resolution images)?
  - System warns about expected processing time and memory usage before starting.
- What happens when the video file is corrupted or unreadable?
  - System reports the file cannot be read and suggests re-importing.
- What happens when the system cannot detect enough anatomical landmarks for scaling?
  - System warns the user that automatic scaling could not be performed and exports the mesh in relative (unscaled) units.
- What happens when the user reopens the application after a previous session?
  - Previously completed models are available in the project directory for viewing and export.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept image folders as input, supporting JPEG, PNG, and TIFF formats.
- **FR-002**: System MUST accept video files as input, supporting MP4, AVI, MOV, and MKV formats.
- **FR-003**: System MUST extract individual frames from video input for use in the photogrammetry pipeline.
- **FR-004**: System MUST allow the user to label each dataset as either "Resting" or "Lip Retracted".
- **FR-005**: System MUST process one or two datasets per session — a single dataset alone or both datasets together.
- **FR-006**: System MUST run the AliceVision photogrammetry pipeline (feature extraction, image matching, structure-from-motion, multi-view stereo, meshing, texturing) on each dataset.
- **FR-007**: System MUST produce a textured 3D mesh output for each processed dataset.
- **FR-008**: System MUST preserve dimensional accuracy of the reconstructed mesh to within 0.01 mm precision per pipeline stage.
- **FR-009**: System MUST automatically detect anatomical landmarks on the reconstructed face and apply population-average measurements to establish real-world scale.
- **FR-010**: System MUST display an interactive 3D preview of completed models with rotation, zoom, and pan.
- **FR-011**: System MUST allow the user to export the 3D model in OBJ format with associated texture files.
- **FR-012**: System MUST validate input data before processing — checking file formats, minimum image count, and basic quality indicators.
- **FR-013**: System MUST accept input images of subjects wearing head coverings without triggering validation warnings; reconstruction targets the visible face region only.
- **FR-014**: System MUST display processing progress including current pipeline stage and estimated time remaining.
- **FR-015**: System MUST allow the user to cancel processing at any stage, cleaning up temporary files on cancellation.
- **FR-016**: System MUST report clear error messages when processing fails, identifying the failed stage and suggesting corrective actions.
- **FR-017**: System MUST save all pipeline parameters alongside the output for reproducibility.
- **FR-018**: System MUST operate fully offline with no network calls.
- **FR-019**: System MUST automatically delete temporary processing artifacts when the session ends, while persisting completed models in a project directory.
- **FR-020**: System MUST produce deterministic output — same inputs and parameters yield identical results.
- **FR-021**: System MUST identify each session and output file using auto-generated anonymous IDs (timestamp or sequential) with no patient-identifiable information in file names.
- **FR-022**: System MUST bundle AliceVision binaries within the application installer or archive.
- **FR-023**: System MUST allow users to browse and reopen previously completed reconstructions from the project directory.

### Key Entities

- **Dataset**: A collection of input data (image folder or video file) representing one capture session of a face. Has a label ("Resting" or "Lip Retracted"), an input path, and a processing status.
- **Reconstruction Session**: A processing run containing one or two datasets. Identified by an auto-generated anonymous ID (timestamp or sequential). Tracks overall progress, pipeline parameters used, and output paths. Persists in the project directory after completion.
- **3D Model**: The output artifact — a textured mesh produced from a single dataset. Includes the mesh geometry, texture maps, the parameter file used to create it, and real-world scale metadata from anatomical landmark detection.
- **Pipeline Parameters**: Configuration values controlling the reconstruction (mesh density, texture resolution, video frame extraction rate, etc.). Each parameter has a name, default value, current value, and description.
- **Project Directory**: A persistent local directory where completed reconstruction sessions and their output models are stored. Survives application restarts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can go from importing raw photographs to viewing a 3D face model in under 5 clicks/interactions (excluding processing wait time).
- **SC-002**: The reconstructed 3D mesh is dimensionally faithful to the physical subject, with precision bounded to 0.01 mm per pipeline stage, using anatomical-landmark-based scaling.
- **SC-003**: Processing a typical dataset of 30 face photographs completes all pipeline stages without manual intervention.
- **SC-004**: Users can distinguish facial features (nose bridge, lip contour, philtrum) on the reconstructed model at the same level of detail visible in the input photographs.
- **SC-005**: Given identical input data and parameters, the system produces bit-identical output meshes across multiple runs.
- **SC-006**: 90% of valid input datasets (properly captured with sufficient overlap and coverage) produce a usable 3D model on the first attempt.
- **SC-007**: When processing fails, the error message is specific enough for the user to identify and correct the issue without external support.
- **SC-008**: Both resting and lip-retracted models from the same patient can be exported and opened in standard 3D software without data loss or format errors.
- **SC-009**: No output file names contain patient-identifiable information.

## Assumptions

- The application bundles AliceVision/Meshroom binaries; no separate installation required.
- Input photographs are captured with sufficient overlap (60-80% between adjacent views) and coverage (front, sides, above, below) following standard photogrammetry best practices.
- The face remains still during each capture session (resting stays resting, retracted stays retracted).
- The system runs on Windows 10+ (x64) with sufficient RAM and disk space for photogrammetry processing.
- A minimum of approximately 20 images per dataset is required for reliable reconstruction.
- Video input assumes the camera moves around the stationary subject, providing multiple viewpoints.
- Anatomical landmark detection uses established facial landmarks (e.g., inter-pupil distance, nose width) with population-average values for scaling. Accuracy depends on landmark detectability in the reconstruction.
- Subjects may wear head coverings; the system reconstructs only the visible face region.
