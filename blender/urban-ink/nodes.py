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
