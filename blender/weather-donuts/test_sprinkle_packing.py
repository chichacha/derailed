"""Regression for dense calendar sectors; run with Blender, no weather data.

blender -b --python-exit-code 1 --python blender/weather-donuts/test_sprinkle_packing.py
"""
from datetime import date, timedelta
from pathlib import Path
import calendar
import runpy

module = runpy.run_path(str(Path(__file__).with_name("build_weather_donuts.py")))
config = module["fit_rainfall"].__globals__
wd = config["wd"]
surface = config["donut_surface"].DonutSurface(config["CFG"])
groups, recipes = {}, {}
for city, rain in (("victoria", [130,75,65,40,30,25,8,12,25,85,145,150]),
                   ("vancouver", [240,160,356,100,65,45,12,20,55,160,520,250])):
    rows = []
    for i in range(365):
        day = date(2025,1,1)+timedelta(days=i)
        rows.append(dict(date=str(day), rain_mm=rain[day.month-1]/calendar.monthrange(2025,day.month)[1],
                         daylight_hours=12))
    count, total, missing = wd.sprinkle_budget(rows, 4)
    months = wd.monthly_sprinkle_budget(rows, count)
    groups[city] = rows
    recipes[city] = (None, None, None, count, total, missing, [], months)

config["AUTO_FIT_SPRINKLES"] = False
try:
    module["fit_rainfall"](surface, groups, recipes)
except config["SprinklePackingError"]:
    pass
else:
    raise AssertionError("Expected fixed-size packing to fail on a dense month")
config["AUTO_FIT_SPRINKLES"] = True
scale, plans = module["fit_rainfall"](surface, groups, recipes)
assert config["MIN_SPRINKLE_SCALE"] <= scale < 1
for city, parts in plans.items():
    count = recipes[city][3]
    assert sum(len(verts) for verts, _ in parts) == 62*count
    assert sum(m["count"] for m in recipes[city][-1]) == count
assert recipes["vancouver"][-1][2]["count"] == 89
assert recipes["vancouver"][-1][10]["count"] == 130
print("PASS: auto-fit kept all candies with one common size.")
