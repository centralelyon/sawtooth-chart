from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages" / "python" / "src"))

CUMBIN_SRC = ROOT.parent / "cumbin" / "packages" / "python" / "src"
if CUMBIN_SRC.exists():
    sys.path.insert(0, str(CUMBIN_SRC))

from sawtooth_chart import sawtooth, sawtooth_svg, time_to_value  # noqa: E402


class FixtureTests(unittest.TestCase):
    def test_shared_fixtures(self) -> None:
        fixtures = sorted((ROOT / "fixtures").glob("*.json"))
        self.assertGreater(len(fixtures), 0)

        for path in fixtures:
            with self.subTest(path=path.name):
                fixture = json.loads(path.read_text())
                actual = sawtooth(fixture["input"], fixture["spec"])
                self.assert_rows_almost_equal(actual, fixture["expected"])

                svg_fixture = fixture.get("svg")
                if svg_fixture:
                    svg = sawtooth_svg(
                        fixture["input"],
                        fixture["spec"],
                        chart=svg_fixture.get("options", {}),
                    )
                    for expected in svg_fixture["expectedContains"]:
                        self.assertIn(expected, svg)

    def test_time_to_value_is_the_sawtooth_transform(self) -> None:
        self.assertIs(time_to_value, sawtooth)

    def test_rejects_non_monotone_time_within_a_group(self) -> None:
        with self.assertRaisesRegex(ValueError, "monotone time values"):
            sawtooth(
                [
                    {"country": "A", "date": "2020-01-02", "deaths": 0},
                    {"country": "A", "date": "2020-01-01", "deaths": 10},
                ],
                {
                    "time": "date",
                    "cumulative": "deaths",
                    "binSize": 10,
                    "groupBy": "country",
                },
            )

    def test_renders_an_empty_svg_for_no_rows(self) -> None:
        svg = sawtooth_svg([], {"time": "date", "cumulative": "deaths", "binSize": 500})
        self.assertTrue(svg.startswith("<svg "))
        self.assertIn("No sawtooth rows", svg)

    def test_rejects_non_numeric_svg_geometry_options(self) -> None:
        with self.assertRaisesRegex(TypeError, "finite number for marginLeft"):
            sawtooth_svg(
                [{"time": 0, "value": 10}],
                {"time": "time", "cumulative": "value", "binSize": 10},
                chart={"margin_left": "not-a-number"},
            )

    def test_wrap_coordinates(self):
        import xml.etree.ElementTree as ET
        spec = {"time": "t", "cumulative": "v", "binSize": 200}
        rows = sawtooth([{"t": 0, "v": 0}, {"t": 2, "v": 350}, {"t": 7, "v": 1234}], spec)
        lines = ET.fromstring(sawtooth_svg(rows, spec)).findall("{http://www.w3.org/2000/svg}line")
        wraps = 0
        for i in range(1, len(rows)):
            if rows[i]["tooth"] != rows[i-1]["tooth"]:
                self.assertEqual(lines[i].get("x1"), lines[i-1].get("x2"))
                self.assertNotEqual(lines[i].get("y1"), lines[i-1].get("y2"))
                wraps += 1
        self.assertEqual(wraps, 6)
        self.assertEqual(rows[-1]["local_value_end"], 34)

    def assert_rows_almost_equal(
        self,
        actual: list[dict[str, object]],
        expected: list[dict[str, object]],
    ) -> None:
        self.assertEqual(len(actual), len(expected))

        for row_index, (actual_row, expected_row) in enumerate(zip(actual, expected)):
            keys = set(actual_row) | set(expected_row)
            for key in keys:
                actual_value = actual_row.get(key)
                expected_value = expected_row.get(key)

                if isinstance(expected_value, (int, float)):
                    self.assertAlmostEqual(
                        actual_value,
                        expected_value,
                        places=12,
                        msg=f"row {row_index}.{key}",
                    )
                else:
                    self.assertEqual(
                        actual_value,
                        expected_value,
                        msg=f"row {row_index}.{key}",
                    )


if __name__ == "__main__":
    unittest.main()
