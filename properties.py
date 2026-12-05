"""Scene-level project settings for FootLib Tools."""

import bpy
from bpy.props import FloatProperty, StringProperty


def register():
    bpy.types.Scene.footlib_namespace = StringProperty(
        name="Namespace",
        description="Resource namespace used for exported Minecraft assets",
        default="examplemod",
    )
    bpy.types.Scene.footlib_block_name = StringProperty(
        name="Block Name",
        description="Base name used for exported block assets",
        default="example_block",
    )
    bpy.types.Scene.footlib_export_directory = StringProperty(
        name="Export Directory",
        description="Directory where the FootLib asset structure will be written",
        subtype="DIR_PATH",
        default="//",
    )
    bpy.types.Scene.footlib_units_per_blender_unit = FloatProperty(
        name="Model Units per Blender Unit",
        description="How many 1/16-block model units correspond to one Blender unit",
        default=8.0,
        min=0.001,
        precision=3,
    )


def unregister():
    for name in (
        "footlib_units_per_blender_unit",
        "footlib_export_directory",
        "footlib_block_name",
        "footlib_namespace",
    ):
        if hasattr(bpy.types.Scene, name):
            delattr(bpy.types.Scene, name)
