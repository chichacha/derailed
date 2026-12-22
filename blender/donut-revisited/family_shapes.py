"""Reusable procedural donut forms. All dimensions are artistic Blender units.

Meshes are sampled parametric surfaces, not simulated baking or dough physics.
The original donut_surface.py remains the reference for a classic yeast ring.
"""
import math
from mathutils import Vector
import bpy
import donut_surface, dough, materials

TAU = math.tau

RECIPES = {
    "glazed_ring": ("Glazed ring", "Raised yeast ring"),
    "french_cruller": ("French cruller", "Fluted choux ring"),
    "jelly_filled": ("Jelly-filled", "Powdered + raspberry"),
    "old_fashioned": ("Old-fashioned", "Craggy cake ring"),
    "maple_bar": ("Maple bar", "Elongated yeast dough"),
    "twist": ("Glazed twist", "Two twisted strands"),
}


def mesh_object(scene, name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    return obj


def baked_material(name, glazed=False, powdered=False, cake=False):
    """Vary the shared dough's colour ramp and surface finish."""
    mat = materials.dough()
    mat.name = name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    ramp = next(n for n in nodes if n.type == "VALTORGB")
    ramp.color_ramp.elements[0].color = materials.linear_rgba("#70310F" if cake else "#A65B23")
    ramp.color_ramp.elements[1].color = materials.linear_rgba("#CF934B" if cake else "#EAB36D")
    bsdf.inputs["Roughness"].default_value = .32 if glazed else .65
    bsdf.inputs["Coat Weight"].default_value = .30 if glazed else .02
    bsdf.inputs["Coat Roughness"].default_value = .30
    if powdered:
        coords = next(n for n in nodes if n.type == "TEX_COORD")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 34
        noise.inputs["Detail"].default_value = 2
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        sugar = nodes.new("ShaderNodeValToRGB")
        sugar.color_ramp.elements[0].position = .25
        sugar.color_ramp.elements[0].color = (0,0,0,1)
        sugar.color_ramp.elements[1].position = .53
        sugar.color_ramp.elements[1].color = (1,1,1,1)
        links.new(noise.outputs["Fac"], sugar.inputs["Fac"])
        mix = nodes.new("ShaderNodeMixRGB")
        mix.inputs[2].default_value = materials.linear_rgba("#FFF4E4")
        links.new(sugar.outputs["Color"], mix.inputs[0])
        links.new(ramp.outputs["Color"], mix.inputs[1])
        links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = .82
    return mat


class FlutedRing(donut_surface.DonutSurface):
    """French cruller: angled periodic ridges swept around a torus."""
    def point(self, u, v, icing=False):
        # Twelve diagonally winding ridges; sharper troughs than crests.
        phase = self.cfg.CRULLER_FLUTES*u - 2*v
        wave = math.cos(phase + .10*math.sin(3*u+self.phase[0]))
        ridge = self.cfg.CRULLER_DEPTH*(wave + .25*math.cos(2*phase))
        tube = self.cfg.MINOR_RADIUS + ridge + .012*math.sin(5*u+v+self.phase[1])
        r = self.cfg.MAJOR_RADIUS + tube*math.cos(v)
        return Vector((r*math.cos(u), r*math.sin(u),
                       .59 + .90*tube*math.sin(v)))


class CraggyRing(donut_surface.DonutSurface):
    """Old-fashioned cake ring: an uneven outer crown and recessed seam."""
    def point(self, u, v, icing=False):
        phase = self.phase
        scallop = .055*math.cos(9*u+phase[0]) + .035*math.sin(15*u+phase[1])
        # A deliberately broken annular crease on the upper shoulder.
        centre = .98 + .14*math.sin(9*u+phase[2])
        delta = math.atan2(math.sin(v-centre),math.cos(v-centre))
        groove = .16*math.exp(-.5*(delta/.115)**2)*(.75+.25*math.cos(7*u))
        tube = self.cfg.MINOR_RADIUS + scallop*(.6+.4*math.cos(v)) - groove
        tube += .018*math.sin(23*u+5*v+phase[3])
        r = self.cfg.MAJOR_RADIUS + tube*math.cos(v)
        return Vector((r*math.cos(u), r*math.sin(u),
                       .49 + .76*tube*math.sin(v)))


def bun_point(u, theta, seed, bar=False, frosting=False):
    """Closed round bun or rounded superellipse bar, measured from its centre."""
    a = math.sin(theta)
    c = math.cos(theta)
    phase = (seed % 997)*.017
    if bar:
        # A rounded rectangle outline, long in X, with softly rounded top.
        p = .48
        x = 1.52*math.copysign(abs(math.cos(u))**p, math.cos(u))
        y = .68*math.copysign(abs(math.sin(u))**p, math.sin(u))
        scale = a**.53
        x, y = x*scale, y*scale
        z = .49 + .43*c
        if frosting:
            return Vector((x*1.018, y*1.025, z+.035))
    else:
        dimple_u = -math.pi/3
        du = math.atan2(math.sin(u-dimple_u),math.cos(u-dimple_u))
        dimple = .13*math.exp(-.5*((du/.16)**2+((theta-.99)/.18)**2))
        r = (1.22*(a**.83)-dimple)*(1+.025*math.sin(5*u+phase)*a)
        x,y = r*math.cos(u),r*math.sin(u)
        z = .57+.52*c - .07*math.exp(-.5*((du/.16)**2+((theta-.99)/.18)**2))
    return Vector((x,y,z))


def bun_mesh(scene, name, seed, mat, bar=False, frosting=False):
    nu, nv = 144, 48
    # Unique pole(s), rather than degenerate duplicate pole vertices.
    vertices = [bun_point(0,0,seed,bar,frosting)]
    for j in range(1,nv+1 if frosting else nv):
        for i in range(nu):
            u = TAU*i/nu
            limit = 1.27+.075*math.sin(7*u+seed*.01) if frosting else math.pi
            vertices.append(bun_point(u,limit*j/nv,seed,bar,frosting))
    rings = nv if frosting else nv-1
    faces = [(0,1+i,1+(i+1)%nu) for i in range(nu)]
    for j in range(rings-1):
        k = 1+j*nu
        faces.extend((k+i,k+nu+i,k+nu+(i+1)%nu,k+(i+1)%nu) for i in range(nu))
    if not frosting:
        end = len(vertices)
        vertices.append(bun_point(0,math.pi,seed,bar,frosting))
        k = 1+(rings-1)*nu
        faces.extend((k+i,end,k+(i+1)%nu) for i in range(nu))
    # The north-to-south parametrization above has outward-facing normals.
    obj = mesh_object(scene,name,vertices,faces,mat)
    if frosting:
        solid = obj.modifiers.new("Maple icing thickness","SOLIDIFY")
        solid.thickness = .027
        solid.offset = -1
    return obj


def jam_mark(scene,seed):
    """A small exposed jam plug at the stylized indentation."""
    mat, bsdf = materials.base("Raspberry | exposed jam","#A21638",.24)
    bsdf.inputs["Coat Weight"].default_value = .26
    centre = bun_point(-math.pi/3,.99,seed)
    # A small irregular dome, sitting on the upper-side indentation.
    obj = bun_mesh(scene,"Visible jam plug",seed,mat)
    # Replace the generic bun mesh coordinates by a shallow elongated dome.
    for v in obj.data.vertices:
        v.co.x *= .14
        v.co.y *= .12
        v.co.z = (v.co.z-.57)*.19
    obj.location = centre + Vector((.026,-.023,.027))
    return obj


def twisted_strand(scene, name, phase, seed, mat, turns):
    """One capped tubular helix; two such sweeps form the bakery twist."""
    steps, sides = 100, 32
    def centre(t):
        angle = turns*TAU*t+phase
        taper = math.sin(math.pi*t)**.48
        return Vector((2.65*(t-.5), .26*taper*math.cos(angle),
                       .40+.22*taper*math.sin(angle)))
    vertices = [centre(0)]
    for j in range(1,steps):
        t = j/steps
        p = centre(t)
        tangent = (centre(min(1,t+.001))-centre(max(0,t-.001))).normalized()
        normal = tangent.cross(Vector((0,0,1))).normalized()
        binormal = tangent.cross(normal)
        rad = .34*min(1,math.sin(math.pi*t)**.30)
        for i in range(sides):
            a = TAU*i/sides
            r = rad*(1+.025*math.sin(9*t+3*a+seed*.01))
            vertices.append(p+r*(math.cos(a)*normal+math.sin(a)*binormal))
    faces = [(0,1+(i+1)%sides,1+i) for i in range(sides)]
    for j in range(steps-2):
        k=1+j*sides
        faces.extend((k+i,k+(i+1)%sides,k+sides+(i+1)%sides,k+sides+i) for i in range(sides))
    end=len(vertices)
    vertices.append(centre(1))
    k=1+(steps-2)*sides
    faces.extend((k+i,k+(i+1)%sides,end) for i in range(sides))
    return mesh_object(scene,name,vertices,faces,mat)


def build_shape(scene, kind, cfg):
    """Return an editable list of components; all originate near (0,0,0)."""
    if kind == "glazed_ring":
        return [dough.build(scene,donut_surface.DonutSurface(cfg),
                            baked_material("Classic | sugar glaze",glazed=True))]
    if kind == "french_cruller":
        cfg.MAJOR_RADIUS, cfg.MINOR_RADIUS = .88,.53
        return [dough.build(scene,FlutedRing(cfg),
                            baked_material("Cruller | honey glaze",glazed=True),nu=288,nv=80)]
    if kind == "old_fashioned":
        cfg.MAJOR_RADIUS, cfg.MINOR_RADIUS = .87,.56
        surface = CraggyRing(cfg)
        mat = baked_material("Cake | glazed crust",glazed=True,cake=True)
        obj = dough.build(scene,surface,mat,nu=288,nv=80)
        # Dark caramelized crease follows the actual sampled depression.
        attr = obj.data.attributes.new("crust_crease","FLOAT","POINT")
        weights = []
        for i in range(288):
            u = TAU*i/288
            centre = .98 + .14*math.sin(9*u+surface.phase[2])
            for j in range(80):
                v = TAU*j/80
                delta = math.atan2(math.sin(v-centre),math.cos(v-centre))
                weights.append(.85*math.exp(-.5*(delta/.12)**2))
        attr.data.foreach_set("value",weights)
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        crease = nodes.new("ShaderNodeAttribute")
        crease.attribute_name = "crust_crease"
        ramp = next(n for n in nodes if n.type=="VALTORGB")
        mix = nodes.new("ShaderNodeMixRGB")
        mix.inputs[2].default_value = materials.linear_rgba("#844016")
        links.new(crease.outputs["Fac"],mix.inputs[0])
        links.new(ramp.outputs["Color"],mix.inputs[1])
        links.new(mix.outputs[0],nodes.get("Principled BSDF").inputs["Base Color"])
        return [obj]
    if kind == "jelly_filled":
        bun = bun_mesh(scene,"Round filled dough",cfg.SEED,baked_material("Filled | powdered sugar",powdered=True))
        return [bun,jam_mark(scene,cfg.SEED)]
    if kind == "maple_bar":
        bun = bun_mesh(scene,"Rounded bar dough",cfg.SEED,baked_material("Bar | raised yeast"),bar=True)
        glaze = bun_mesh(scene,"Maple frosting",cfg.SEED,
                         materials.icing({"icing":"#B77D47"}),bar=True,frosting=True)
        return [bun,glaze]
    if kind == "twist":
        mat = baked_material("Twist | sugar glaze",glazed=True)
        return [twisted_strand(scene,"Dough strand A",0,cfg.SEED,mat,cfg.TWIST_TURNS),
                twisted_strand(scene,"Dough strand B",math.pi,cfg.SEED,mat,cfg.TWIST_TURNS)]
    raise ValueError(f"Unknown shape: {kind}")
