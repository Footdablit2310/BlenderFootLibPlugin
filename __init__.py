"""FootLib Tools — Blender 5.x extension."""

from . import exporter, properties, ui


def register():
    properties.register()
    exporter.register()
    ui.register()


def unregister():
    ui.unregister()
    exporter.unregister()
    properties.unregister()
