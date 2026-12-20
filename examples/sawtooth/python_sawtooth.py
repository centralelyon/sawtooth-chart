from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CUMBIN_SRC = ROOT.parent / "cumbin" / "packages" / "python" / "src"

sys.path.insert(0, str(ROOT / "packages" / "python" / "src"))
if CUMBIN_SRC.exists():
    sys.path.insert(0, str(CUMBIN_SRC))

from sawtooth_chart import sawtooth, sawtooth_svg  # noqa: E402


DATA_PATH = ROOT / "examples" / "sawtooth" / "data" / "cumulative-deaths-sample.json"
OUTPUT_PATH = ROOT / "examples" / "sawtooth" / "sawtooth-python.svg"


def main() -> None:
    data = json.loads(DATA_PATH.read_text())
    spec = {
        "time": "date",
        "cumulative": "deaths",
        "binSize": 500,
        "groupBy": "country",
    }
    rows = sawtooth(data, spec)
    svg = sawtooth_svg(
        rows,
        spec,
        chart={
            "group_by": "country",
            "time_label": "days",
            "title": "Days needed to accumulate each 500-death band",
        },
    )

    sys.path.insert(0, str(ROOT / "scripts"))
    from comparisons import comparison_svg
    comparison = comparison_svg(data, "date", "deaths", 500, "country")
    # Stack the original and transformed sawtooth.
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 700">' + comparison.replace('<svg ', '<svg x="0" y="0" width="800" height="270" ', 1) + svg.replace('<svg ', '<svg x="0" y="270" width="800" height="430" ', 1) + '</svg>'
    OUTPUT_PATH.write_text(svg)
    print(f"wrote {OUTPUT_PATH}")
    print(f"{len(rows)} time-to-value segments")


if __name__ == "__main__":
    main()
