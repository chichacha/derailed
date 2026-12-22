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


def city_metadata(payload, city_id):
    """Use requested city coordinates, not the ERA5 grid coordinates."""
    matches = [c for c in payload.get("cities", []) if c["city_id"] == city_id]
    if len(matches) != 1:
        raise ValueError(f"{city_id}: expected exactly one provenance record. "
                         "Regenerate the refined JSON with the R harvester.")
    meta = matches[0]
    for field, bound in (("requested_latitude", 90), ("requested_longitude", 180)):
        value = meta.get(field)
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or abs(value) > bound):
            raise ValueError(f"{city_id}: invalid {field}: {value}")
    if not isinstance(meta.get("weather_timezone"), str) or not meta["weather_timezone"]:
        raise ValueError(f"{city_id}: missing weather_timezone")
    return meta


def geographic_factors(latitude, longitude):
    """Equatorial warmth and eastward texture scale, both in [0, 1]."""
    return 1 - abs(latitude) / 90, (longitude + 180) / 360


def sprinkle_budget(rows, mm_per_sprinkle):
    """Round known annual rainfall once; missing records are reported separately."""
    if not math.isfinite(mm_per_sprinkle) or mm_per_sprinkle <= 0:
        raise ValueError("MM_PER_SPRINKLE must be positive.")
    values = [r["rain_mm"] for r in rows if r["rain_mm"] is not None]
    total = math.fsum(values)
    return math.floor(total / mm_per_sprinkle + .5), total, len(rows) - len(values)


def dst_transitions(rows, timezone):
    """Find actual DST changes on shortened/lengthened local days.

    Use the R civil-day duration plus IANA DST offsets to distinguish DST
    from non-DST political clock changes. No assumed northern calendar.
    """
    from datetime import datetime, time
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    try:
        zone = ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Cannot read IANA timezone {timezone!r}. "
                         "Install/update system timezone data or disable DST_GLITCH.") from exc
    changes = []
    for i, row in enumerate(rows):
        day = date.fromisoformat(row["date"])
        start = datetime.combine(day, time.min, tzinfo=zone)
        end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=zone)
        elapsed = row.get("day_elapsed_hours")
        if elapsed is None:
            elapsed = 24 - (end.utcoffset() - start.utcoffset()).total_seconds() / 3600
        delta = (end.dst() - start.dst()).total_seconds() / 3600
        if abs(elapsed - 24) > 1e-6 and abs(delta) > 1e-6:
            changes.append((i, elapsed - 24))
    return changes


def monthly_sprinkle_budget(rows, count):
    """Allocate the rounded annual total across real calendar months.

    Largest remainder apportionment preserves the exact annual count.
    Unknown rainfall remains separately counted; positions represent months,
    not individual wet days. Rows must be the sorted full-year load_year output.
    """
    months = []
    for month in range(1, 13):
        indices = [i for i, row in enumerate(rows)
                   if date.fromisoformat(row["date"]).month == month]
        if not indices:
            raise ValueError(f"Missing month {month} in calendar.")
        values = [rows[i]["rain_mm"] for i in indices if rows[i]["rain_mm"] is not None]
        months.append(dict(month=month, start=indices[0], end=indices[-1]+1,
                           rain_mm=math.fsum(values), missing=len(indices)-len(values),
                           count=0))
    total = math.fsum(m["rain_mm"] for m in months)
    if count == 0:
        return months
    if total <= 0:
        raise ValueError("Cannot allocate positive sprinkle count without known rain.")
    quotas = [count * m["rain_mm"] / total for m in months]
    for m, quota in zip(months, quotas):
        m["count"] = math.floor(quota)
    remaining = count - sum(m["count"] for m in months)
    order = sorted(range(12), key=lambda i: (-(quotas[i]-months[i]["count"]), i))
    for i in order[:remaining]:
        months[i]["count"] += 1
    return months
