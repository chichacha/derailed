"""Seeded positions and orientations, rendered as Geometry Nodes instances."""
import math
import random
from collections import defaultdict
import bpy
from mathutils import Vector
from donut_surface import TAU

def sample(surface, cfg, colours):
    rng = random.Random(cfg.SEED + 77)
    # A spatial hash reduces candidate checks and avoids obvious piling.
    spacing = cfg.SPRINKLE_RADIUS*2.8
    cells = defaultdict(list)
    points, rotations, scales, groups, pearls = [], [], [], [], []
    attempts = 0
    while len(points)<cfg.SPRINKLE_COUNT and attempts<cfg.SPRINKLE_COUNT*80:
        attempts += 1
        u = rng.uniform(0, TAU)
        v = rng.uniform(.25, math.pi-.25)
        # Sample roughly by torus surface area, not uniformly in parameter space.
        weight = (cfg.MAJOR_RADIUS+cfg.MINOR_RADIUS*math.cos(v))/(cfg.MAJOR_RADIUS+cfg.MINOR_RADIUS)
        if rng.random()>weight:
            continue
        lo, hi = surface.bounds(u)
        if not lo+.11 < v < hi-.11:
            continue
        n = surface.normal(u,v)
        p = surface.point(u,v,True)+n*(cfg.SPRINKLE_RADIUS*.72)
        key = tuple(math.floor(component/spacing) for component in p)
        if any((p-q).length<spacing
               for dx in (-1,0,1) for dy in (-1,0,1) for dz in (-1,0,1)
               for q in cells[(key[0]+dx,key[1]+dy,key[2]+dz)]):
            continue
        cells[key].append(p)
        points.append(p)
        tangent = n.cross(Vector((0,0,1)))
        if tangent.length < .001:
            tangent = n.cross(Vector((1,0,0)))
        tangent.normalize()
        bitangent = n.cross(tangent).normalized()
        angle = rng.uniform(0, TAU)
        direction = math.cos(angle)*tangent + math.sin(angle)*bitangent
        rotations.append(direction.to_track_quat("Z","Y").to_euler())
        pearl = cfg.SPRINKLE_STYLE=="pearls" or (cfg.SPRINKLE_STYLE=="mixed" and rng.random()<.13)
        pearls.append(pearl)
        scale = rng.uniform(.8,1.18)
        scales.append((scale,scale,scale))
        groups.append(int(u/TAU*colours)%colours if cfg.COLOUR_RULE=="bands" else rng.randrange(colours))
    return points, rotations, scales, groups, pearls

def build(scene, surface, cfg, materials):
    points, rotations, scales, groups, pearls = sample(surface,cfg,len(materials))
    mesh = bpy.data.meshes.new("Donut | candy placement points")
    mesh.from_pydata(points,[],[])
    mesh.update()
    for name,datatype,prop,values in [
        ("candy_rotation","FLOAT_VECTOR","vector", [x for rot in rotations for x in rot]),
        ("candy_scale","FLOAT_VECTOR","vector",[x for scale in scales for x in scale]),
        ("candy_group","INT","value",groups),
        ("candy_pearl","BOOLEAN","value",pearls)
    ]:
        attr = mesh.attributes.new(name,datatype,"POINT")
        attr.data.foreach_set(prop,values)
    obj = bpy.data.objects.new("03 | Procedural sprinkles",mesh)
    scene.collection.objects.link(obj)
    build_nodes(obj,cfg,materials)
    return obj,len(points)

