"""Donut Family — editable knolling plate of six procedural bakery forms.

Run in Blender's Text Editor. Change SHAPES to choose the family members.
"""
import importlib
import math
import sys
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector

# Art direction
SHAPES = ["glazed_ring", "french_cruller", "jelly_filled",
          "old_fashioned", "maple_bar", "twist"]
SEED = 20261219
CRULLER_FLUTES = 12            # number of flutes around the ring
CRULLER_DEPTH = .10            # strength of fluting, in Blender units
TWIST_TURNS = 2                # complete strand revolutions
LAYOUT = "family"             # family | single
SINGLE_SHAPE = "french_cruller"
BACKGROUND_HEX = "#F3EADD"
INK_HEX = "#342C27"
SHOW_LABELS = True
TITLE_FONT = None             # optional font file path, ~ supported
LABEL_FONT = None
OUTPUT_PRESET = "instagram_portrait"
PREVIEW = False
RENDER_STILL = False
SAVE_SCENE = False
TAKE = "family-001"

text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0,str(ROOT))
import config, donut_surface, materials, dough, icing, studio, family_shapes
for module in (config,donut_surface,materials,dough,icing,studio,family_shapes):
    importlib.reload(module)


def move(obj, collection):
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    collection.objects.link(obj)


def font(path, options):
    if path:
        p=Path(path).expanduser()
        if not p.is_absolute():
            p=ROOT/p
        return bpy.data.fonts.load(str(p),check_existing=True)
    for candidate in options:
        if Path(candidate).exists():
            return bpy.data.fonts.load(candidate,check_existing=True)
    return bpy.data.fonts.get("Bfont")


