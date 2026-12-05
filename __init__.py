"""FootLib Tools — Blender 5.x extension."""

from . import properties, ui


def register():
    properties.register()
    ui.register()


def unregister():
    ui.unregister()
    properties.unregister()
