"""Construct one source mesh: connected rings, attributes, no invented heights."""
import bpy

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
