import bpy
import os
from bpy.types import Operator, Panel
from bpy.props import BoolProperty, FloatProperty, PointerProperty, StringProperty
from bpy.utils import previews

preview_collection = None
addon_keymaps = []
addon_keymaps = []

# ------------------------------------------------------------------------
# Utilities
# ------------------------------------------------------------------------

def get_addon_image(context):
    """Load default image or user-specified one."""
    scn = context.scene
    if scn.chk_image_path and os.path.isfile(scn.chk_image_path):
        img = bpy.data.images.load(scn.chk_image_path, check_existing=True)
    else:
        addon_dir = os.path.dirname(__file__)
        default_path = os.path.join(addon_dir, "CheckerGrid.png")
        if os.path.exists(default_path):
            img = bpy.data.images.load(default_path, check_existing=True)
        else:
            img = None
    return img


def setup_checker_material(context):
    """Modify existing materials to add checker overlay while preserving existing connections."""
    # Get all the existing materials
    mats = bpy.data.materials
    checker_img = get_addon_image(context)
    
    if not checker_img:
        return

    # Get the principled BSDF node of each material
    for mat in mats:
        if mat.node_tree:
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            principled = None
            
            for node in nodes:
                if node.type == 'BSDF_PRINCIPLED':
                    principled = node
                    break

            if principled:
                # Check if there is a mix color node connected already to the base color
                mix_node = None

                for link in links:
                    if link.to_node == principled and link.to_socket.name == 'Base Color':
                        if link.from_node.type == 'MIX_RGB':
                            mix_node = link.from_node
                            break

                if not mix_node:
                    # Create a mix color node
                    mix_node = nodes.new(type='ShaderNodeMixRGB')
                    mix_node.location = (principled.location.x - 300, principled.location.y)
                    mix_node.label = "Checker Mix"

                    # Check if there is already a texture node connected to the base principled shader 
                    original_connection = None
                    for link in list(links):  # Use list() to avoid modification during iteration
                        if link.to_node == principled and link.to_socket.name == 'Base Color':
                            original_connection = link
                            break

                    # If yes, disconnect it, move it to the left of the mix node and connect it to the mix node input A
                    if original_connection:
                        original_node = original_connection.from_node
                        original_socket = original_connection.from_socket
                        # Remove the original link
                        links.remove(original_connection)
                        # Move original node to the left
                        original_node.location = (mix_node.location.x - 300, original_node.location.y)
                        # Connect to mix node input A (Color1)
                        links.new(original_socket, mix_node.inputs['Color1'])

                    # Connect the mix node result to the base color input of the principled shader
                    links.new(mix_node.outputs['Color'], principled.inputs['Base Color'])

                    # Create a new image texture node, set the image to the default checker image
                    checker_tex = nodes.new(type='ShaderNodeTexImage')
                    checker_tex.location = (mix_node.location.x - 300, mix_node.location.y - 300)
                    checker_tex.image = checker_img
                    checker_tex.interpolation = 'Closest'  # For sharp checker pattern
                    checker_tex.label = "Checker Texture"

                    # Connect that new image texture node to the mix node input B
                    links.new(checker_tex.outputs['Color'], mix_node.inputs['Color2'])

                    # Create a new Vector Multiply node, connect the vector output to the vector input of the image texture node
                    vector_multiply = nodes.new(type='ShaderNodeVectorMath')
                    vector_multiply.operation = 'MULTIPLY'
                    vector_multiply.location = (checker_tex.location.x - 200, checker_tex.location.y)
                    vector_multiply.label = "Checker Scale"
                    # Set the second values of the vector input to the current value of chk_TextureSize
                    size = context.scene.chk_TextureSize
                    vector_multiply.inputs[1].default_value = (size, size, size)

                    links.new(vector_multiply.outputs['Vector'], checker_tex.inputs['Vector'])

                    # Create a new UV Map node, connect its UV output to the vector input of the vector multiply node
                    uv_node = nodes.new(type='ShaderNodeUVMap')
                    uv_node.location = (vector_multiply.location.x - 200, vector_multiply.location.y)
                    uv_node.label = "Checker UV"

                    links.new(uv_node.outputs['UV'], vector_multiply.inputs[0])

                    # Finally set the default Fac of the mix node to the current value of chk_mix_factor
                    mix_node.inputs['Fac'].default_value = context.scene.chk_mix_factor


