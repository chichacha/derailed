"""One closed mesh from the parametric torus."""
import bpy
from donut_surface import TAU

def build(scene, surface, material, nu=192, nv=64):
    vertices = [surface.point(TAU*i/nu, TAU*j/nv) for i in range(nu) for j in range(nv)]
    faces = [(i*nv+j, ((i+1)%nu)*nv+j, ((i+1)%nu)*nv+(j+1)%nv, i*nv+(j+1)%nv)
             for i in range(nu) for j in range(nv)]
    mesh = bpy.data.meshes.new("Donut | dough surface")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("01 | Baked dough", mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return obj
