"""Validate and map the refined R weather JSON, independently of Blender."""
import calendar
import json
import math
from datetime import date, timedelta


def measure(row, field, maximum=None):
    value = row[field]
    if value is None:
        return None
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0
            or (maximum is not None and value > maximum)):
        raise ValueError(f"Invalid {field}: {row['city_id']} {row['date']}: {value}")
    return value


def load_year(path, year, city_ids):
    if not path.is_file():
        raise FileNotFoundError(f"{path} — run R/01_harvest_daily_weather.R first.")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") not in ("1.0", "1.1"):
        raise ValueError("Unsupported weather JSON schema; expected 1.0 or 1.1.")
    n = 366 if calendar.isleap(year) else 365
    expected = [date(year, 1, 1) + timedelta(days=i) for i in range(n)]
    groups = {city_id: {} for city_id in city_ids}
    if not groups or len(groups) != len(city_ids):
        raise ValueError("Select at least one city, without duplicate city IDs.")
    for row in payload["days"]:
        city_id = row["city_id"]
        d = date.fromisoformat(row["date"])
        if city_id not in groups or d.year != year:
            continue
        if d in groups[city_id]:
            raise ValueError(f"Duplicate city-date: {city_id} {d}")
        if row["day_of_year"] != d.timetuple().tm_yday:
            raise ValueError(f"Inconsistent day_of_year: {city_id} {d}")
        for field, maximum in (("rain_mm", None), ("daylight_hours", 24),
                               ("sunshine_hours", 25)):
            measure(row, field, maximum)
        groups[city_id][d] = row
    result = {}
    for city_id, rows in groups.items():
        missing = set(expected) - rows.keys()
        if missing:
            raise ValueError(f"{city_id}, {year}: missing {len(missing)} calendar dates. "
                             f"First missing date: {min(missing)}. Use a complete year.")
        result[city_id] = [rows[d] for d in expected]
    return payload, result


def rain_scale(groups, cap=None):
    if cap is not None:
        if not math.isfinite(cap) or cap <= 0:
            raise ValueError("RAIN_CAP_MM must be positive or None.")
        return cap
    return max((row["rain_mm"] for rows in groups.values() for row in rows
                if row["rain_mm"] is not None and row["rain_mm"] > 0), default=1.0)


def rain_fraction(value, cap, mapping):
    if value is None:
        return None
    t = min(value / cap, 1.0)
    if mapping == "sqrt":
        return math.sqrt(t)
    if mapping == "linear":
        return t
    raise ValueError("RAIN_MAPPING must be 'sqrt' or 'linear'.")


def day_angle(index, count):
    """Day centre, clockwise from twelve o'clock, in radians."""
    return math.pi / 2 - math.tau * index / count


def daylight_width(hours):
    """Fraction of the outer radial width covered in glaze, on 0–24h scale."""
    return None if hours is None else hours / 24
