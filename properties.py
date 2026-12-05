"""Scene-level project settings for FootLib Tools."""

import bpy
from bpy.props import BoolProperty, StringProperty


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
    bpy.types.Scene.footlib_auto_export = BoolProperty(
        name="Auto Export",
        description="Automatically export when the project is saved (planned)",
        default=False,
    )


def unregister():
    for name in (
        "footlib_auto_export",
        "footlib_export_directory",
        "footlib_block_name",
        "footlib_namespace",
    ):
        if hasattr(bpy.types.Scene, name):
            delattr(bpy.types.Scene, name)
