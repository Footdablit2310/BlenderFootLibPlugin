# BlenderFootLibPlugin

A Blender 5.x extension for preparing Minecraft block assets and exporting animation data for [FootLib](https://github.com/Footdablit2310/FootLib).

## Compatibility

- Blender 5.0 and newer 5.x releases
- Python version bundled with Blender
- No external Python dependencies

## Installation (development)

1. Download or clone this repository.
2. Build an installable extension archive from this directory:

   ```sh
   blender --command extension build
   ```

3. In Blender, open **Edit → Preferences → Get Extensions** and use **Install from Disk** to install the generated archive.
4. Enable **FootLib Tools**.
5. Find the tools under **Scene Properties → FootLib Project**.

To validate the manifest:

```sh
blender --command extension validate
```

## Project settings

- **Namespace**: Minecraft resource namespace.
- **Block Name**: base name for block model, texture, and animation assets.
- **Export Directory**: root directory where the `assets/<namespace>/` tree is created.
- **Model Units per Blender Unit**: coordinate conversion. The default of 8 means Blender's default 2-unit cube exports as a 16×16×16 model-unit block.

## Model export

The **Export FootLib Model** button writes:

- `assets/<namespace>/models/block/<block_name>.obj`
- `assets/<namespace>/models/block/<block_name>.mtl`
- Referenced PNG textures under `assets/<namespace>/textures/block/`

Visible mesh objects are evaluated through Blender's dependency graph, so modifiers are included. Geometry is baked into world space and converted from Blender's Z-up coordinates to FootLib's Y-up coordinates. UVs and triangulated faces are exported.

Materials use the Principled BSDF Base Color image connection when one is present. Texture images are copied or saved as PNG. The MTL `animPartIndex` field identifies the nearest ancestor Empty used as an animation anchor; unanchored geometry uses `-1`.

## Animation anchors

An Empty object is an animation anchor by default. Anchors may be nested using Blender's object parenting:

- Give each Empty a readable name (or set its custom property `footlib_anchor_name`).
- Parent mesh objects under the anchor whose animation part they belong to.
- Parent child anchor Empties under parent anchor Empties to create inherited transform groups.
- Set the custom property `footlib_anchor` to `false` on an Empty to exclude it from anchor discovery.

Anchor pivots are exported from the Empty's world-space origin. Animation JSON authoring/export and the one-click complete asset export are the next implementation layer; this model exporter currently writes OBJ, MTL, and textures only.

## License

MIT. See [LICENSE](LICENSE).
