# Blender - Checkered Map Shading

Adds a new texture into all material shader graph with a checkered map to see if some UV shells are stretched.

## Features

- Toggle a global **checkered shading mode** from the 3D Viewport header  
- Preserves original material connections and restores them when disabled  
- Adjust **Texture Tiling** (UV scale) per scene  
- Control **Mix Factor** to blend between original textures and checker map  
- Option to use a **custom image** instead of the default checker grid  
- One-click **Reset Texture Size** and **Remove Checker Nodes**  
- Automatically switches viewport shading to *Material Preview* when enabled and restores the previous shading mode when disabled

## Installation

1. Download the zip file from the [latest release](https://github.com/Javelin-prog/Blender_LOD_View_Switcher/releases/tag/stable-release)
2. Open Blender
3. Go to `Edit` > `Preferences` > `Add-ons` > `drop-down arrow` 
4. Click `Install...` and select the ZIP file you downloaded
5. Enable the addon by checking the box

::: primary
3 - 4 alternative. directly **drag and drop** the .zip file into blender window
:::

## location 

`3D Viewport` > `Top Header` > `Checkered Icon`  

## Usage

::: danger
**you need to have a least one material** tied to the object otherwise the shading node replacement will not work
:::

1. Enable the add-on in Blender preferences  
2. In the **3D Viewport header**, click the checker icon to toggle overlay  
3. Or open the **Side Panel (`N` key) → Checkered Map tab** for detailed settings:  
   - **Custom Image**: Replace the default checker with your own texture  
   - **Texture Tiling**: Control the density of the checker pattern  
   - **Mix Factor**: Blend between original materials and checker overlay  
   - **Reset Texture Size**: Reset tiling back to `1.0`  
   - **Remove Checker Nodes**: Clean up all checker-related nodes and restore original connections (same as deactivating)


## UV editing Usage
- the image should be immediatly recognized to be also used in the texture 2D viewer


## Notes

- This add-on does **not** permanently modify materials — all connections are restored when the overlay is disabled or removed  
- Works best in **Material Preview mode**; enabling the checker will auto-switch shading if necessary  
- Designed for quick **UV stretching checks** — not for final rendering  

## License

MIT License
