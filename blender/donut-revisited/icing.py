"""Draped icing: the cross-section limits change around the donut."""
import bpy
from donut_surface import TAU

def build(scene, surface, material, nu=240, nv=44):
    vertices = []
    for i in range(nu):
        u = TAU*i/nu
        lo, hi = surface.bounds(u)
        for j in range(nv+1):
            v = lo + (hi-lo)*j/nv
            vertices.append(surface.point(u, v, True))
    stride = nv+1
    faces = [(i*stride+j, ((i+1)%nu)*stride+j, ((i+1)%nu)*stride+j+1, i*stride+j+1)
             for i in range(nu) for j in range(nv)]
    mesh = bpy.data.meshes.new("Donut | icing surface")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("02 | Flowing icing", mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    thickness = obj.modifiers.new("Icing thickness", "SOLIDIFY")
    thickness.thickness = .034
    thickness.offset = -1
    bevel = obj.modifiers.new("Rounded icing edge", "BEVEL")
    bevel.width = .012
    bevel.segments = 3
    return obj
