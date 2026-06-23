# Internal API Contract: Mesh I/O and Operations

**Module**: `src/mesh/mesh_io.py`, `src/mesh/mesh_ops.py`, `src/mesh/texture.py`

## Mesh I/O

```python
class MeshIO:
    """Import and export 3D meshes in OBJ, STL, PLY formats."""

    def load_mesh(self, path: Path) -> MeshData:
        """
        Load a mesh from disk.

        Supported formats: .obj (with .mtl + textures), .stl, .ply
        Uses Trimesh as the loading backend.

        Args:
            path: Path to mesh file.

        Returns:
            MeshData containing vertices, faces, normals, UVs, texture.

        Raises:
            MeshLoadError: If file is corrupt or unsupported format.
        """

    def export_mesh(
        self,
        mesh: MeshData,
        path: Path,
        format: ExportFormat,
        include_texture: bool = True,
    ) -> ExportResult:
        """
        Export mesh to the specified format.

        Args:
            mesh: The mesh to export.
            path: Output file path.
            format: "obj", "stl", or "ply".
            include_texture: Whether to include texture data (OBJ only).

        Returns:
            ExportResult with output paths and stats.

        Notes:
            - STL export discards texture/UV data (geometry only).
            - OBJ export produces .obj + .mtl + texture image(s).
            - PLY export includes vertex colors if available.
        """
```

### MeshData Structure

```python
@dataclass
class MeshData:
    vertices: np.ndarray        # (N, 3) float64 -- vertex positions in mm
    faces: np.ndarray           # (M, 3) int32 -- triangle indices
    normals: np.ndarray | None  # (N, 3) float64 -- per-vertex normals
    uv_coords: np.ndarray | None  # (N, 2) float32 -- per-vertex UV coordinates
    vertex_colors: np.ndarray | None  # (N, 3) uint8 -- per-vertex RGB
    texture_image: Image | None  # PIL Image -- texture map
    metadata: MeshStats          # Geometric statistics
```

## Mesh Operations

```python
class MeshOps:
    """Geometric operations on meshes."""

    def compute_deviation(
        self, mesh_a: MeshData, mesh_b: MeshData
    ) -> DeviationReport:
        """
        Compute per-vertex deviation between two meshes.
        Meshes must have the same vertex count and ordering.

        Coordinate system: right-handed, Y-up, units in mm.
        Returns a copy; neither input is modified.
        """

    def detect_boundaries(self, mesh: MeshData) -> list[BoundaryLoop]:
        """
        Find boundary (open) edges and group into loops.
        Used for hole detection.

        Coordinate system: right-handed, Y-up, units in mm.
        Returns a copy; input mesh is not modified.
        """

    def fill_small_holes(
        self, mesh: MeshData, max_hole_diameter_mm: float = 5.0
    ) -> MeshData:
        """
        Fill holes smaller than max_hole_diameter_mm using advancing-front.

        Coordinate system: right-handed, Y-up, units in mm.
        Returns a NEW mesh; input mesh is not modified.
        New vertices are flagged as synthesized in metadata.
        """

    def compute_bounding_box(self, mesh: MeshData) -> BoundingBox:
        """
        Compute axis-aligned bounding box in mm.

        Coordinate system: right-handed, Y-up, units in mm.
        Returns a copy; input mesh is not modified.
        """
```

## Texture Operations

```python
class TextureManager:
    """Texture map handling for UV-mapped meshes."""

    def load_texture(self, mtl_path: Path) -> TextureData:
        """
        Load texture from MTL file and referenced image(s).

        Returns:
            TextureData with PIL Image and UV mapping info.
        """

    def convert_to_pyvista(
        self, mesh: MeshData
    ) -> tuple[pv.PolyData, pv.Texture | None]:
        """
        Convert MeshData to PyVista PolyData with texture.
        Used by the 3D viewer.

        Returns:
            (polydata_mesh, texture_or_none)
        """
```

### Export Formats

```python
class ExportFormat(str, Enum):
    OBJ = "obj"   # Geometry + UV + texture (via MTL)
    STL = "stl"   # Geometry only (no texture, no color)
    PLY = "ply"   # Geometry + vertex colors (optional)
```
