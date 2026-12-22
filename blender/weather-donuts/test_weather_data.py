"""Offline contract and mapping tests, with invented values only."""
from datetime import date, timedelta
import json
import math
from pathlib import Path
import tempfile
import unittest

import weather_data as wd


class WeatherDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "daily_weather.json"
        self.addCleanup(self.tmp.cleanup)

    def rows(self, year=2025):
        start, end = date(year, 1, 1), date(year+1, 1, 1)
        return [dict(city_id=city, city=city.title(),
                     date=(start+timedelta(days=i)).isoformat(),
                     day_of_year=i+1, rain_mm=(None if i == 0 else i % 10),
                     daylight_hours=12, sunshine_hours=6)
                for city in ("victoria", "vancouver")
                for i in range((end-start).days)]

    def write(self, rows):
        self.path.write_text(json.dumps(dict(schema_version="1.1", days=rows,
                                             source={"provider":"synthetic"})))

    def test_complete_year(self):
        self.write(self.rows())
        _, groups = wd.load_year(self.path, 2025, ("victoria", "vancouver"))
        self.assertEqual(len(groups["victoria"]), 365)
        self.assertIsNone(groups["victoria"][0]["rain_mm"])
        self.assertEqual(groups["victoria"][10]["rain_mm"], 0)
        self.assertEqual(wd.rain_scale(groups), 9)
        self.assertEqual(wd.rain_scale(groups, 20), 20)

    def test_leap_year(self):
        self.write(self.rows(2024))
        _, groups = wd.load_year(self.path, 2024, ("victoria",))
        self.assertEqual(len(groups["victoria"]), 366)

    def test_invalid_calendar(self):
        for rows in (self.rows()[1:], self.rows() + self.rows()[:1]):
            self.write(rows)
            with self.assertRaises(ValueError):
                wd.load_year(self.path, 2025, ("victoria",))

    def test_invalid_measure(self):
        rows = self.rows()
        rows[1]["rain_mm"] = -1
        self.write(rows)
        with self.assertRaises(ValueError):
            wd.load_year(self.path, 2025, ("victoria",))

    def test_mappings(self):
        self.assertAlmostEqual(wd.day_angle(0, 365), math.pi/2)
        self.assertLess(wd.day_angle(1, 365), wd.day_angle(0, 365))
        self.assertEqual(wd.rain_fraction(5, 20, "sqrt"), .5)
        self.assertEqual(wd.rain_fraction(5, 20, "linear"), .25)
        self.assertEqual(wd.rain_fraction(25, 20, "linear"), 1)
        self.assertIsNone(wd.rain_fraction(None, 20, "sqrt"))
        self.assertEqual(wd.daylight_width(12), .5)
        self.assertIsNone(wd.daylight_width(None))

    def test_geo_recipe(self):
        self.assertEqual(wd.geographic_factors(0, -180), (1, 0))
        self.assertEqual(wd.geographic_factors(-90, 180), (0, 1))
        self.assertEqual(wd.geographic_factors(45, 0), wd.geographic_factors(-45, 0))
        payload = {"cities": [{"city_id": "x", "requested_latitude": 0,
                              "requested_longitude": 0, "weather_timezone": "UTC"}]}
        self.assertEqual(wd.city_metadata(payload, "x")["weather_timezone"], "UTC")
        with self.assertRaises(ValueError):
            wd.city_metadata(payload, "y")

    def test_sprinkles(self):
        rows = [{"rain_mm": 5}, {"rain_mm": 5}, {"rain_mm": None}]
        self.assertEqual(wd.sprinkle_budget(rows, 4), (3, 10, 1))
        self.assertEqual(wd.sprinkle_budget([{"rain_mm": 0}], 4), (0, 0, 0))
        with self.assertRaises(ValueError):
            wd.sprinkle_budget(rows, 0)

    def test_dst(self):
        rows = self.rows()[:365]
        rows[67]["day_elapsed_hours"] = 23  # Mar 9
        rows[68]["day_elapsed_hours"] = 23
        rows[305]["day_elapsed_hours"] = 25  # Nov 2
        # The extra short day is not a DST change, so no additional glitch.
        self.assertEqual(wd.dst_transitions(rows, "America/Vancouver"), [(67,-1),(305,1)])
        self.assertEqual(wd.dst_transitions(rows, "Asia/Tokyo"), [])

    def test_monthly_allocation(self):
        rows = self.rows()[:365]
        for row in rows:
            row["rain_mm"] = 0
        for i, rain in ((0, 200), (31, 20), (59, 10), (60, None)):
            rows[i]["rain_mm"] = rain
        count, total, missing = wd.sprinkle_budget(rows, 4)
        months = wd.monthly_sprinkle_budget(rows, count)
        self.assertEqual((count, total, missing), (58, 230, 1))
        self.assertEqual([m["count"] for m in months], [50, 5, 3]+[0]*9)
        self.assertEqual(sum(m["count"] for m in months), count)
        self.assertEqual(months[2]["missing"], 1)
        self.assertEqual((months[1]["start"], months[1]["end"]), (31, 59))
        self.assertEqual(months[-1]["end"], 365)

    def test_monthly_rounding_and_leap_year(self):
        rows = self.rows(2024)[:366]
        for row in rows:
            row["rain_mm"] = 0
        for i in (0, 31, 60):
            rows[i]["rain_mm"] = 2
        count, _, _ = wd.sprinkle_budget(rows, 4)
        months = wd.monthly_sprinkle_budget(rows, count)
        self.assertEqual([m["count"] for m in months], [1, 1, 0]+[0]*9)
        self.assertEqual((months[1]["start"], months[1]["end"]), (31, 60))
        self.assertEqual(months[-1]["end"], 366)
        for row in rows:
            row["rain_mm"] = None
        count, _, _ = wd.sprinkle_budget(rows, 4)
        months = wd.monthly_sprinkle_budget(rows, count)
        self.assertEqual(sum(m["count"] for m in months), 0)
        self.assertEqual(sum(m["missing"] for m in months), 366)


if __name__ == "__main__":
    unittest.main()

