"""FootLib Tools — Blender 5.x extension."""

from . import animation, exporter, properties, ui


def register():
    properties.register()
    exporter.register()
    # The animation panel is nested under FOOTLIB_PT_project, so its
    # parent panel must exist before Blender registers the child panel.
    ui.register()
    animation.register()


def unregister():
    # Unregister child panels before their parent panels.
    animation.unregister()
    ui.unregister()
    exporter.unregister()
    properties.unregister()
