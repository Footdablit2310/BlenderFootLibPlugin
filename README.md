# BlenderFootLibPlugin

A Blender 5.x extension for preparing Minecraft block assets and exporting animation data for [FootLib](https://github.com/Footdablit2310/FootLib).

## Compatibility

- Blender 5.0 and newer 5.x releases
- Python version bundled with Blender
- No external Python dependencies

## Installation

1. Download or clone this repository.
2. Build an installable extension archive:

   ```sh
   blender --command extension build
   ```

3. In Blender, open **Edit → Preferences → Get Extensions** and use **Install from Disk**.
4. Enable **FootLib Tools**.
5. Find the settings and tools under **Scene Properties → FootLib Project**.

Validate the extension manifest with:

```sh
blender --command extension validate
```

## Project settings

- **Namespace**: Minecraft resource namespace.
- **Block Name**: base name for exported assets.
- **Export Directory**: root directory where the `assets/<namespace>/` tree is created.
- **Model Units per Blender Unit**: coordinate conversion. The default of 8 means Blender's default 2-unit cube exports as a 16×16×16 model-unit block.

## Model export

**Export FootLib Model** writes OBJ, MTL, and PNG textures:

- `assets/<namespace>/models/block/<block_name>.obj`
- `assets/<namespace>/models/block/<block_name>.mtl`
- `assets/<namespace>/textures/block/`

Visible mesh objects are evaluated through Blender's dependency graph, so modifiers are included. Geometry is baked into world space and converted from Blender's Z-up coordinates to FootLib's Y-up coordinates. UVs and triangulated faces are exported.

Materials use the Principled BSDF Base Color image connection when present. Texture images are copied or saved as PNG. MTL `animPartIndex` values identify the nearest ancestor Empty used as an animation anchor; unanchored geometry uses `-1`.

## Named animation anchors

An Empty object is an animation anchor by default. Use Blender parenting to create a hierarchy:

- Give each Empty a readable name, or set its custom property `footlib_anchor_name`.
- Parent mesh objects under the anchor whose animation part they belong to.
- Parent child anchor Empties under parent anchor Empties to create inherited transform groups.
- Set the custom property `footlib_anchor` to `false` on an Empty to exclude it from anchor discovery.

Anchor pivots are exported from the Empty's world-space origin. Child anchors inherit through the parent relationship and have independent local tracks.

## Animation editor

Open **Scene Properties → FootLib Animations**:

1. Add an animation and set its exported name, duration, and end state.
2. Select an anchor Empty in the viewport and add its track.
3. Move the timeline to a frame, pose the Empty, and press **Capture Current Pose**.
4. Repeat for each frame and each anchor track.
5. Edit each keyframe's rotation, translation, easing, and interpolation in the panel.

Captured rotations are converted from Blender's Z-up basis into FootLib's Y-up basis and stored as Euler degrees. Captured translations are local and converted to block units. Keyframe times are exported in seconds using the scene frame rate.

Supported easing values: `linear`, `ease_in`, `ease_out`, `ease_in_out`, `ease_in_bounce`, and `ease_out_bounce`.

Supported interpolation values: `linear` and `catmull_rom`. Scale animation is not exported.

## Complete export

**Export Complete FootLib Assets** writes the model assets and:

`assets/<namespace>/animation/<block_name>.json`

The JSON uses FootLib's named-anchor format with top-level `anchors` and `animations`, deterministic anchor/track ordering, explicit easing and interpolation, and parent IDs for hierarchical composition.

## License

GNU General Public License v3.0 only. See [LICENSE](LICENSE.md).