def update_texture_size(context):
    """Update texture size for all checker setups."""
    mats = bpy.data.materials
    size = context.scene.chk_TextureSize
    
    for mat in mats:
        if mat.node_tree:
            nodes = mat.node_tree.nodes
            for node in nodes:
                if (node.type == 'VECT_MATH' and 
                    node.operation == 'MULTIPLY' and 
                    hasattr(node, 'label') and 
                    node.label == "Checker Scale"):
                    node.inputs[1].default_value = (size, size, size)


def update_mix_factor(context):
    """Update mix factor for all checker setups."""
    mats = bpy.data.materials
    factor = context.scene.chk_mix_factor
    
    for mat in mats:
        if mat.node_tree:
            nodes = mat.node_tree.nodes
            for node in nodes:
                if (node.type == 'MIX_RGB' and 
                    hasattr(node, 'label') and 
                    node.label == "Checker Mix"):
                    node.inputs['Fac'].default_value = factor


def apply_override(context, enable):
    """Apply or remove checker override."""
    if enable:
        # Find 3D viewport and save current shading mode if different from Material Preview
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                space_3d = area.spaces[0]
                current_shading = space_3d.shading.type
                if current_shading != 'MATERIAL':
                    context.scene.chk_original_shading = current_shading
                    space_3d.shading.type = 'MATERIAL'
                    # Force UI update
                    area.tag_redraw()
                break
        
        setup_checker_material(context)
    else:
        remove_checker_nodes()
        
        # Restore original shading mode if we had saved one
        if hasattr(context.scene, 'chk_original_shading'):
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces[0].shading.type = context.scene.chk_original_shading
                    # Force UI update
                    area.tag_redraw()
                    break
            del context.scene.chk_original_shading


def remove_checker_nodes():
    """Remove checker nodes and restore original connections."""
    mats = bpy.data.materials
    
    for mat in mats:
        if mat.node_tree:
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            principled = None
            
            # Find principled BSDF
            for node in nodes:
                if node.type == 'BSDF_PRINCIPLED':
                    principled = node
                    break
                    
            if not principled:
                continue
                
            # Find our checker mix node
            checker_mix = None
            for node in nodes:
                if (node.type == 'MIX_RGB' and 
                    hasattr(node, 'label') and 
                    node.label == "Checker Mix"):
                    checker_mix = node
                    break
                    
            if not checker_mix:
                continue
                
            # Find what was connected to Color1 (original texture)
            original_connection = None
            for link in links:
                if link.to_node == checker_mix and link.to_socket.name == 'Color1':
                    original_connection = link
                    break
            
            # Remove link from mix to principled
            for link in list(links):
                if link.from_node == checker_mix and link.to_node == principled and link.to_socket.name == 'Base Color':
                    links.remove(link)
                    break
                    
            # Restore original connection if it exists
            if original_connection:
                links.new(original_connection.from_socket, principled.inputs['Base Color'])
                
            # Remove all checker-related nodes
            nodes_to_remove = []
            
            for node in nodes:
                if hasattr(node, 'label') and node.label in ["Checker Mix", "Checker Texture", "Checker Scale", "Checker UV"]:
                    nodes_to_remove.append(node)
            
            for node in nodes_to_remove:
                nodes.remove(node)


# ------------------------------------------------------------------------
# Operators
# ------------------------------------------------------------------------

class CHK_OT_toggle_keymap(Operator):
    bl_idname = "chk.toggle_keymap"
    bl_label = "Toggle Checker (Keymap)"
    bl_description = "Enable/Disable checker override via keymap"

    def execute(self, context):
        # Toggle the boolean property
        context.scene.chk_use_checkered = not context.scene.chk_use_checkered
        
        # Show a brief report
        status = "enabled" if context.scene.chk_use_checkered else "disabled"
        self.report({'INFO'}, f"Checker overlay {status}")
        
        return {'FINISHED'}


class CHK_OT_toggle_keymap(Operator):
    bl_idname = "chk.toggle_keymap"
    bl_label = "Toggle Checker (Keymap)"
    bl_description = "Enable/Disable checker override via keymap"

    def execute(self, context):
        # Toggle the boolean property
        context.scene.chk_use_checkered = not context.scene.chk_use_checkered
        
        # Force refresh of all areas to update UI
        for area in context.screen.areas:
            area.tag_redraw()
        
        # Show a brief report
        status = "enabled" if context.scene.chk_use_checkered else "disabled"
        self.report({'INFO'}, f"Checker overlay {status}")
        
        return {'FINISHED'}


class CHK_OT_toggle(Operator):
    bl_idname = "chk.toggle"
    bl_label = "Toggle Checker"
    bl_description = "Enable/Disable checker override"

    def execute(self, context):
        enable = context.scene.chk_use_checkered
        apply_override(context, enable)
        return {'FINISHED'}


