from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime, timezone
from math import isfinite
from typing import Any

from cumbin import cumbin


def time_to_value(
    data: Iterable[Mapping[str, Any]],
    spec: Mapping[str, Any] | None = None,
    **options: Any,
) -> list[dict[str, Any]]:
    """Transform cumulative value bands into time-to-value sawtooth segments."""

    rows = list(data)
    config = _normalize_time_value_spec(spec, options, rows)
    source_times: list[dict[str, Any]] = []
    time_cursors: dict[str, float] = {}

    for source_index, row in enumerate(rows):
        group_key = _key_for(row, config["group_by"])
        time_end = _time_number_from(_read(row, config["time"]), config["time_divisor"])
        if group_key in time_cursors:
            time_start = time_cursors[group_key]
        elif config["origin_time"] is None:
            time_start = time_end
        else:
            time_start = _time_number_from(config["origin_time"], config["time_divisor"])

        if time_end < time_start:
            raise ValueError("sawtooth-chart requires monotone time values within each group")

        time_cursors[group_key] = time_end
        source_times.append(
            {
                "group_key": group_key,
                "source_index": source_index,
                "source_time_start": time_start,
                "source_time_end": time_end,
                "source_time_duration": time_end - time_start,
            }
        )

    segments: list[dict[str, Any]] = []
    for row in cumbin(rows, {**dict(spec or {}), **dict(options)}):
        source_time = source_times[row["source_index"]]
        value_start = max(row["source_start"], row["bin_start"])
        value_end = min(row["source_end"], row["bin_end"])
        start_fraction = _fraction_along_source(row, value_start)
        end_fraction = _fraction_along_source(row, value_end)
        time_start = _interpolate(source_time["source_time_start"], source_time["source_time_end"], start_fraction)
        time_end = _interpolate(source_time["source_time_start"], source_time["source_time_end"], end_fraction)

        segment = dict(row)
        segment.update(
            {
                "tooth": row["bin"],
                "group_key": source_time["group_key"],
                "value_start": value_start,
                "value_end": value_end,
                "local_value_start": value_start - row["bin_start"],
                "local_value_end": value_end - row["bin_start"],
                "source_time_start": source_time["source_time_start"],
                "source_time_end": source_time["source_time_end"],
                "source_time_duration": source_time["source_time_duration"],
                "time_start": time_start,
                "time_end": time_end,
                "time_duration": time_end - time_start,
            }
        )
        segments.append(segment)

    tooth_groups: dict[tuple[str, int], dict[str, Any]] = {}
    for row in segments:
        key = (row["group_key"], row["tooth"])
        current = tooth_groups.setdefault(
            key,
            {
                "start": row["time_start"],
                "end": row["time_end"],
                "complete": False,
            },
        )
        current["start"] = min(current["start"], row["time_start"])
        current["end"] = max(current["end"], row["time_end"])
        current["complete"] = current["complete"] or row["value_end"] >= row["bin_end"]

    output: list[dict[str, Any]] = []
    for row in segments:
        tooth = tooth_groups[(row["group_key"], row["tooth"])]
        tooth_duration = tooth["end"] - tooth["start"]
        result = dict(row)
        result.update(
            {
                "tooth_time_start": tooth["start"],
                "tooth_time_end": tooth["end"],
                "tooth_duration": tooth_duration,
                "elapsed_start": row["time_start"] - tooth["start"],
                "elapsed_end": row["time_end"] - tooth["start"],
                "tooth_complete": tooth["complete"],
            }
        )
        output.append(result)

    return output


sawtooth = time_to_value


