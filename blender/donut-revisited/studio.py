"""A clean square Cycles still setup, independent of existing scenes."""
import math
import bpy
from mathutils import Vector
from materials import base

def new_scene():
    scene = bpy.data.scenes.new("DERAILED | Donut Revisited")
    if bpy.context.window:
        bpy.context.window.scene = scene
    return scene

def aim(obj,target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def area(scene,name,location,energy,size,colour,target):
    light = bpy.data.lights.new(name,"AREA")
    light.energy=energy;light.shape="DISK";light.size=size;light.color=colour
    obj=bpy.data.objects.new(name,light);scene.collection.objects.link(obj)
    obj.location=location;aim(obj,target)
    return obj

def setup(scene,cfg,palette,ground_z):
    floor_mat,_=base("Donut | studio background",palette["background"],.76)
    mesh=bpy.data.meshes.new("Donut | backdrop")
    mesh.from_pydata([(-100,-100,ground_z),(100,-100,ground_z),(100,100,ground_z),(-100,100,ground_z)],[],[(0,1,2,3)])
    mesh.update()
    floor=bpy.data.objects.new("Studio | ground",mesh);scene.collection.objects.link(floor)
    mesh.materials.append(floor_mat)
    camera=bpy.data.cameras.new("Donut | portrait camera")
    camera.type="ORTHO";camera.ortho_scale=4.2
    obj=bpy.data.objects.new("Studio | camera",camera);scene.collection.objects.link(obj)
    a=math.radians(cfg.CAMERA_AZIMUTH);e=math.radians(cfg.CAMERA_ELEVATION);dist=7
    obj.location=(dist*math.cos(e)*math.cos(a),dist*math.cos(e)*math.sin(a),.34+dist*math.sin(e))
    aim(obj,(0,0,.34));scene.camera=obj
    area(scene,"Studio | key",(-3,-4,6),600,4,(1,.88,.85),(0,0,.4))
    area(scene,"Studio | fill",(4,-1,4),260,3,(.80,.91,1),(0,0,.4))
    area(scene,"Studio | rim",(0,4,4),440,3,(1,.96,.86),(0,0,.4))
    world=bpy.data.worlds.new("Donut | world");world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    scene.render.engine="CYCLES"
    scene.cycles.samples=cfg.CYCLES_SAMPLES
    scene.cycles.use_denoising=cfg.DENOISE
    scene.render.resolution_x=scene.render.resolution_y=cfg.RESOLUTION
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX"
    scene.frame_set(1)
