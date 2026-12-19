"""Isolated scene, orthographic crop, palette background and optional output."""
import bpy
from materials import mesh_ink

def new_scene():
    # Preserve existing scenes. Each build gets a fresh, separate scene.
    scene = bpy.data.scenes.new("DERAILED | Urban Ink")
    if bpy.context.window:
        bpy.context.window.scene = scene
    return scene

def setup(scene, cfg, palette):
    cx, cy = (v*cfg.SCALE for v in cfg.CENTER_M)
    extent = cfg.CROP_M * cfg.SCALE
    z = max(10, extent)
    camera_data = bpy.data.cameras.new("Urban Ink | orthographic")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent
    camera_data.clip_end = max(1000, z*4)
    cam = bpy.data.objects.new("Urban Ink | camera", camera_data)
    scene.collection.objects.link(cam)
    cam.location = (cx, cy, z)
    cam.rotation_euler = (0, 0, 0)  # looks down local -Z, north is up
    scene.camera = cam

    bg = bpy.data.meshes.new("Urban Ink | paper")
    half = extent
    bg.from_pydata([(cx-half,cy-half,-1),(cx+half,cy-half,-1),
                    (cx+half,cy+half,-1),(cx-half,cy+half,-1)], [], [(0,1,2,3)])
    bg.update()
    bg_obj = bpy.data.objects.new("Urban Ink | paper", bg)
    scene.collection.objects.link(bg_obj)
    bg.materials.append(mesh_ink("Urban Ink | background", palette["bg"]))

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.resolution_x = scene.render.resolution_y = cfg.RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.frame_set(1)
