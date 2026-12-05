# BlenderFootLibPlugin

A Blender 5.x extension for creating Minecraft block model assets and hierarchical animation data compatible with [FootLib](https://github.com/Footdablit2310/FootLib).

The extension exports OBJ/MTL models, PNG textures, and FootLib's named-anchor animation JSON format. Animation anchors are discovered automatically from Blender's object hierarchy; you do not need to create special Empty objects or add custom properties.

## Compatibility

- Blender 5.0 and newer 5.x releases
- Python bundled with Blender
- No external Python dependencies

## Installation

### Build the extension

Clone or download this repository, then build the extension from the repository root.

With a regular Blender installation:

```sh
blender --command extension validate .
blender --command extension build --source-dir . --output-dir ./builds
```

With the Flatpak Blender installation on Debian or another Linux distribution, use the included build script:

```sh
chmod +x build.sh
./build.sh
```

The script validates the manifest and builds the ZIP archive into the repository's `builds/` directory. If you prefer not to make the script executable, run it with `bash build.sh`.

### Install in Blender

1. Open **Edit → Preferences → Get Extensions**.
2. Open the extensions menu and choose **Install from Disk**.
3. Select the ZIP archive from the repository's `builds/` directory.
4. Enable **FootLib Tools** if Blender does not enable it automatically.
5. Open **Scene Properties → FootLib Project** to configure the export.

After updating the repository, rebuild the ZIP and install the new archive.

## Project settings

The **Scene Properties → FootLib Project** panel contains:

- **Namespace** — Minecraft resource namespace, for example `examplemod`.
- **Block Name** — base name used for the exported OBJ, MTL, and animation JSON.
- **Export Directory** — output root. The exporter creates the required `assets/<namespace>/` directory tree beneath it.
- **Model Units per Blender Unit** — coordinate conversion factor. The default is 8, so Blender's default 2-unit cube exports as a 16×16×16 block-model cube.

Use lowercase resource-location names for the namespace and block name.

## Build the object hierarchy

Animation anchors are **automatic**:

- Every Blender object with one or more children becomes an animation anchor.
- This applies to Empty, mesh, and other object types.
- An object's name becomes its anchor name. Nested parent names form a hierarchical anchor path.
- Objects without children are not anchors.
- A mesh object that has children is both an anchor and exported geometry.
- Mesh geometry is assigned to its nearest anchor in the parent hierarchy. Geometry with no anchor ancestor is exported with MTL `animPartIndex -1`.

Use Blender's normal parenting tools to build the hierarchy. For example:

```text
gate_frame (parent object / anchor)
├── gate_arm (parent object / anchor)
│   ├── warning_light (mesh)
│   └── reflector (mesh)
└── support (mesh)
```

In this example, `gate_frame` and `gate_arm` are anchors. The `warning_light` and `reflector` geometry belong to `gate_arm`; `support` belongs to `gate_frame`.

Anchor pivots are taken from the parent object's world-space origin. Child anchors retain their parent relationship and have independent local animation tracks. No Empty objects, anchor toggles, or custom anchor-name properties are required.

## Create animations

Open **Scene Properties → FootLib Animations**:

1. Add an animation and set its name, duration, and end state.
2. Select a parent object that has children. It is automatically recognized as an anchor.
3. Add a track for the selected parent object.
4. Move the timeline to the frame you want to capture and pose the selected object.
5. Press **Capture Current Pose**.
6. Repeat for additional frames and other parent objects.

The selected object must be the same anchor as the active track when capturing a keyframe. The editor stores local rotation and translation, so child anchors can animate independently while inheriting their parent's transform.

Captured rotations are converted from Blender's Z-up basis into FootLib's Y-up basis and stored as Euler degrees. Captured translations are converted to block units. Keyframe times are exported in seconds using the scene frame rate.

Supported easing values:

- `linear`
- `ease_in`
- `ease_out`
- `ease_in_out`
- `ease_in_bounce`
- `ease_out_bounce`

Supported interpolation values:

- `linear`
- `catmull_rom`

Scale animation is not currently exported.

## Export assets

Use **File → Export → FootLib Assets (.obj + animation)**.

The export dialog lets you confirm the namespace, block name, export directory, and model-units conversion before exporting. The exporter creates:

```text
assets/<namespace>/
├── animation/
│   └── <block_name>.json
├── models/
│   └── block/
│       ├── <block_name>.obj
│       └── <block_name>.mtl
└── textures/
    └── block/
        └── *.png
```

The OBJ exporter:

- Exports visible mesh objects using Blender's evaluated dependency graph, so enabled modifiers are included.
- Triangulates faces and exports UV coordinates.
- Bakes geometry into world space.
- Converts Blender's Z-up coordinates to FootLib's Y-up coordinates.
- Exports material variants with their FootLib `animPartIndex` values.

The texture handler uses the image connected to a material's Principled BSDF **Base Color** input when available. Images are copied or saved as PNG files.

The animation JSON uses FootLib's named-anchor structure with top-level `anchors` and `animations`, parent IDs, anchor pivots, part indices, explicit easing and interpolation, and per-anchor tracks.

Copy the generated `assets/<namespace>/` directory into your mod's resources under `src/main/resources/`.

## License

GNU General Public License v3.0 only. See [LICENSE](LICENSE.md).