def build_nodes(obj,cfg,materials):
    tree = bpy.data.node_groups.new("Donut | candy instancing", "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    def node(kind,label,x,y=0):
        n=tree.nodes.new(kind); n.label=label; n.location=(x,y); return n
    link=tree.links.new
    inp=node("NodeGroupInput","Seeded surface points",0,400)
    sphere=node("GeometryNodeMeshUVSphere","Pearl / base for rod",0,-160)
    sphere.inputs["Segments"].default_value=12
    sphere.inputs["Rings"].default_value=8
    sphere.inputs["Radius"].default_value=cfg.SPRINKLE_RADIUS
    # Stretch the hemispheres apart along local Z to create a capsule.
    pos=node("GeometryNodeInputPosition","Local sphere position",0,-430)
    sep=node("ShaderNodeSeparateXYZ","Local Z",190,-430)
    sign=node("ShaderNodeMath","Hemisphere sign",380,-430); sign.operation="SIGN"
    length=node("ShaderNodeMath","Half-length",570,-430); length.operation="MULTIPLY"
    length.inputs[1].default_value=cfg.SPRINKLE_HALF_LENGTH
    vec=node("ShaderNodeCombineXYZ","Capsule offset",760,-430)
    rod=node("GeometryNodeSetPosition","Candy rod",970,-180)
    link(pos.outputs["Position"],sep.inputs[0]);link(sep.outputs["Z"],sign.inputs[0])
    link(sign.outputs[0],length.inputs[0]);link(length.outputs[0],vec.inputs["Z"])
    link(sphere.outputs["Mesh"],rod.inputs["Geometry"]);link(vec.outputs[0],rod.inputs["Offset"])

    def attr(name,kind,x,y):
        n=node("GeometryNodeInputNamedAttribute",name,x,y);n.data_type=kind;n.inputs["Name"].default_value=name;return n.outputs["Attribute"]
    rot=attr("candy_rotation","FLOAT_VECTOR",0,150)
    scale=attr("candy_scale","FLOAT_VECTOR",210,150)
    group=attr("candy_group","INT",420,150)
    pearl=attr("candy_pearl","BOOLEAN",630,150)
    not_pearl=node("FunctionNodeBooleanMath","Rod selection",850,150);not_pearl.operation="NOT";link(pearl,not_pearl.inputs[0])
    join=node("GeometryNodeJoinGeometry","All candy instances",2050,400)
    smooth_pearls=node("GeometryNodeSetShadeSmooth","Smooth pearls",900,-730)
    smooth_rods=node("GeometryNodeSetShadeSmooth","Smooth rods",1100,-730)
    link(sphere.outputs["Mesh"],smooth_pearls.inputs["Geometry"])
    link(rod.outputs["Geometry"],smooth_rods.inputs["Geometry"])
    for i,mat in enumerate(materials):
        y=400-i*680
        compare=node("FunctionNodeCompare",f"Palette group {i}",1300,y)
        compare.data_type="INT";compare.operation="EQUAL"
        # Blender 4.x exposes inactive sockets as well; newer versions may
        # expose only the active pair. Resolve the active integer sockets.
        a = next(s for s in compare.inputs if s.name == "A" and s.type == "INT")
        b = next(s for s in compare.inputs if s.name == "B" and s.type == "INT")
        link(group, a)
        b.default_value = i
        for j,(source,shape) in enumerate([(smooth_pearls.outputs["Geometry"],pearl),(smooth_rods.outputs["Geometry"],not_pearl.outputs[0])]):
            yy=y-j*320
            both=node("FunctionNodeBooleanMath","Group and shape",1510,yy);both.operation="AND"
            link(compare.outputs[0],both.inputs[0]);link(shape,both.inputs[1])
            matnode=node("GeometryNodeSetMaterial","Candy material",1510,yy-145)
            link(source,matnode.inputs["Geometry"]);matnode.inputs["Material"].default_value=mat
            inst=node("GeometryNodeInstanceOnPoints","Candy instances",1750,yy)
            link(inp.outputs["Geometry"],inst.inputs["Points"]);link(both.outputs[0],inst.inputs["Selection"])
            link(matnode.outputs["Geometry"],inst.inputs["Instance"]);link(rot,inst.inputs["Rotation"]);link(scale,inst.inputs["Scale"])
            link(inst.outputs["Instances"],join.inputs["Geometry"])
    out=node("NodeGroupOutput","Decorated donut",2270,400);link(join.outputs["Geometry"],out.inputs["Geometry"])
    modifier=obj.modifiers.new("Donut | live candy geometry","NODES");modifier.node_group=tree
