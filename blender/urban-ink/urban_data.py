"""Pure Python data preparation; usable independently of Blender."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]

def read_source(location):
    path = REPO / "experiments" / "urban-cutouts-tokyo" / "data" / f"{location}.json"
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if data["meta"]["schema_version"] != 1 or data["meta"]["id"] != location:
        raise ValueError("Unexpected Urban Cutouts data schema/location")
    return data

def read_palette(name):
    palettes = json.loads((ROOT / "palettes.json").read_text())
    return next(p for p in palettes if p["name"] == name)

def stable_hash(value):
    # Same FNV-1a hash as the web composer (OSM IDs are ASCII).
    h = 2166136261
    for char in value:
        h = ((h ^ ord(char)) * 16777619) & 0xffffffff
    return h

def groups(feature, seed):
    area = feature["area_m2"]
    t = feature["type"]
    if t == "yes":
        kind = 0
    elif t in ("house","apartments","residential","detached","terrace","semidetached_house","bungalow","dormitory","cabin","static_caravan"):
        kind = 1
    elif t in ("commercial","retail","office","supermarket","hotel","kiosk"):
        kind = 2
    elif t in ("industrial","warehouse","factory","manufacture"):
        kind = 3
    elif t in ("school","university","hospital","civic","public","government","church","cathedral","library","kindergarten","fire_station","train_station"):
        kind = 4
    else:
        kind = 5
    return {
        "area": sum(area >= threshold for threshold in (50, 150, 500, 1500)),
        "compact": min(3, math.floor(feature["compactness"] * 4)),
        "type": kind,
        "confetti": stable_hash(f"{feature['id']}|{seed}") % 8,
        "mono": 0,
    }

def select_polygons(data, cfg):
    """Select whole polygons by feature bbox; preserve outer ring and holes."""
    cx, cy = cfg.CENTER_M
    half = cfg.CROP_M / 2
    polygons = []
    for feature in data["features"]:
        if feature["area_m2"] < cfg.MIN_AREA_M2:
            continue
        points = [p for poly in feature["polygons"] for ring in poly for p in ring]
        if not points:
            continue
        xs, ys = zip(*points)
        if max(xs) < cx-half or min(xs) > cx+half or max(ys) < cy-half or min(ys) > cy+half:
            continue
        values = groups(feature, cfg.SEED)
        for poly in feature["polygons"]:
            for ring in poly:
                if ring[0] != ring[-1] or len(ring) < 4:
                    raise ValueError(f"Invalid ring: {feature['id']}")
            if poly:
                polygons.append(([ring[:-1] for ring in poly], feature, values))
    if not polygons:
        raise ValueError("No footprints in selected crop.")
    return polygons


def select_rings(data, cfg):
    """Original linework, derived from the same outer/hole polygon selection."""
    return [(ring, feature, values)
            for poly, feature, values in select_polygons(data, cfg)
            for ring in poly]


def linear_rgba(hexcode):
    def linear(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    rgb = [int(hexcode[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return (*map(linear, rgb), 1.0)