class CHK_OT_reset_size(Operator):
    bl_idname = "chk.reset_size"
    bl_label = "Reset Texture Size"
    bl_description = "Reset texture size to 1.0"

    def execute(self, context):
        context.scene.chk_TextureSize = 1.0
        return {'FINISHED'}


class CHK_OT_remove_node_and_links(Operator):
    bl_idname = "chk.remove"
    bl_label = "Remove Checker Nodes"
    bl_description = "Remove checker nodes from all materials"

    def execute(self, context):
        remove_checker_nodes()
        context.scene.chk_use_checkered = False
        
        # Also restore shading mode if we had saved one
        if hasattr(context.scene, 'chk_original_shading'):
            # Find 3D viewport to restore shading
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces[0].shading.type = context.scene.chk_original_shading
                    break
            del context.scene.chk_original_shading
            
        return {'FINISHED'}


# ------------------------------------------------------------------------
# UI
# ------------------------------------------------------------------------

def draw_in_header(self, context):
    layout = self.layout
    scn = context.scene
    row = layout.row(align=True)
    row.prop(scn, "chk_use_checkered", text="", icon='TEXTURE')


# Use side panel to allow modification of the texture
class CHK_PT_panel(Panel):
    bl_idname = "CHK_PT_panel"
    bl_label = "Checker Override"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Shading'

    def draw(self, context):
        layout = self.layout
        scn = context.scene
        layout.prop(scn, "chk_use_checkered")
        layout.prop(scn, "chk_image_path")
        layout.prop(scn, "chk_TextureSize")
        layout.prop(scn, "chk_mix_factor")
        layout.operator("chk.reset_size", text="Reset Texture Size")
        layout.operator("chk.remove", text="Remove Checker Nodes")


# ------------------------------------------------------------------------
# Register
# ------------------------------------------------------------------------

def update_toggle(self, context):
    # Make sure we're in a 3D viewport context
    for area in context.screen.areas:
        if area.type == 'VIEW_3D':
            with context.temp_override(area=area, space_data=area.spaces[0]):
                apply_override(context, self.chk_use_checkered)
            break
    else:
        # Fallback if no 3D viewport found
        apply_override(context, self.chk_use_checkered)


def update_texture_size_callback(self, context):
    update_texture_size(context)


def update_mix_factor_callback(self, context):
    update_mix_factor(context)


def register():
    bpy.utils.register_class(CHK_OT_toggle)
    bpy.utils.register_class(CHK_OT_reset_size)
    bpy.utils.register_class(CHK_PT_panel)
    bpy.utils.register_class(CHK_OT_remove_node_and_links)

    bpy.types.VIEW3D_HT_header.append(draw_in_header)

    bpy.types.Scene.chk_use_checkered = BoolProperty(
        name="Use Checker",
        description="Override all meshes with checker texture",
        default=False,
        update=update_toggle
    )
    bpy.types.Scene.chk_image_path = StringProperty(
        name="Custom Image",
        description="Path to custom image (optional)",
        subtype='FILE_PATH'
    )
    bpy.types.Scene.chk_TextureSize = FloatProperty(
        name="Texture Tiling",
        default=1.0,
        min=0.1,
        max=100.0,
        update=update_texture_size_callback
    )

    bpy.types.Scene.chk_mix_factor = FloatProperty(
        name="Mix Factor",
        description="Mix factor between original texture and checker",
        default=0.5,
        min=0.0,
        max=1.0,
        update=update_mix_factor_callback
    )


def unregister():
    # Remove keymaps
    for km, kmi in addon_keymaps:
        km.keymap_items.remove(kmi)
    addon_keymaps.clear()
    
    # Clean up any saved shading mode on unregister
    if hasattr(bpy.types.Scene, 'chk_original_shading'):
        del bpy.types.Scene.chk_original_shading
        
    del bpy.types.Scene.chk_image_path
    del bpy.types.Scene.chk_use_checkered
    del bpy.types.Scene.chk_TextureSize
    del bpy.types.Scene.chk_mix_factor

    bpy.types.VIEW3D_HT_header.remove(draw_in_header)
    bpy.utils.unregister_class(CHK_PT_panel)
    bpy.utils.unregister_class(CHK_OT_toggle_keymap)
    bpy.utils.unregister_class(CHK_OT_toggle)
    bpy.utils.unregister_class(CHK_OT_reset_size)
    bpy.utils.unregister_class(CHK_OT_remove_node_and_links)