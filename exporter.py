"""OBJ/MTL and texture export for FootLib-compatible block models."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import bpy
from mathutils import Vector


def _safe_name(value: str, fallback: str = "unnamed") -> str:
    value = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(value or "").strip())
    value = value.strip("._-")
    return value or fallback


def _resource_name(value: str, fallback: str) -> str:
    value = re.sub(r"[^a-z0-9_./-]+", "_", str(value or "").strip().lower())
    value = value.strip("/")
    return value or fallback


def _to_footlib(vector: Vector, units_per_blender_unit: float) -> tuple[float, float, float]:
    # Blender is Z-up; Minecraft/FootLib model coordinates are Y-up.
    scale = units_per_blender_unit / 16.0
    return (vector.x * scale, vector.z * scale, -vector.y * scale)


def _is_anchor(obj):
    """An object with children is an automatic animation anchor."""
    return bool(obj.children)


def _nearest_anchor(obj):
    """Return this object if it is a parent, otherwise its nearest parent anchor."""
    current = obj
    while current is not None:
        if _is_anchor(current):
            return current
        current = current.parent
    return None


def _image_from_material(material):
    if not material or not material.use_nodes or not material.node_tree:
        return None
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    principled = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
    if principled is None:
        return None
    base_color = principled.inputs.get("Base Color")
    if base_color is None or not base_color.is_linked:
        return None
    pending = [link.from_node for link in base_color.links]
    visited = set()
    while pending:
        node = pending.pop()
        if node in visited:
            continue
        visited.add(node)
        if node.type == "TEX_IMAGE" and node.image:
            return node.image
        for input_socket in node.inputs:
            if input_socket.is_linked:
                pending.extend(link.from_node for link in input_socket.links)
    return None


def _copy_texture(image, texture_dir: Path, used_names: set[str]) -> str:
    if image is None:
        return ""
    original = Path(bpy.path.abspath(image.filepath)) if image.filepath else None
    stem = _safe_name(Path(image.name).stem, "texture")
    filename = stem + ".png"
    if filename.lower() in used_names:
        filename = stem + "_" + _safe_name(image.name, "image")[-8:] + ".png"
    used_names.add(filename.lower())
    destination = texture_dir / filename
    destination.parent.mkdir(parents=True, exist_ok=True)

    if original and original.is_file() and original.suffix.lower() == ".png" and not image.packed_file:
        shutil.copy2(original, destination)
    else:
        old_path = image.filepath_raw
        old_format = image.file_format
        try:
            image.filepath_raw = str(destination)
            image.file_format = "PNG"
            image.save()
        finally:
            image.filepath_raw = old_path
            image.file_format = old_format
    return filename


def _material_key(material, anchor_index):
    material_name = material.name if material else "default_material"
    return (material_name, anchor_index)


def export_block_assets(context, report=None):
    scene = context.scene
    namespace = _resource_name(scene.footlib_namespace, "")
    block_name = _resource_name(scene.footlib_block_name, "")
    if not namespace or not re.fullmatch(r"[a-z0-9_.-]+", namespace):
        raise ValueError("Namespace must contain only lowercase resource-location characters.")
    if not block_name or not re.fullmatch(r"[a-z0-9_./-]+", block_name):
        raise ValueError("Block name must contain only lowercase resource-location characters.")
    units = float(scene.footlib_units_per_blender_unit)
    if not (units > 0.0):
        raise ValueError("Model Units per Blender Unit must be greater than zero.")

    root = Path(bpy.path.abspath(scene.footlib_export_directory)).expanduser()
    model_dir = root / "assets" / namespace / "models" / "block"
    texture_dir = root / "assets" / namespace / "textures" / "block"
    model_dir.mkdir(parents=True, exist_ok=True)
    texture_dir.mkdir(parents=True, exist_ok=True)

    anchors = {}
    anchor_indices = {}
    anchor_objects = sorted(
        (obj for obj in scene.objects if _is_anchor(obj)),
        key=lambda item: _anchor_id(item),
    )
    for obj in anchor_objects:
        parent = _nearest_anchor(obj.parent)
        anchor_id = _anchor_id(obj)
        if anchor_id in anchors:
            raise ValueError(f'Duplicate anchor path "{anchor_id}". Rename one of the parent objects.')
        anchor_indices[obj] = len(anchor_indices)
        anchors[anchor_id] = {
            "id": anchor_id,
            "parent": _anchor_id(parent) if parent else None,
            "pivot": _to_footlib(obj.matrix_world.translation, units),
            "parts": [],
        }

    vertices = []
    texcoords = []
    faces = []
    materials = {}
    used_textures = set()
    part_indices = {}
    depsgraph = context.evaluated_depsgraph_get()

    mesh_objects = sorted(
        (obj for obj in scene.objects if obj.type == "MESH" and obj.visible_get()),
        key=lambda item: item.name,
    )
    for obj in mesh_objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            continue
        try:
            mesh.calc_loop_triangles()
            uv_layer = mesh.uv_layers.active
            anchor = _nearest_anchor(obj)
            anchor_index = anchor_indices.get(anchor, -1) if anchor else -1
            if not mesh.loop_triangles:
                continue
            if anchor and anchor_index not in anchors[_anchor_id(anchor)]["parts"]:
                anchors[_anchor_id(anchor)]["parts"].append(anchor_index)

            vertex_base = len(vertices)
            for vertex in mesh.vertices:
                world_position = evaluated.matrix_world @ vertex.co
                vertices.append(_to_footlib(world_position, units))

            for triangle in mesh.loop_triangles:
                material_index = triangle.material_index
                material = mesh.materials[material_index] if material_index < len(mesh.materials) else None
                key = _material_key(material, anchor_index)
                if key not in materials:
                    material_name = _safe_name(material.name if material else "default_material")
                    image = _image_from_material(material)
                    texture_file = _copy_texture(image, texture_dir, used_textures)
                    suffix = re.sub(r"[^a-zA-Z0-9]", "", material_name)[-8:] or "material"
                    mtl_name = f"{material_name}_{suffix}__anim_{anchor_index}"
                    resource = (
                        f"{namespace}:block/{Path(texture_file).stem}"
                        if texture_file else ""
                    )
                    materials[key] = {
                        "name": mtl_name,
                        "anchor_index": anchor_index,
                        "resource": resource,
                    }
                material_entry = materials[key]
                refs = []
                for loop_index in triangle.loops:
                    loop = mesh.loops[loop_index]
                    vertex_index = vertex_base + loop.vertex_index + 1
                    uv = uv_layer.data[loop_index].uv if uv_layer else (0.0, 0.0)
                    texcoords.append((float(uv.x), float(uv.y)))
                    uv_index = len(texcoords)
                    refs.append(f"{vertex_index}/{uv_index}")
                faces.append((material_entry["name"], refs))
        finally:
            evaluated.to_mesh_clear()

    if not vertices:
        raise ValueError("The scene contains no visible mesh geometry to export.")

    obj_lines = [
        "# Generated by BlenderFootLibPlugin",
        f"mtllib {block_name}.mtl",
    ]
    obj_lines.extend(f"v {x:.9g} {y:.9g} {z:.9g}" for x, y, z in vertices)
    obj_lines.extend(f"vt {u:.9g} {v:.9g}" for u, v in texcoords)
    for material_name, refs in faces:
        obj_lines.append(f"usemtl {material_name}")
        obj_lines.append("f " + " ".join(refs))
    (model_dir / f"{block_name}.obj").write_text("\n".join(obj_lines) + "\n", encoding="utf-8")

    mtl_lines = ["# Generated by BlenderFootLibPlugin"]
    for entry in materials.values():
        mtl_lines.extend([
            f"newmtl {entry['name']}",
            "Kd 1.000 1.000 1.000",
            f"animPartIndex {entry['anchor_index']}",
        ])
        if entry["resource"]:
            mtl_lines.append(f"map_Kd {entry['resource']}")
        mtl_lines.append("")
    (model_dir / f"{block_name}.mtl").write_text("\n".join(mtl_lines), encoding="utf-8")

    obj_path = model_dir / f"{block_name}.obj"
    mtl_path = model_dir / f"{block_name}.mtl"
    if report:
        report({"INFO"}, f"Exported {len(mesh_objects)} mesh objects and {len(materials)} material variants.")
    return {
        "obj": obj_path,
        "mtl": mtl_path,
        "texture_directory": texture_dir,
        "anchor_count": len(anchors),
    }


def _anchor_id(obj):
    parts = []
    current = obj
    while current is not None:
        if _is_anchor(current):
            parts.append(_safe_name(current.get("footlib_anchor_name", current.name), "anchor").lower())
        current = current.parent
    return "/".join(reversed(parts))


class FOOTLIB_OT_export_model(bpy.types.Operator):
    bl_idname = "footlib.export_model"
    bl_label = "Export FootLib Model"
    bl_description = "Export visible mesh objects, materials, and textures as FootLib OBJ/MTL assets"
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            result = export_block_assets(context, self.report)
        except Exception as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        self.report({"INFO"}, f"FootLib model exported to {result['obj'].parent}")
        return {"FINISHED"}


_CLASSES = (FOOTLIB_OT_export_model,)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