def sawtooth_svg(
    data: Iterable[Mapping[str, Any]],
    spec: Mapping[str, Any] | None = None,
    *,
    chart: Mapping[str, Any] | None = None,
) -> str:
    """Render a dependency-free SVG sawtooth chart."""

    input_rows = list(data)
    rows = input_rows if _is_sawtooth_rows(input_rows) else sawtooth(input_rows, spec or {})
    chart_options = _normalize_sawtooth_chart_options(chart or {})

    if not rows:
        return _empty_sawtooth_svg(chart_options)

    spec = spec or {}
    group_by = chart_options.get("group_by") or spec.get("groupBy") or spec.get("group_by")
    groups = _unique(_label_for_sawtooth(row, group_by) for row in rows)
    group_index = {group: index for index, group in enumerate(groups)}
    max_tooth = max(row["tooth"] for row in rows)
    max_duration = chart_options["max_duration"] or max(max(row["tooth_duration"] for row in rows), 1)
    plot_width = (max_tooth + 1) * chart_options["tooth_width"] + max_tooth * chart_options["tooth_gap"]
    width = chart_options["width"] or chart_options["margin_left"] + plot_width + chart_options["margin_right"]
    height = (
        chart_options["margin_top"]
        + len(groups) * chart_options["band_height"]
        + max(0, len(groups) - 1) * chart_options["band_gap"]
        + chart_options["margin_bottom"]
    )
    colors = {
        group: chart_options["palette"][index % len(chart_options["palette"])]
        for index, group in enumerate(groups)
    }

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_format_number(width)} {_format_number(height)}" role="img" aria-label="{_escape_html(chart_options["aria_label"])}">',
        "<style>",
        ".sawtooth-bg{fill:#f7f9fc;stroke:#d9e0ea;stroke-width:1}",
        ".sawtooth-line{fill:none;stroke-linecap:round;stroke-width:2.4}",
        ".sawtooth-label{fill:#1f2937;font:600 12px system-ui,sans-serif}",
        ".sawtooth-axis{fill:#667085;font:11px system-ui,sans-serif}",
        "</style>",
        f'<text class="sawtooth-axis" x="{_format_number(chart_options["margin_left"])}" y="{_format_number(chart_options["margin_top"] - 10)}">{_escape_html(chart_options["title"])}</text>',
    ]

    for group in groups:
        y_top = chart_options["margin_top"] + group_index[group] * (chart_options["band_height"] + chart_options["band_gap"])
        parts.append(
            f'<text class="sawtooth-label" x="{_format_number(chart_options["margin_left"] - 10)}" y="{_format_number(y_top + chart_options["band_height"] / 2 + 4)}" text-anchor="end">{_escape_html(group)}</text>'
        )
        for tooth in range(max_tooth + 1):
            x = chart_options["margin_left"] + tooth * (chart_options["tooth_width"] + chart_options["tooth_gap"])
            parts.append(
                f'<rect class="sawtooth-bg" x="{_format_number(x)}" y="{_format_number(y_top)}" width="{_format_number(chart_options["tooth_width"])}" height="{_format_number(chart_options["band_height"])}" rx="2"/>'
            )

    for row in rows:
        group = _label_for_sawtooth(row, group_by)
        y_top = chart_options["margin_top"] + group_index[group] * (chart_options["band_height"] + chart_options["band_gap"])
        x0 = _sawtooth_x(row["tooth"], row["elapsed_start"], max_duration, chart_options)
        x1 = _sawtooth_x(row["tooth"], row["elapsed_end"], max_duration, chart_options)
        value_range = row["bin_end"] - row["bin_start"]
        y0 = _sawtooth_y(row["local_value_start"], value_range, y_top, chart_options)
        y1 = _sawtooth_y(row["local_value_end"], value_range, y_top, chart_options)
        title = f"{group}, {chart_options['tooth_label']} {row['tooth']}: {_format_number(row['tooth_duration'])} {chart_options['time_label']}"
        parts.append(
            f'<line class="sawtooth-line" x1="{_format_number(x0)}" y1="{_format_number(y0)}" x2="{_format_number(x1)}" y2="{_format_number(y1)}" stroke="{_escape_html(colors[group])}"><title>{_escape_html(title)}</title></line>'
        )

    for tooth in range(max_tooth + 1):
        x = chart_options["margin_left"] + tooth * (chart_options["tooth_width"] + chart_options["tooth_gap"]) + chart_options["tooth_width"] / 2
        parts.append(
            f'<text class="sawtooth-axis" x="{_format_number(x)}" y="{_format_number(height - chart_options["margin_bottom"] + 18)}" text-anchor="middle">{tooth + 1}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


__all__ = ["sawtooth", "sawtooth_svg", "time_to_value"]


def _read(row: Mapping[str, Any], accessor: Any) -> Any:
    if callable(accessor):
        return accessor(row)
    return row[accessor]


def _key_for(row: Mapping[str, Any], group_by: Any) -> str:
    if group_by is None:
        return ""
    values = [_read(row, field) for field in _as_sequence(group_by)]
    return json.dumps(values, separators=(",", ":"))


def _as_sequence(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _normalize_time_value_spec(
    spec: Mapping[str, Any] | None,
    options: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    merged = {**dict(spec or {}), **dict(options)}
    time = merged.get("time", merged.get("date", merged.get("x")))

    if time is None:
        raise TypeError("sawtooth-chart requires a time field")

    sample_time = None
    for row in rows:
        value = _read(row, time)
        if value is not None:
            sample_time = value
            break

    return {
        "time": time,
        "group_by": merged.get("groupBy", merged.get("group_by")),
        "origin_time": merged.get("originTime", merged.get("origin_time")),
        "time_divisor": _time_divisor_from(merged.get("timeUnit", merged.get("time_unit")), sample_time),
    }


def _fraction_along_source(row: Mapping[str, Any], value: float) -> float:
    amount = row["source_amount"]
    return 0 if amount == 0 else (value - row["source_start"]) / amount


def _interpolate(start: float, end: float, fraction: float) -> float:
    return start + (end - start) * fraction


_TIME_DIVISORS = {
    "millisecond": 1,
    "milliseconds": 1,
    "ms": 1,
    "second": 1000,
    "seconds": 1000,
    "s": 1000,
    "minute": 60 * 1000,
    "minutes": 60 * 1000,
    "hour": 60 * 60 * 1000,
    "hours": 60 * 60 * 1000,
    "day": 24 * 60 * 60 * 1000,
    "days": 24 * 60 * 60 * 1000,
    "week": 7 * 24 * 60 * 60 * 1000,
    "weeks": 7 * 24 * 60 * 60 * 1000,
}


def _time_divisor_from(unit: Any, sample_time: Any) -> float:
    if unit is None:
        return _TIME_DIVISORS["day"] if _is_time_like(sample_time) else 1
    if isinstance(unit, (int, float)):
        return _number_from(unit, "timeUnit")
    divisor = _TIME_DIVISORS.get(str(unit).lower())
    if divisor is None:
        raise TypeError(f"sawtooth-chart expected a known timeUnit, got {unit}")
    return divisor


def _time_number_from(value: Any, divisor: float) -> float:
    if isinstance(value, datetime):
        dt = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        return _number_from((dt.timestamp() * 1000) / divisor, "time")
    if isinstance(value, date):
        epoch = date(1970, 1, 1)
        return _number_from((value - epoch).days * _TIME_DIVISORS["day"] / divisor, "time")
    try:
        return _number_from(value, "time") / divisor
    except (TypeError, ValueError):
        pass
    if isinstance(value, str):
        parsed_date = _parse_iso_time(value)
        if parsed_date is not None:
            return _time_number_from(parsed_date, divisor)
    raise TypeError("sawtooth-chart expected a finite number, date, datetime, or ISO date string for time")


def _parse_iso_time(value: str) -> date | datetime | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _is_time_like(value: Any) -> bool:
    if isinstance(value, (date, datetime)):
        return True
    if not isinstance(value, str):
        return False
    try:
        float(value)
        return False
    except ValueError:
        return _parse_iso_time(value) is not None


def _number_from(value: Any, field: Any) -> float:
    number = float(value)
    if not isfinite(number):
        raise TypeError(f"sawtooth-chart expected a finite number for {field}")
    return number


def _is_sawtooth_rows(rows: Sequence[Mapping[str, Any]]) -> bool:
    return bool(rows) and "local_value_start" in rows[0] and "elapsed_end" in rows[0]


def _normalize_sawtooth_chart_options(options: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "aria_label": options.get("ariaLabel", options.get("aria_label", "Sawtooth chart")),
        "band_gap": options.get("bandGap", options.get("band_gap", 22)),
        "band_height": options.get("bandHeight", options.get("band_height", 64)),
        "group_by": options.get("groupBy", options.get("group_by")),
        "margin_bottom": options.get("marginBottom", options.get("margin_bottom", 38)),
        "margin_left": options.get("marginLeft", options.get("margin_left", 92)),
        "margin_right": options.get("marginRight", options.get("margin_right", 20)),
        "margin_top": options.get("marginTop", options.get("margin_top", 34)),
        "max_duration": options.get("maxDuration", options.get("max_duration")),
        "palette": options.get("palette", ["#2166ac", "#b2182b", "#1b7837", "#762a83", "#a6611a", "#4d4d4d"]),
        "time_label": options.get("timeLabel", options.get("time_label", "time units")),
        "title": options.get("title", "Duration to reach each cumulative value band"),
        "tooth_gap": options.get("toothGap", options.get("tooth_gap", 7)),
        "tooth_label": options.get("toothLabel", options.get("tooth_label", "band")),
        "tooth_width": options.get("toothWidth", options.get("tooth_width", 48)),
        "width": options.get("width"),
    }


def _empty_sawtooth_svg(chart: Mapping[str, Any]) -> str:
    width = chart["width"] or 640
    height = chart["margin_top"] + chart["band_height"] + chart["margin_bottom"]
    return "".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_format_number(width)} {_format_number(height)}" role="img" aria-label="{_escape_html(chart["aria_label"])}">',
            f'<text x="{_format_number(chart["margin_left"])}" y="{_format_number(chart["margin_top"])}" fill="#667085" font-family="system-ui, sans-serif" font-size="12">No sawtooth rows</text>',
            "</svg>",
        ]
    )


def _label_for_sawtooth(row: Mapping[str, Any], group_by: Any) -> str:
    if group_by is None:
        return str(row.get("group_key") or "series")
    values = [field(row) if callable(field) else row[field] for field in _as_sequence(group_by)]
    return " / ".join(str(value) for value in values)


def _sawtooth_x(tooth: int, elapsed: float, max_duration: float, chart: Mapping[str, Any]) -> float:
    x0 = chart["margin_left"] + tooth * (chart["tooth_width"] + chart["tooth_gap"])
    return x0 + (elapsed / max_duration) * chart["tooth_width"]


def _sawtooth_y(local_value: float, value_range: float, y_top: float, chart: Mapping[str, Any]) -> float:
    return y_top + chart["band_height"] - (local_value / (value_range or 1)) * chart["band_height"]


def _unique(values: Iterable[Any]) -> list[Any]:
    seen: set[Any] = set()
    output: list[Any] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            output.append(value)
    return output


def _format_number(value: float) -> str:
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.3f}".rstrip("0").rstrip(".")


def _escape_html(value: Any) -> str:
    return (
        str(value if value is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#039;")
    )
