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
5. Find the initial project settings under **Scene Properties → FootLib Project**.

To validate the manifest:

```sh
blender --command extension validate
```

## Project settings

- **Namespace**: Minecraft resource namespace.
- **Block Name**: base name for block model, texture, and animation assets.
- **Export Directory**: root directory for generated assets.
- **Auto Export**: reserved setting; automatic export is not implemented yet.

## Planned features

- OBJ and MTL export to `assets/<namespace>/models/block/`.
- Texture collection and copying to `assets/<namespace>/textures/block/`.
- Group-based animation authoring.
- Named animation anchors matching FootLib's hierarchical animation format.
- FootLib animation JSON export, including easing and interpolation.
- One-click export of the complete block asset set.

The extension is intentionally modular. Export, animation data, validation, and UI functionality will live in separate modules as they are implemented.

## License

MIT. See [LICENSE](LICENSE).
