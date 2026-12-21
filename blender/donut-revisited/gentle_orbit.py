"""Run after chromatic_pastries.py or donut_composer.py in the same scene."""
import math

import bpy
from mathutils import Vector

MOVE = "orbit"       # "orbit" or "dolly"
ELEVATION = 55       # degrees above the tabletop
LENS_MM = 50
SWING = 8            # orbit degrees to either side
PULLBACK = 0.18      # dolly starts 18% farther away, moves in and returns
MARGIN = 1.06        # increase for more space around the pastries


def bounds(scene):
    # Composer parents each pastry's geometry to a labelled Empty.
    points = [obj.matrix_world @ Vector(corner)
              for obj in scene.objects
              if obj.type in {"MESH", "CURVE"} and obj.parent is not None
              and "icing_hex" in obj.parent
              for corner in obj.bound_box]
    if not points:
        raise ValueError("Switch to a built Donut Composer or Chromatic Pastries scene.")
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    half = (high - low) / 2
    return (low + high) / 2, [Vector((x, y, z))
                             for x in (-half.x, half.x)
                             for y in (-half.y, half.y)
                             for z in (-half.z, half.z)]


def build():
    scene = bpy.context.scene
    frames = scene.frame_end - scene.frame_start + 1
    if MOVE not in {"orbit", "dolly"} or frames < 3:
        raise ValueError("Choose orbit or dolly and a timeline of at least three frames.")
    if not (10 <= ELEVATION < 90 and 10 <= LENS_MM <= 200 and
            0 < SWING <= 45 and 0 < PULLBACK <= 1 and MARGIN >= 1):
        raise ValueError("Check elevation, lens, swing, pullback and margin.")
    bpy.context.view_layer.update()
    center, corners = bounds(scene)
    tag = "pastry_camera_" + MOVE

    def part(role, data=None):
        for obj in scene.objects:
            if obj.get(tag) == role:
                return obj
        obj = bpy.data.objects.new(f"Pastries | {MOVE} {role}", data)
        scene.collection.objects.link(obj)
        obj[tag] = role
        return obj

    pivot = part("pivot")
    pivot.empty_display_type = "CUBE"
    pivot.empty_display_size = 0.35
    pivot.location = center
    cam = next((o for o in scene.objects if o.get(tag) == "camera"), None)
    if cam is None:
        cam = part("camera", bpy.data.cameras.new("Pastries | " + MOVE))
    cam.parent = pivot
    cam.data.lens = LENS_MM
    cam.rotation_euler = (math.radians(90 - ELEVATION), 0, 0)

    # Fit the whole box at the closest point, including the portrait crop.
    # In camera space, each corner needs enough depth for both frame axes.
    edge = cam.data.view_frame(scene=scene)[0]
    tx, ty = abs(edge.x / edge.z), abs(edge.y / edge.z)
    inverse = cam.rotation_euler.to_matrix().transposed()
    angle = math.radians(SWING) if MOVE == "orbit" else 0
    steps = max(1, math.ceil(2 * math.degrees(angle)))
    distance = 0
    for i in range(steps + 1):
        a = angle * (2 * i / steps - 1)
        c, s = math.cos(a), math.sin(a)
        for x, y, z in corners:
            p = inverse @ Vector((c*x + s*y, -s*x + c*y, z))
            distance = max(distance, p.z + MARGIN * max(abs(p.x)/tx, abs(p.y)/ty))
    cam.data.clip_end = max(100, distance * 5)
    elevation = math.radians(ELEVATION)
    position = distance * Vector((0, -math.cos(elevation), math.sin(elevation)))
    cam.location = position

    # Match one camera cycle to the existing colour loop.
    phase = f"({math.tau}*(frame-({scene.frame_start}))/{frames})"
    if MOVE == "orbit":
        pivot.driver_add("rotation_euler", 2).driver.expression = f"{angle}*sin({phase})"
    else:
        # Scale both position components by the same factor to keep aim fixed.
        for axis in (1, 2):
            base = position[axis]
            curve = cam.driver_add("location", axis)
            curve.driver.expression = f"{base}*(1+{PULLBACK/2}*(1+cos({phase})))"
    scene.camera = cam
    bpy.context.view_layer.update()
    return cam


if __name__ == "__main__":
    build()
