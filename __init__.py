"""FootLib Tools — Blender 5.x extension."""

from . import animation, exporter, properties, ui


def register():
    properties.register()
    exporter.register()
    animation.register()
    ui.register()


def unregister():
    ui.unregister()
    animation.unregister()
    exporter.unregister()
    properties.unregister()
