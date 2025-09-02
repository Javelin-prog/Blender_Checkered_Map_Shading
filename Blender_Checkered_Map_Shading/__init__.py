bl_info = {
    "name": "UV Tools - Checkered Map - Material Shading",
    "author": "'Javelin-prog' Jérôme Noël",
    "version": (1, 1),
    "blender": (4, 0, 0),
    "location": "View3D > Header",
    "description": "Adds new node into all material shader graph with a checkered map to see if some UV shells are stretched",
    "category": "Material",
    "doc_url": "https://github.com/Javelin-prog/Blender_UV_Stretch_Shade_Mode",
    "tracker_url": "https://github.com/Javelin-prog/Blender_UV_Stretch_Shade_Mode/issues",
}

import bpy
import os

# Register and Unregister
def register():
    
    from . import stretch_shade_mode
    stretch_shade_mode.register()

def unregister():
    
    from . import stretch_shade_mode
    stretch_shade_mode.unregister()

if __name__ == "__main__":
    register()