"""Construct one source mesh: connected rings, attributes, no invented heights."""
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from urban_data import stable_hash

def build_source(scene, rings, cfg):
    verts, edges, indices, area, compactness = [], [], [], [], []
    groups = {key: [] for key in ("area","compact","type","confetti","mono")}
    for ring, feature, values in rings:
        start = len(verts)
        n = len(ring)
        verts.extend((x * cfg.SCALE, y * cfg.SCALE, 0) for x, y in ring)
        edges.extend((start+i, start+(i+1)%n) for i in range(n))
        indices.extend([values[cfg.RULE]] * n)
        area.extend([feature["area_m2"]] * n)
        compactness.extend([feature["compactness"]] * n)
        for key in groups:
            groups[key].extend([values[key]] * n)
    mesh = bpy.data.meshes.new("Urban Ink | source rings")
    mesh.from_pydata(verts, edges, [])
    mesh.update()
    for name, datatype, values in [
        ("ink_group", "INT", indices), ("area_m2", "FLOAT", area),
        ("compactness", "FLOAT", compactness),
        *((f"group_{key}", "INT", value) for key, value in groups.items())
    ]:
        attribute = mesh.attributes.new(name, datatype, "POINT")
        attribute.data.foreach_set("value", values)
    obj = bpy.data.objects.new("Urban Ink | footprint outlines", mesh)
    scene.collection.objects.link(obj)
    return obj

def inside_ring(point, ring):
    """2D ray crossing; CDT triangle centroids never lie on a boundary."""
    x, y = point
    inside = False
    for i, (ax, ay) in enumerate(ring):
        bx, by = ring[(i+1) % len(ring)]
        if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
            inside = not inside
    return inside


def triangulate_polygon(poly, scale):
    """Constrained triangulation; retain triangles inside outer minus holes."""
    vertices, edges = [], []
    for ring in poly:
        start = len(vertices)
        vertices.extend(Vector((x*scale, y*scale)) for x,y in ring)
        edges.extend((start+i, start+(i+1)%len(ring)) for i in range(len(ring)))
    # Constraints prevent triangles crossing an outline or courtyard boundary.
    # Full CDT triangulates the convex hull; centroid test removes exterior/holes.
    points, _, triangles, *_ = delaunay_2d_cdt(vertices, edges, [], 0, 1e-7)
    rings = [[(x*scale,y*scale) for x,y in ring] for ring in poly]
    faces = []
    for triangle in triangles:
        if len(triangle) != 3:
            raise RuntimeError("Expected triangular CDT output")
        a,b,c = (points[i] for i in triangle)
        center = (a+b+c)/3
        if not inside_ring(center, rings[0]) or any(inside_ring(center,r) for r in rings[1:]):
            continue
        signed = (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)
        if abs(signed) > 1e-14:
            faces.append(tuple(triangle) if signed > 0 else tuple(reversed(triangle)))
    if not faces:
        raise ValueError("No filled faces after footprint triangulation")
    # Drop unreferenced CDT vertices, so the source is a genuine face mesh.
    used = sorted({i for face in faces for i in face})
    remap = {old: new for new,old in enumerate(used)}
    return [(points[i].x,points[i].y,0) for i in used], [tuple(remap[i] for i in face) for face in faces]


def build_buildings(scene, polygons, cfg):
    vertices, faces = [], []
    fields = {key: [] for key in ("building_id", "area_m2", "compactness",
                                   "group_area", "group_compact", "group_type",
                                   "group_confetti", "group_mono")}
    for poly, feature, values in polygons:
        try:
            pv, pf = triangulate_polygon(poly, cfg.SCALE)
        except ValueError as exc:
            raise ValueError(f"Cannot fill footprint {feature['id']}: {exc}") from exc
        start = len(vertices)
        vertices.extend(pv)
        faces.extend(tuple(i+start for i in face) for face in pf)
        # All faces, and all polygon parts of the same building, share ID.
        attrs = dict(building_id=stable_hash(str(feature["id"])) & 0x7fffffff,
                     area_m2=feature["area_m2"], compactness=feature["compactness"],
                     **{f"group_{key}": value for key,value in values.items()})
        for name, value in attrs.items():
            fields[name].extend([value]*len(pf))
    mesh = bpy.data.meshes.new("Urban Forms | filled footprints")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for name, values in fields.items():
        kind = "FLOAT" if name in ("area_m2", "compactness") else "INT"
        attr = mesh.attributes.new(name, kind, "FACE")
        attr.data.foreach_set("value", values)
    obj = bpy.data.objects.new("Urban Forms | buildings", mesh)
    scene.collection.objects.link(obj)
    return obj
