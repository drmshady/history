<!--
  === Sync Impact Report ===
  Version change: 1.0.0 → 2.0.0 (MAJOR: platform pivot + principle redefinition)
  Modified principles:
    - "III. Stateless Processing" → "III. Reproducible Pipeline"
      (reframed for desktop context; no backend API)
    - "II. Privacy First" softened: encryption mandate removed per
      user request; data hygiene rules retained
  Added sections: None
  Removed sections: None
  Tech Stack changes:
    - Removed: FastAPI backend, Flutter (Dart) mobile UI
    - Added: PySide6 (Qt 6) Windows desktop GUI, Windows 10+ target
    - Kept: AliceVision/Meshroom, Open3D, Trimesh, Python 3.10+
  Templates checked:
    - .specify/templates/plan-template.md ✅ no updates needed
      (Constitution Check is a generic gate; plan-time fills it)
    - .specify/templates/spec-template.md ✅ no updates needed
      (No constitution-specific references)
    - .specify/templates/tasks-template.md ✅ no updates needed
      (No constitution-specific references)
  Follow-up TODOs: None
-->

# New Scan Constitution

## Core Principles

### I. Accuracy is Paramount

All mesh transformations MUST preserve the 1:1 millimetric scale.
Visuals are secondary to dimensional accuracy.

- Every geometric operation (alignment, trimming, merging) MUST be
  validated against a known reference distance before output.
- Floating-point precision losses MUST be documented and bounded;
  cumulative drift MUST NOT exceed 0.01 mm per pipeline stage.
- Any rendering or decimation step that could alter vertex positions
  MUST operate on a copy; the authoritative mesh remains untouched.
- Face-scan outputs MUST be dimensionally faithful to the physical
  subject; cosmetic smoothing or hole-filling MUST NOT shift vertex
  positions beyond the stated tolerance.

**Rationale**: The output meshes may drive clinical or prosthetic
decisions. A dimensional error is a patient-safety issue.

### II. Privacy First

Patient and subject data (face images, meshes, metadata) MUST be
handled responsibly. No biometric data MUST be shared, uploaded, or
transmitted without explicit user consent.

- The application MUST operate fully offline; no network calls are
  permitted during image processing or mesh generation.
- Temporary processing artifacts (intermediate images, partial meshes)
  MUST be deleted when the processing session ends or the user closes
  the project.
- File names and directory paths MUST NOT contain
  patient-identifiable information (names, IDs) by default; the user
  MAY override this at their own discretion.
- Encryption at rest is NOT currently required but MAY be added in a
  future amendment.

**Rationale**: Face scans are biometric data with legal sensitivity
(GDPR Art. 9, BIPA). Even without encryption, responsible handling
and offline operation reduce exposure surface.

### III. Reproducible Pipeline

Given the same set of input images and processing parameters, the
photogrammetry pipeline MUST produce a bit-identical output mesh.

- All pipeline parameters (feature matching thresholds, meshing
  density, decimation ratio) MUST be stored alongside the output so
  any result can be reproduced.
- Random seeds used by AliceVision or any stochastic algorithm MUST
  be fixed and recorded per run.
- The pipeline MUST NOT depend on external services, network state,
  or machine-specific paths; it MUST run deterministically on any
  Windows 10+ machine with the required dependencies installed.

**Rationale**: Reproducibility is essential for clinical validation,
debugging reconstruction failures, and comparing pipeline upgrades
side by side.

## Tech Stack Constraints

- **Language**: Python 3.10+. All processing modules MUST target
  CPython on Windows x64.
- **Desktop UI**: PySide6 (Qt 6) for the Windows GUI. Native Windows
  widgets MUST be used for file dialogs and system integration.
- **Photogrammetry**: AliceVision (Meshroom) binaries. The pipeline
  MUST call Meshroom CLI; no custom C++ forks unless upstream is
  unresponsive to a filed issue for > 90 days.
- **3D Processing**: Open3D and Trimesh only. No proprietary or
  closed-source geometry libraries are permitted.
- **3D Visualization**: Open3D visualizer or Qt-embedded OpenGL for
  interactive 3D mesh preview within the desktop application.
- **Target Platform**: Windows 10+ (x64). The application MUST be
  distributable as a standalone installer or portable archive.

## Coding Standards

- **Python type safety**: Type hints and Pydantic models are mandatory
  for all data-transfer objects and pipeline configuration schemas.
  `mypy --strict` MUST pass on all modules under `src/`.
- **3D math documentation**: Every function involving 3D math
  (matrices, vectors, quaternions) MUST have a docstring that states:
  (a) the coordinate system convention (e.g., right-handed, Y-up),
  (b) the unit of measurement (mm vs cm vs m), and
  (c) whether the operation is in-place or returns a copy.

## Governance

- This constitution supersedes all other project practices. In case
  of conflict between this document and any other guideline, this
  document prevails.
- **Amendment procedure**: Any team member MAY propose an amendment
  via pull request to this file. The PR MUST include:
  1. The change itself.
  2. A rationale section explaining why the change is needed.
  3. An impact assessment listing affected templates and artifacts.
  Approval requires at least one maintainer review.
- **Versioning policy**: This constitution follows semantic versioning
  (MAJOR.MINOR.PATCH). See the version footer for current version.
  - MAJOR: Principle removal or backward-incompatible redefinition.
  - MINOR: New principle or materially expanded guidance.
  - PATCH: Wording clarifications, typo fixes, non-semantic changes.
- **Compliance review**: All pull requests MUST be checked against the
  Core Principles before merge. The plan template's "Constitution
  Check" gate enforces this during feature planning.

**Version**: 2.0.0 | **Ratified**: 2026-02-17 | **Last Amended**: 2026-02-17
