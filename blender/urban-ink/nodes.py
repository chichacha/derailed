"""Editable Geometry Nodes linework, with palette assignments by attribute."""
import bpy

def int_compare_input(node, name):
    """Find the integer A/B socket on both old and new Compare layouts."""
    matches = [socket for socket in node.inputs
               if socket.name == name and socket.enabled
               and (socket.type == "INT" or socket.bl_idname.startswith("NodeSocketInt"))]
    if len(matches) != 1:
        raise RuntimeError(f"Cannot identify integer Compare socket {name!r}: "
                           f"{[(s.name, s.type, s.enabled) for s in node.inputs]}")
    return matches[0]


def add_ink_nodes(obj, cfg, materials):
    tree = bpy.data.node_groups.new("Urban Ink | procedural strokes", "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    radius = tree.interface.new_socket(name="Stroke Radius", in_out="INPUT", socket_type="NodeSocketFloat")
    radius.default_value = cfg.STROKE_RADIUS_M * cfg.SCALE
    radius.min_value = 0.00001

    def node(kind, label, x, y=0):
        n = tree.nodes.new(kind)
        n.label, n.location = label, (x, y)
        return n

    link = tree.links.new
    inp = node("NodeGroupInput", "Source rings", 0)
    curves = node("GeometryNodeMeshToCurve", "Closed building outlines", 220)
    circle = node("GeometryNodeCurvePrimitiveCircle", "Stroke profile", 220, -240)
    circle.inputs["Resolution"].default_value = 6
    tube = node("GeometryNodeCurveToMesh", "Render-ready ink", 450)
    link(inp.outputs["Geometry"], curves.inputs["Mesh"])
    link(inp.outputs["Stroke Radius"], circle.inputs["Radius"])
    link(curves.outputs["Curve"], tube.inputs["Curve"])
    link(circle.outputs["Curve"], tube.inputs["Profile Curve"])

    attr = node("GeometryNodeInputNamedAttribute", "Change rule here: group_area, group_compact, group_type, group_confetti, group_mono", 450, -330)
    attr.data_type = "INT"
    attr.inputs["Name"].default_value = f"group_{cfg.RULE}"
    previous = tube.outputs["Mesh"]
    for i, material in enumerate(materials):
        x = 700 + i * 230
        compare = node("FunctionNodeCompare", f"Colour group {i}", x, -270)
        compare.data_type = "INT"
        compare.operation = "EQUAL"
        # Older Blender versions expose all type-specific sockets, while
        # newer versions expose just the active A/B pair. Never use indices.
        link(attr.outputs["Attribute"], int_compare_input(compare, "A"))
        int_compare_input(compare, "B").default_value = i
        assign = node("GeometryNodeSetMaterial", material.name, x)
        assign.inputs["Material"].default_value = material
        link(previous, assign.inputs["Geometry"])
        link(compare.outputs["Result"], assign.inputs["Selection"])
        previous = assign.outputs["Geometry"]
    out = node("NodeGroupOutput", "Ink artwork", 700 + len(materials)*230)
    link(previous, out.inputs["Geometry"])
    modifier = obj.modifiers.new("Urban Ink | live strokes", "NODES")
    modifier.node_group = tree
    return modifier


def active_socket(sockets, name, kind):
    """Avoid version-specific socket positions (Random Value has typed pairs)."""
    matches = [s for s in sockets if s.name == name and s.type == kind and s.enabled]
    if len(matches) != 1:
        raise RuntimeError(f"Cannot identify {name} ({kind}) on {[(s.name,s.type) for s in sockets]}")
    return matches[0]


def add_building_nodes(obj, cfg, materials):
    tree = bpy.data.node_groups.new("Urban Forms | procedural buildings", "GeometryNodeTree")

    def socket(name, kind, default=None, minimum=None):
        s = tree.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
        if default is not None:
            s.default_value = default
        if minimum is not None:
            s.min_value = minimum
        return s

    socket("Geometry", "NodeSocketGeometry")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    socket("Min Height (m)", "NodeSocketFloat", cfg.MIN_HEIGHT_M, 0)
    socket("Max Height (m)", "NodeSocketFloat", cfg.MAX_HEIGHT_M, 0)
    socket("Height Seed", "NodeSocketInt", cfg.HEIGHT_SEED)
    socket("Colour Attribute", "NodeSocketString", f"group_{cfg.RULE}")
    for i, material in enumerate(materials):
        # Also register the original palette on the source object so its
        # shader materials are accessible in Material Properties / Shading.
        obj.data.materials.append(material)
        socket(f"Palette {i+1:02d}", "NodeSocketMaterial", material)

    def node(kind, label, x, y=0):
        n = tree.nodes.new(kind)
        n.label, n.location = label, (x,y)
        return n

    link = tree.links.new
    inp = node("NodeGroupInput", "Artist controls", 0)
    building_id = node("GeometryNodeInputNamedAttribute", "Stable building ID", 0, -300)
    building_id.data_type = "INT"
    building_id.inputs["Name"].default_value = "building_id"
    random = node("FunctionNodeRandomValue", "One random height per building (m)", 240, -190)
    random.data_type = "FLOAT"
    link(inp.outputs["Min Height (m)"], active_socket(random.inputs, "Min", "VALUE"))
    link(inp.outputs["Max Height (m)"], active_socket(random.inputs, "Max", "VALUE"))
    link(inp.outputs["Height Seed"], random.inputs["Seed"])
    link(building_id.outputs["Attribute"], random.inputs["ID"])
    units = node("ShaderNodeMath", "Metres to Blender units", 475, -190)
    units.operation = "MULTIPLY"
    units.inputs[1].default_value = cfg.SCALE
    link(active_socket(random.outputs, "Value", "VALUE"), units.inputs[0])
    extrude = node("GeometryNodeExtrudeMesh", "Extrude connected footprint faces", 690)
    extrude.mode = "FACES"
    extrude.inputs["Individual"].default_value = False
    extrude.inputs["Offset"].default_value = (0,0,0)
    link(inp.outputs["Geometry"], extrude.inputs["Mesh"])
    link(units.outputs[0], extrude.inputs["Offset Scale"])

    attr = node("GeometryNodeInputNamedAttribute", "Palette group on each building", 690, -390)
    attr.data_type = "INT"
    link(inp.outputs["Colour Attribute"], attr.inputs["Name"])
    previous = extrude.outputs["Mesh"]
    for i, material in enumerate(materials):
        x = 950 + i*230
        compare = node("FunctionNodeCompare", f"Colour group {i}", x, -270)
        compare.data_type = "INT"
        compare.operation = "EQUAL"
        link(attr.outputs["Attribute"], int_compare_input(compare,"A"))
        int_compare_input(compare,"B").default_value = i
        assign = node("GeometryNodeSetMaterial", material.name, x)
        link(inp.outputs[f"Palette {i+1:02d}"], assign.inputs["Material"])
        link(previous, assign.inputs["Geometry"])
        link(compare.outputs["Result"], assign.inputs["Selection"])
        previous = assign.outputs["Geometry"]
    out = node("NodeGroupOutput", "Miniature city", 950+len(materials)*230)
    link(previous, out.inputs["Geometry"])
    modifier = obj.modifiers.new("Urban Forms | live buildings", "NODES")
    modifier.node_group = tree
    return modifier
