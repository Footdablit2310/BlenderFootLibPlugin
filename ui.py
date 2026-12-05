"""User interface for FootLib Tools."""

import bpy


class FOOTLIB_PT_project(bpy.types.Panel):
    bl_label = "FootLib Project"
    bl_idname = "FOOTLIB_PT_project"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        column = layout.column(align=True)
        column.prop(scene, "footlib_namespace")
        column.prop(scene, "footlib_block_name")
        column.prop(scene, "footlib_export_directory")
        column.prop(scene, "footlib_units_per_blender_unit")

        layout.separator()
        layout.operator("footlib.export_model", icon="EXPORT")
        layout.operator("footlib.export_all", icon="PACKAGE")


_CLASSES = (FOOTLIB_PT_project,)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
