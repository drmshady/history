# Internal API Contract: AI Enhancement

**Module**: `src/enhancement/enhancer.py`, `src/enhancement/detail_refiner.py`, `src/enhancement/hole_filler.py`

## Enhancement Orchestrator

```python
class MeshEnhancer:
    """Orchestrates AI-based mesh enhancement (GPU-only)."""

    def __init__(self, gpu_device_id: int = 0):
        """
        Initialize with GPU device.

        Raises:
            GPUNotAvailableError: If no compatible GPU detected.
        """

    def enhance(
        self,
        base_mesh: MeshData,
        input_images: list[Path],
        options: EnhancementOptions,
        progress_callback: Callable[[str, float], None] | None = None,
    ) -> EnhancedMeshResult:
        """
        Apply AI enhancement to a base reconstruction mesh.

        CRITICAL: The base_mesh is NEVER modified. All operations
        work on a deep copy. The authoritative mesh is untouched.

        Args:
            base_mesh: The photogrammetry output mesh.
            input_images: Original input photos (for texture enhancement).
            options: Enhancement configuration.
            progress_callback: Called with (stage_name, progress_pct).

        Returns:
            EnhancedMeshResult containing enhanced mesh + deviation report.

        Raises:
            GPUOutOfMemoryError: If VRAM insufficient.
            EnhancementError: If AI model fails.
        """

    def is_available(self) -> bool:
        """Check if AI enhancement is available (GPU + models present)."""

    def get_gpu_info(self) -> GPUInfo:
        """Return GPU name, VRAM, compute capability."""
```

### Enhancement Options

```python
@dataclass
class EnhancementOptions:
    enhance_texture: bool = True       # GFPGAN/Real-ESRGAN texture upscale
    enhance_geometry: bool = False     # DECA/HRN displacement (opt-in)
    fill_holes: bool = True            # Hole filling (classical + 3DMM)
    tolerance_mm: float = 0.01         # Max vertex displacement (constitution)
    texture_model: str = "gfpgan"      # "gfpgan" | "realesrgan"
    geometry_model: str = "deca"       # "deca" | "hrn"
```

### Enhanced Mesh Result

```python
@dataclass
class EnhancedMeshResult:
    mesh: MeshData                     # The enhanced mesh (copy)
    deviation_report: DeviationReport  # Geometric deviation analysis
    texture_enhanced: bool             # Whether texture was modified
    geometry_enhanced: bool            # Whether vertices were displaced
    holes_filled: bool                 # Whether holes were filled
    synthesized_vertices: set[int]     # Indices of new (hole-fill) vertices
    models_used: list[str]             # Model names and versions
    duration_seconds: float            # Total enhancement time
```

## Detail Refiner

```python
class DetailRefiner:
    """AI-based geometric detail enhancement using displacement maps."""

    def refine(
        self,
        mesh: MeshData,
        reference_images: list[Path],
        tolerance_mm: float = 0.01,
    ) -> tuple[MeshData, DeviationReport]:
        """
        Add geometric detail via learned displacement maps.

        Uses DECA or HRN to predict per-vertex displacement.
        Clamps all displacements to tolerance_mm.

        Coordinate system: right-handed, Y-up, units in mm.
        Returns a NEW mesh; input mesh is not modified.

        Clamping strategy:
            For each vertex v:
                displacement = predicted_position - original_position
                if ||displacement|| > tolerance_mm:
                    displacement = displacement * (tolerance_mm / ||displacement||)
        """
```

## Hole Filler

```python
class HoleFiller:
    """Mesh hole filling: classical for small holes, 3DMM for large."""

    def fill(
        self,
        mesh: MeshData,
        reference_images: list[Path] | None = None,
        small_hole_threshold_mm: float = 5.0,
    ) -> MeshData:
        """
        Fill holes in the mesh.

        Strategy:
            1. Detect boundary loops (holes).
            2. Classify by diameter: small (<threshold) vs large.
            3. Small holes: advancing-front fill (Trimesh).
            4. Large holes: FLAME model fitting + Laplacian blend.
            5. All new vertices marked as synthesized.

        Coordinate system: right-handed, Y-up, units in mm.
        Returns a NEW mesh; input mesh is not modified.
        Original vertices have 0.00 mm displacement.
        """
```

## Error Contracts

```python
class GPUNotAvailableError(Exception):
    """No compatible GPU detected. AI features disabled."""
    message: str  # User-friendly explanation of GPU requirement

class GPUOutOfMemoryError(Exception):
    """GPU VRAM insufficient for the requested operation."""
    required_mb: int
    available_mb: int

class EnhancementError(Exception):
    """AI model inference failed."""
    model_name: str
    error_detail: str
```
