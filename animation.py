"""FootLib named-anchor animation authoring and JSON export."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import bpy
from bpy.props import (
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    StringProperty,
)
from mathutils import Matrix


EASING_ITEMS = (
    ("linear", "Linear", "Constant interpolation"),
    ("ease_in", "Ease In", "Accelerate toward the next keyframe"),
    ("ease_out", "Ease Out", "Decelerate into the next keyframe"),
    ("ease_in_out", "Ease In Out", "Ease at both ends"),
    ("ease_in_bounce", "Ease In Bounce", "Bounce easing at the start"),
    ("ease_out_bounce", "Ease Out Bounce", "Bounce easing at the end"),
)
INTERPOLATION_ITEMS = (
    ("linear", "Linear", "Linear interpolation between keyframes"),
    ("catmull_rom", "Catmull-Rom", "Smooth Catmull-Rom interpolation"),
)
END_STATE_ITEMS = (
    ("hold", "Hold", "Keep the final pose"),
    ("loop_reverse", "Loop Reverse", "Play forward and then backward"),
    ("reset", "Reset", "Return to the first pose"),
)


def _safe_segment(value):
    value = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(value or "").strip().lower())
    return value.strip("._-") or "anchor"


def anchor_path(obj):
    segments = []
    current = obj
    while current is not None:
        if current.type == "EMPTY" and current.get("footlib_anchor", True):
            segments.append(_safe_segment(current.get("footlib_anchor_name", current.name)))
        current = current.parent
    return "/".join(reversed(segments))


def _selected_anchor(context):
    obj = context.view_layer.objects.active
    if obj is None or obj.type != "EMPTY" or not obj.get("footlib_anchor", True):
        return None
    return obj


def _rotation_to_footlib(obj):
    basis = Matrix.Rotation(math.pi / 2.0, 4, "X")
    rotation = obj.rotation_euler.to_matrix().to_4x4()
    converted = basis @ rotation @ basis.inverted()
    euler = converted.to_3x3().to_euler("XYZ")
    return tuple(math.degrees(value) for value in euler)


def _translation_to_footlib(obj, units):
    scale = units / 16.0
    return (
        obj.location.x * scale,
        obj.location.z * scale,
        -obj.location.y * scale,
    )


class FOOTLIB_PG_keyframe(bpy.types.PropertyGroup):
    frame: IntProperty(name="Frame", default=1, min=0)
    rotation: FloatVectorProperty(
        name="Rotation (degrees)",
        description="Local XYZ Euler rotation in FootLib coordinate space",
        size=3,
        default=(0.0, 0.0, 0.0),
        subtype="NONE",
        precision=3,
    )
    translation: FloatVectorProperty(
        name="Translation",
        description="Local translation in block units, in FootLib coordinate space",
        size=3,
        default=(0.0, 0.0, 0.0),
        subtype="TRANSLATION",
        precision=4,
    )
    easing: EnumProperty(name="Easing", items=EASING_ITEMS, default="linear")
    interpolation: EnumProperty(
        name="Interpolation", items=INTERPOLATION_ITEMS, default="linear"
    )


class FOOTLIB_PG_track(bpy.types.PropertyGroup):
    anchor_id: StringProperty(name="Anchor", default="")


class FOOTLIB_PG_animation(bpy.types.PropertyGroup):
    name: StringProperty(name="Animation Name", default="animation")
    duration: FloatProperty(name="Duration (seconds)", default=1.0, min=0.0, precision=3)
    end_state: EnumProperty(name="End State", items=END_STATE_ITEMS, default="hold")
    tracks: CollectionProperty(type=FOOTLIB_PG_track)
    active_track_index: IntProperty(default=0, min=0)


class FOOTLIB_UL_animations(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon="ACTION")


class FOOTLIB_UL_tracks(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.label(text=item.anchor_id, icon="EMPTY_AXIS")


class FOOTLIB_UL_keyframes(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.label(text=f"Frame {item.frame}", icon="KEYFRAME")


class FOOTLIB_OT_add_animation(bpy.types.Operator):
    bl_idname = "footlib.add_animation"
    bl_label = "Add Animation"

    def execute(self, context):
        scene = context.scene
        item = scene.footlib_animations.add()
        item.name = f"animation_{len(scene.footlib_animations)}"
        scene.footlib_active_animation_index = len(scene.footlib_animations) - 1
        return {"FINISHED"}


class FOOTLIB_OT_remove_animation(bpy.types.Operator):
    bl_idname = "footlib.remove_animation"
    bl_label = "Remove Animation"

    def execute(self, context):
        scene = context.scene
        index = scene.footlib_active_animation_index
        if 0 <= index < len(scene.footlib_animations):
            scene.footlib_animations.remove(index)
            scene.footlib_active_animation_index = min(index, max(0, len(scene.footlib_animations) - 1))
        return {"FINISHED"}


class FOOTLIB_OT_add_track(bpy.types.Operator):
    bl_idname = "footlib.add_track"
    bl_label = "Add Selected Anchor Track"
    bl_description = "Add an animation track for the selected FootLib anchor Empty"

    def execute(self, context):
        animation = _active_animation(context.scene)
        anchor = _selected_anchor(context)
        if animation is None:
            self.report({"ERROR"}, "Create or select an animation first.")
            return {"CANCELLED"}
        if anchor is None:
            self.report({"ERROR"}, "Select an enabled Empty animation anchor.")
            return {"CANCELLED"}
        anchor_id = anchor_path(anchor)
        if any(track.anchor_id == anchor_id for track in animation.tracks):
            self.report({"WARNING"}, f'Track "{anchor_id}" already exists.')
            return {"CANCELLED"}
        track = animation.tracks.add()
        track.anchor_id = anchor_id
        animation.active_track_index = len(animation.tracks) - 1
        return {"FINISHED"}


class FOOTLIB_OT_remove_track(bpy.types.Operator):
    bl_idname = "footlib.remove_track"
    bl_label = "Remove Track"

    def execute(self, context):
        animation = _active_animation(context.scene)
        if animation is None:
            return {"CANCELLED"}
        index = animation.active_track_index
        if 0 <= index < len(animation.tracks):
            animation.tracks.remove(index)
            animation.active_track_index = min(index, max(0, len(animation.tracks) - 1))
        return {"FINISHED"}


class FOOTLIB_OT_capture_keyframe(bpy.types.Operator):
    bl_idname = "footlib.capture_keyframe"
    bl_label = "Capture Current Pose"
    bl_description = "Capture the selected anchor's local transform at the current frame"

    def execute(self, context):
        scene = context.scene
        animation = _active_animation(scene)
        anchor = _selected_anchor(context)
        if animation is None or not 0 <= animation.active_track_index < len(animation.tracks):
            self.report({"ERROR"}, "Select an animation track first.")
            return {"CANCELLED"}
        if anchor is None:
            self.report({"ERROR"}, "Select the Empty corresponding to this track.")
            return {"CANCELLED"}
        track = animation.tracks[animation.active_track_index]
        if anchor_path(anchor) != track.anchor_id:
            self.report({"ERROR"}, f'Selected anchor does not match track "{track.anchor_id}".')
            return {"CANCELLED"}

        frame_number = scene.frame_current
        keyframe = next((item for item in track.keyframes if item.frame == frame_number), None)
        if keyframe is None:
            keyframe = track.keyframes.add()
        keyframe.frame = frame_number
        units = scene.footlib_units_per_blender_unit
        keyframe.rotation = _rotation_to_footlib(anchor)
        keyframe.translation = _translation_to_footlib(anchor, units)
        ordered = [
            {
                "frame": item.frame,
                "rotation": tuple(item.rotation),
                "translation": tuple(item.translation),
                "easing": item.easing,
                "interpolation": item.interpolation,
            }
            for item in sorted(track.keyframes, key=lambda item: item.frame)
        ]
        track.keyframes.clear()
        for source in ordered:
            target = track.keyframes.add()
            target.frame = source["frame"]
            target.rotation = source["rotation"]
            target.translation = source["translation"]
            target.easing = source["easing"]
            target.interpolation = source["interpolation"]
        return {"FINISHED"}


class FOOTLIB_OT_remove_keyframe(bpy.types.Operator):
    bl_idname = "footlib.remove_keyframe"
    bl_label = "Remove Keyframe"

    keyframe_index: IntProperty()

    def execute(self, context):
        animation = _active_animation(context.scene)
        if animation is None or not 0 <= animation.active_track_index < len(animation.tracks):
            return {"CANCELLED"}
        track = animation.tracks[animation.active_track_index]
        if 0 <= self.keyframe_index < len(track.keyframes):
            track.keyframes.remove(self.keyframe_index)
        return {"FINISHED"}


def _active_animation(scene):
    index = scene.footlib_active_animation_index
    if 0 <= index < len(scene.footlib_animations):
        return scene.footlib_animations[index]
    return None


def build_animation_document(context):
    scene = context.scene
    units = float(scene.footlib_units_per_blender_unit)
    fps = scene.render.fps / scene.render.fps_base
    if fps <= 0:
        raise ValueError("Scene frame rate must be greater than zero.")

    anchors = {}
    anchor_objects = sorted(
        (
            obj for obj in scene.objects
            if obj.type == "EMPTY" and obj.get("footlib_anchor", True)
        ),
        key=lambda item: anchor_path(item),
    )
    anchor_indices = {}
    for obj in anchor_objects:
        anchor_id = anchor_path(obj)
        if anchor_id in anchors:
            raise ValueError(f'Duplicate anchor path "{anchor_id}".')
        parent = obj.parent
        while parent is not None and not (
            parent.type == "EMPTY" and parent.get("footlib_anchor", True)
        ):
            parent = parent.parent
        anchor_indices[obj.name] = len(anchor_indices)
        anchors[anchor_id] = {
            "parent": anchor_path(parent) if parent else None,
            "pivot": [
                round(value, 9)
                for value in (
                    obj.matrix_world.translation.x * units / 16.0,
                    obj.matrix_world.translation.z * units / 16.0,
                    -obj.matrix_world.translation.y * units / 16.0,
                )
            ],
            "parts": [],
        }

    # Keep JSON part ownership identical to the MTL animPartIndex values.
    depsgraph = context.evaluated_depsgraph_get()
    for obj in sorted(
        (item for item in scene.objects if item.type == "MESH" and item.visible_get()),
        key=lambda item: item.name,
    ):
        parent = obj.parent
        while parent is not None and not (
            parent.type == "EMPTY" and parent.get("footlib_anchor", True)
        ):
            parent = parent.parent
        if parent is None:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            continue
        try:
            mesh.calc_loop_triangles()
            if mesh.loop_triangles:
                anchor_id = anchor_path(parent)
                part_index = anchor_indices[parent.name]
                if part_index not in anchors[anchor_id]["parts"]:
                    anchors[anchor_id]["parts"].append(part_index)
        finally:
            evaluated.to_mesh_clear()

    animations = {}
    for animation in scene.footlib_animations:
        name = _safe_segment(animation.name)
        if name in animations:
            raise ValueError(f'Duplicate animation name "{name}".')
        tracks = {}
        latest_time = 0.0
        for track in animation.tracks:
            if track.anchor_id not in anchors:
                raise ValueError(
                    f'Animation "{name}" references missing anchor "{track.anchor_id}".'
                )
            if track.anchor_id in tracks:
                raise ValueError(
                    f'Animation "{name}" has duplicate track "{track.anchor_id}".'
                )
            ordered = sorted(track.keyframes, key=lambda item: item.frame)
            if not ordered:
                raise ValueError(f'Animation "{name}" track "{track.anchor_id}" has no keyframes.')
            frames = set()
            exported = []
            for keyframe in ordered:
                if keyframe.frame in frames:
                    raise ValueError(
                        f'Animation "{name}" track "{track.anchor_id}" has duplicate frame {keyframe.frame}.'
                    )
                frames.add(keyframe.frame)
                time = keyframe.frame / fps
                latest_time = max(latest_time, time)
                exported.append({
                    "time": round(time, 9),
                    "rotation": [round(float(value), 9) for value in keyframe.rotation],
                    "translation": [round(float(value), 9) for value in keyframe.translation],
                    "easing": keyframe.easing,
                    "interpolation": keyframe.interpolation,
                })
            tracks[track.anchor_id] = exported

        duration = max(float(animation.duration), latest_time)
        animations[name] = {
            "duration": round(duration, 9),
            "end_state": animation.end_state,
            "tracks": {key: tracks[key] for key in sorted(tracks)},
        }

    return {"anchors": anchors, "animations": animations}


def export_animation_json(context):
    scene = context.scene
    namespace = re.sub(r"[^a-z0-9_.-]+", "_", scene.footlib_namespace.strip().lower())
    block_name = re.sub(r"[^a-z0-9_./-]+", "_", scene.footlib_block_name.strip().lower())
    output = (
        Path(bpy.path.abspath(scene.footlib_export_directory))
        / "assets" / namespace / "animation" / f"{block_name}.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    document = build_animation_document(context)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return output


class FOOTLIB_OT_export_all(bpy.types.Operator):
    bl_idname = "footlib.export_all"
    bl_label = "Export Complete FootLib Assets"
    bl_description = "Export the OBJ, MTL, PNG textures, and named-anchor animation JSON"
    bl_options = {"REGISTER"}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420)

    def draw(self, context):
        scene = context.scene
        layout = self.layout
        layout.label(text="FootLib Export Configuration")
        layout.prop(scene, "footlib_namespace")
        layout.prop(scene, "footlib_block_name")
        layout.prop(scene, "footlib_export_directory")
        layout.prop(scene, "footlib_units_per_blender_unit")

    def execute(self, context):
        try:
            from .exporter import export_block_assets
            model_result = export_block_assets(context, self.report)
            animation_path = export_animation_json(context)
        except Exception as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        self.report(
            {"INFO"},
            f"Exported model to {model_result['obj'].parent} and animation to {animation_path}",
        )
        return {"FINISHED"}


def _draw_footlib_export_menu(self, context):
    self.layout.operator(
        "footlib.export_all",
        text="FootLib Assets (.obj + animation)",
        icon="PACKAGE",
    )


class FOOTLIB_PT_animation(bpy.types.Panel):
    bl_label = "FootLib Animations"
    bl_idname = "FOOTLIB_PT_animation"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"
    bl_parent_id = "FOOTLIB_PT_project"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        row = layout.row()
        row.template_list(
            "FOOTLIB_UL_animations", "",
            scene, "footlib_animations",
            scene, "footlib_active_animation_index",
            rows=2,
        )
        controls = row.column(align=True)
        controls.operator("footlib.add_animation", text="", icon="ADD")
        controls.operator("footlib.remove_animation", text="", icon="REMOVE")

        animation = _active_animation(scene)
        if animation is None:
            layout.label(text="Add an animation to begin.", icon="INFO")
            return

        layout.prop(animation, "name")
        layout.prop(animation, "duration")
        layout.prop(animation, "end_state")

        row = layout.row()
        row.template_list(
            "FOOTLIB_UL_tracks", "",
            animation, "tracks",
            animation, "active_track_index",
            rows=2,
        )
        controls = row.column(align=True)
        controls.operator("footlib.add_track", text="", icon="ADD")
        controls.operator("footlib.remove_track", text="", icon="REMOVE")

        if not 0 <= animation.active_track_index < len(animation.tracks):
            layout.label(text="Select an Empty and add its anchor track.")
            return

        track = animation.tracks[animation.active_track_index]
        layout.label(text=f"Track: {track.anchor_id}")
        layout.operator("footlib.capture_keyframe", icon="KEY_HLT")

        for index, keyframe in enumerate(track.keyframes):
            box = layout.box()
            row = box.row(align=True)
            row.label(text=f"Frame {keyframe.frame}", icon="KEYFRAME")
            remove = row.operator("footlib.remove_keyframe", text="", icon="X")
            remove.keyframe_index = index
            box.prop(keyframe, "frame")
            box.prop(keyframe, "rotation")
            box.prop(keyframe, "translation")
            row = box.row(align=True)
            row.prop(keyframe, "easing")
            row.prop(keyframe, "interpolation")


_CLASSES = (
    FOOTLIB_PG_keyframe,
    FOOTLIB_PG_track,
    FOOTLIB_PG_animation,
    FOOTLIB_UL_animations,
    FOOTLIB_UL_tracks,
    FOOTLIB_UL_keyframes,
    FOOTLIB_OT_add_animation,
    FOOTLIB_OT_remove_animation,
    FOOTLIB_OT_add_track,
    FOOTLIB_OT_remove_track,
    FOOTLIB_OT_capture_keyframe,
    FOOTLIB_OT_remove_keyframe,
    FOOTLIB_OT_export_all,
    FOOTLIB_PT_animation,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.footlib_animations = CollectionProperty(type=FOOTLIB_PG_animation)
    bpy.types.Scene.footlib_active_animation_index = IntProperty(default=0, min=0)
    bpy.types.TOPBAR_MT_file_export.append(_draw_footlib_export_menu)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(_draw_footlib_export_menu)
    del bpy.types.Scene.footlib_active_animation_index
    del bpy.types.Scene.footlib_animations
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