def build():
    if LAYOUT not in ("family","single"):
        raise ValueError("LAYOUT must be family or single")
    kinds = SHAPES if LAYOUT == "family" else [SINGLE_SHAPE]
    if not kinds or any(k not in family_shapes.RECIPES for k in kinds):
        raise ValueError("Choose at least one valid shape from family_shapes.RECIPES")
    if not isinstance(CRULLER_FLUTES,int) or not 6 <= CRULLER_FLUTES <= 20:
        raise ValueError("Choose 6 to 20 cruller flutes.")
    if not 0 <= CRULLER_DEPTH <= .15 or not .5 <= TWIST_TURNS <= 3:
        raise ValueError("Choose cruller depth 0–.15 and twist turns .5–3.")
    scene = studio.new_scene()
    scene.name = "DERAILED | Donut Family"
    scene["seed"] = SEED
    scene["shapes"] = ", ".join(kinds)
    columns = 2 if LAYOUT == "family" and len(kinds)>1 else 1
    rows = math.ceil(len(kinds)/columns)
    step_x, step_y = 4.35, 4.3
    # Use real generated components; no duplicated render planes or images.
    for i, kind in enumerate(kinds):
        cfg = SimpleNamespace(**{k:v for k,v in vars(config).items() if k.isupper()})
        cfg.SEED = SEED
        cfg.CRULLER_FLUTES = CRULLER_FLUTES
        cfg.CRULLER_DEPTH = CRULLER_DEPTH
        cfg.TWIST_TURNS = TWIST_TURNS
        objects = family_shapes.build_shape(scene,kind,cfg)
        x = (i%columns-(columns-1)/2)*step_x
        y = ((rows-1)/2-i//columns)*step_y
        coll = bpy.data.collections.new(f"{i+1:02} | {family_shapes.RECIPES[kind][0]}")
        scene.collection.children.link(coll)
        # Ground each family member independently using its lowest vertex.
        ground = min(v.co.z+o.location.z for o in objects for v in o.data.vertices)
        for obj in objects:
            move(obj,coll)
            obj.location += Vector((x,y,-ground+.014))
            obj["shape"] = kind
            obj["seed"] = SEED
    cfg = SimpleNamespace(**{k:v for k,v in vars(config).items() if k.isupper()})
    studio.setup(scene,cfg,{"background":BACKGROUND_HEX},0)
    width,height = cfg.OUTPUT_PRESETS[OUTPUT_PRESET]
    # Preserve spacing and portrait margins for any requested number of rows.
    view_height = max(rows*step_y+2.65, (columns*step_x+.8)*height/width)
    view_width = view_height*width/height
    scene.camera.location = (0,.25,22)
    scene.camera.rotation_euler = (0,0,0)  # local -Z looks straight down
    scene.camera.data.ortho_scale = max(view_width, view_height)
    for obj in scene.objects:
        if obj.type=="LIGHT":
            if obj.name.startswith("Studio | key"):
                obj.location=(-5,4,11)
                obj.data.energy=1950
                obj.data.size=5
            elif obj.name.startswith("Studio | fill"):
                obj.location=(5,-3,9)
                obj.data.energy=650
                obj.data.size=7
            else:
                obj.location=(0,6,10)
                obj.data.energy=650
                obj.data.size=5
            studio.aim(obj,(0,0,0))
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.28
    scene.render.resolution_x,scene.render.resolution_y=width,height
    scene.render.resolution_percentage=50 if PREVIEW else 100
    scene.cycles.samples=24 if PREVIEW else cfg.CYCLES_SAMPLES
    if SHOW_LABELS:
        coll=bpy.data.collections.new("Editorial | Labels")
        scene.collection.children.link(coll)
        serif=font(TITLE_FONT,["/System/Library/Fonts/Supplemental/Georgia.ttf",
                                "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"])
        sans=font(LABEL_FONT,["/System/Library/Fonts/Supplemental/Arial.ttf",
                               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
        ink=bpy.data.materials.new("Editorial | ink")
        ink.use_nodes=True
        nodes=ink.node_tree.nodes
        nodes.clear()
        emission=nodes.new("ShaderNodeEmission")
        emission.inputs["Color"].default_value=materials.linear_rgba(INK_HEX)
        out=nodes.new("ShaderNodeOutputMaterial")
        ink.node_tree.links.new(emission.outputs[0],out.inputs["Surface"])
        def label(name,body,x,y,size,face,align="LEFT"):
            d=bpy.data.curves.new(name,"FONT")
            d.body=body
            d.font=face
            d.size=size
            d.align_x=align
            o=bpy.data.objects.new(name,d)
            coll.objects.link(o)
            o.location=(x,y,.025)
            d.materials.append(ink)
            o.visible_shadow=False
        top=.25+view_height/2
        left=-view_width/2+.55
        label("Series","DERAILED / PROCEDURAL STUDIES",left,top-.45,.16,sans)
        label("Title","Donut Family",left,top-1.05,.69,serif)
        label("Subtitle","A STUDY IN FORM AND CONSTRUCTION",left,top-1.43,.18,sans)
        for i,kind in enumerate(kinds):
            x=(i%columns-(columns-1)/2)*step_x
            y=((rows-1)/2-i//columns)*step_y
            title,detail=family_shapes.RECIPES[kind]
            label(f"{kind} | title",f"{i+1:02}  {title}",x,y-1.87,.35,serif,"CENTER")
            label(f"{kind} | description",detail,x,y-2.20,.24,sans,"CENTER")
        label("Footer",f"SEED {SEED}  /  PARAMETRIC GEOMETRY + CYCLES",
              left,.25-view_height/2+.36,.15,sans)
    slug=f"{TAKE}-{LAYOUT}-{SEED}" + (f"-{SINGLE_SHAPE}" if LAYOUT=="single" else "")
    folder=ROOT/"renders"/"donut-family"/TAKE
    folder.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(folder/f"{slug}{'-preview' if PREVIEW else ''}.png")
    if RENDER_STILL:
        bpy.ops.render.render(write_still=True,scene=scene.name)
    if SAVE_SCENE:
        path=ROOT/"scenes"/f"{slug}.blend"
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            bpy.ops.wm.save_as_mainfile(filepath=str(path))
        else:
            print(f"Not overwriting existing scene: {path}")
    print(f"Donut Family | {len(kinds)} forms | seed {SEED}")
    return scene


if __name__ == "__main__":
    build()
