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


if __name__ == "__main__":
    unittest.main()

