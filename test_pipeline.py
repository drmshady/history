"""End-to-end pipeline test — runs each stage independently and reports results."""

import json
import logging
import sys
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

IMAGES_DIR = Path("e:/new_scan/images")
OUTPUT_DIR = Path("e:/new_scan/test_output")


def step(name: str) -> None:
    print(f"\n{'='*60}")
    print(f"  STEP: {name}")
    print(f"{'='*60}")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # ── Step 1: Verify images ──────────────────────────────────
    step("1. Load and verify input images")
    from src.models.dataset import InputSet, InputType

    image_extensions = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
    images = sorted(
        p for p in IMAGES_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in image_extensions
    )
    print(f"  Found {len(images)} images in {IMAGES_DIR}")

    input_set = InputSet(input_type=InputType.PHOTOS, image_paths=images)
    print(f"  InputSet created: type={input_set.input_type.value}, count={len(input_set.image_paths)}")
    print("  PASS")

    # ── Step 2: Landmark detection ─────────────────────────────
    step("2. Landmark detection (MediaPipe Face Mesh)")
    from src.services.scaling.landmark_detector import LandmarkDetector, LANDMARK_INDICES

    detector = LandmarkDetector()
    landmarks = {}
    tested = 0
    detected = 0

    for img_path in images[:5]:
        tested += 1
        lm = detector.detect_landmarks(img_path)
        if lm:
            detected += 1
            if not landmarks:
                landmarks = lm
            print(f"  {img_path.name}: {len(lm)} landmarks detected")
        else:
            print(f"  {img_path.name}: NO face detected")

    detector.close()
    print(f"  Tested {tested} images, face detected in {detected}")

    if landmarks:
        named = {}
        for name, idx in LANDMARK_INDICES.items():
            if idx in landmarks:
                named[name] = landmarks[idx]
        print(f"  Named landmarks found: {list(named.keys())}")
        print("  PASS")
    else:
        print("  WARNING: No landmarks detected in any image")

    # ── Step 3: Scale calculation ──────────────────────────────
    step("3. Scale calculation (anatomical landmarks)")
    from src.services.scaling.scale_calculator import ScaleCalculator

    if landmarks:
        calc = ScaleCalculator()
        try:
            calibration = calc.compute_scale_factor(landmarks)
            print(f"  Method: {calibration.method.value}")
            print(f"  Landmark used: {calibration.landmark_type}")
            print(f"  Scale factor: {calibration.scale_factor:.6f}")
            print(f"  Confidence: {calibration.confidence:.2f}")
            if calibration.fallback_chain:
                print(f"  Fallback notes: {calibration.fallback_chain}")
            print("  PASS")
        except Exception as e:
            print(f"  FAIL: {e}")
    else:
        print("  SKIPPED (no landmarks)")

    # ── Step 4: GPU detection ──────────────────────────────────
    step("4. GPU detection")
    from src.lib.gpu_detector import detect_gpu

    gpu = detect_gpu()
    if gpu:
        print(f"  GPU: {gpu.name}")
        print(f"  VRAM: {gpu.memory_total_mb} MB")
        print(f"  Driver: {gpu.driver_version}")
        print("  PASS")
    else:
        print("  No GPU detected (will use CPU mode)")

    # ── Step 5: Pipeline config & presets ──────────────────────
    step("5. Pipeline config & presets")
    from src.models.pipeline_config import PipelineConfig, QualityPreset
    from src.services.pipeline.presets import build_param_overrides

    config = PipelineConfig(preset=QualityPreset.DRAFT)
    overrides = build_param_overrides(config.preset, config.seed)
    print(f"  Preset: {config.preset.value}")
    print(f"  Seed: {config.seed}")
    print(f"  Force CPU: {config.force_cpu}")
    print(f"  Param overrides ({len(overrides)}):")
    for ov in overrides:
        print(f"    {ov}")
    print("  PASS")

    # ── Step 6: Meshroom wrapper ───────────────────────────────
    step("6. Meshroom wrapper (build command)")
    from src.services.pipeline.meshroom_wrapper import MeshroomWrapper

    wrapper = MeshroomWrapper()
    try:
        binary = wrapper.find_meshroom_binary()
        print(f"  Binary: {binary}")
        print(f"  Exists: {binary.exists()}")

        meshroom_output = OUTPUT_DIR / "meshroom_output"
        cmd = wrapper.build_command(IMAGES_DIR, meshroom_output, config)
        print(f"  Command ({len(cmd)} args):")
        print(f"    {' '.join(cmd[:4])}...")
        print("  PASS")
    except FileNotFoundError as e:
        print(f"  FAIL: {e}")

    # ── Step 7: Project & session management ───────────────────
    step("7. Project & session management")
    from src.services.project.project_manager import ProjectManager
    from src.services.project.session_manager import SessionManager

    pm = ProjectManager()
    sm = SessionManager()

    project = pm.create_project("test_pipeline", OUTPUT_DIR / "projects")
    print(f"  Project ID: {project.id[:8]}...")
    print(f"  Project dir: {project.project_dir}")

    session = sm.create_session(project)
    print(f"  Session ID: {session.id}")
    print(f"  Session dir: {session.output_dir}")
    print("  PASS")

    # ── Step 8: File hashing ───────────────────────────────────
    step("8. Input file hashing")
    from src.lib.hashing import hash_file, hash_directory

    first_img = images[0]
    h = hash_file(first_img)
    print(f"  Hash of {first_img.name}: {h[:16]}...")

    dir_hash = hash_directory(IMAGES_DIR)
    print(f"  Directory hash: {dir_hash[:16]}...")
    print("  PASS")

    # ── Step 9: Run Meshroom pipeline (DRAFT) ──────────────────
    step("9. Meshroom reconstruction (DRAFT preset)")
    print(f"  Input: {IMAGES_DIR} ({len(images)} images)")
    print(f"  Output: {meshroom_output}")
    print(f"  Config: {config.preset.value}, seed={config.seed}")
    print("  Starting pipeline... (this may take several minutes)")

    t0 = time.time()
    try:
        mesh_path = wrapper.run_pipeline(
            IMAGES_DIR,
            meshroom_output,
            config,
            progress_callback=lambda stage, pct: print(f"    [{stage}] {pct:.0f}%"),
        )
        elapsed = time.time() - t0
        print(f"  Output mesh: {mesh_path}")
        print(f"  Elapsed: {elapsed:.1f}s")
        print("  PASS")
    except Exception as e:
        elapsed = time.time() - t0
        print(f"  FAIL after {elapsed:.1f}s: {e}")
        mesh_path = None

    # ── Step 10: Scale and export ──────────────────────────────
    if mesh_path and mesh_path.exists():
        step("10. Apply scaling to output mesh")
        try:
            scaled_path = OUTPUT_DIR / "scaled_mesh.obj"
            if landmarks:
                calc = ScaleCalculator()
                calibration = calc.compute_scale_factor(landmarks)
                calc.apply_scale(mesh_path, calibration.scale_factor, scaled_path)
                print(f"  Scaled mesh: {scaled_path}")
                print(f"  Scale factor: {calibration.scale_factor:.6f}")
            else:
                scaled_path = mesh_path
                print("  Skipped scaling (no landmarks), using raw mesh")
            print("  PASS")
        except Exception as e:
            print(f"  FAIL: {e}")
            scaled_path = mesh_path

        step("11. Mesh stats")
        try:
            import trimesh
            mesh = trimesh.load(str(scaled_path or mesh_path), process=False)
            print(f"  Vertices: {len(mesh.vertices)}")
            print(f"  Faces: {len(mesh.faces)}")
            bbox = mesh.vertices.max(axis=0) - mesh.vertices.min(axis=0)
            print(f"  Bounding box: {bbox[0]:.2f} x {bbox[1]:.2f} x {bbox[2]:.2f}")
            print(f"  Has texture: {hasattr(mesh, 'visual') and mesh.visual is not None}")
            print("  PASS")
        except Exception as e:
            print(f"  FAIL: {e}")

        step("12. Export mesh")
        from src.models.dataset import DatasetLabel
        from src.services.export.mesh_exporter import MeshExporter

        try:
            exporter = MeshExporter()
            export_dir = OUTPUT_DIR / "export"
            exported = exporter.export_obj(
                scaled_path or mesh_path,
                export_dir,
                session.id,
                DatasetLabel.RESTING,
            )
            print(f"  Exported to: {exported}")
            export_files = list(export_dir.iterdir())
            print(f"  Files exported: {len(export_files)}")
            for f in export_files:
                print(f"    {f.name} ({f.stat().st_size / 1024:.1f} KB)")
            print("  PASS")
        except Exception as e:
            print(f"  FAIL: {e}")
    else:
        print("\n  Steps 10-12 SKIPPED (no mesh output from Meshroom)")

    # ── Summary ────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print("  PIPELINE TEST COMPLETE")
    print(f"{'='*60}")
    print(f"  Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
