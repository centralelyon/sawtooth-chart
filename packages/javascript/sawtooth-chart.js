import { cumbin } from "./cumbin.js";

const OUTPUT_FIELDS = {
  bin: "bin",
  binStart: "bin_start",
  binEnd: "bin_end",
  sourceIndex: "source_index",
  sourceStart: "source_start",
  sourceEnd: "source_end",
  sourceAmount: "source_amount"
};

export function timeToValue(data, spec = {}) {
  const sourceRows = Array.from(data);
  const config = normalizeTimeValueSpec(spec, sourceRows);
  const sourceTimes = sourceRows.map((row, sourceIndex) => {
    const groupKey = keyFor(row, config.groupBy);
    const timeEnd = timeNumberFrom(read(row, config.time), config.timeDivisor);
    const timeStart = config.timeCursors.has(groupKey)
      ? config.timeCursors.get(groupKey)
      : config.originTime == null
        ? timeEnd
        : timeNumberFrom(config.originTime, config.timeDivisor);

    if (timeEnd < timeStart) {
      throw new RangeError("sawtooth-chart requires monotone time values within each group");
    }

    config.timeCursors.set(groupKey, timeEnd);

    return {
      groupKey,
      sourceIndex,
      sourceTimeStart: timeStart,
      sourceTimeEnd: timeEnd,
      sourceTimeDuration: timeEnd - timeStart
    };
  });

  const segments = cumbin(sourceRows, spec).map((row) => {
    const sourceTime = sourceTimes[row[OUTPUT_FIELDS.sourceIndex]];
    const valueStart = Math.max(row[OUTPUT_FIELDS.sourceStart], row[OUTPUT_FIELDS.binStart]);
    const valueEnd = Math.min(row[OUTPUT_FIELDS.sourceEnd], row[OUTPUT_FIELDS.binEnd]);
    const startFraction = fractionAlongSource(row, valueStart);
    const endFraction = fractionAlongSource(row, valueEnd);
    const timeStart = interpolate(sourceTime.sourceTimeStart, sourceTime.sourceTimeEnd, startFraction);
    const timeEnd = interpolate(sourceTime.sourceTimeStart, sourceTime.sourceTimeEnd, endFraction);

    return {
      ...row,
      tooth: row[OUTPUT_FIELDS.bin],
      group_key: sourceTime.groupKey,
      value_start: valueStart,
      value_end: valueEnd,
      local_value_start: valueStart - row[OUTPUT_FIELDS.binStart],
      local_value_end: valueEnd - row[OUTPUT_FIELDS.binStart],
      source_time_start: sourceTime.sourceTimeStart,
      source_time_end: sourceTime.sourceTimeEnd,
      source_time_duration: sourceTime.sourceTimeDuration,
      time_start: timeStart,
      time_end: timeEnd,
      time_duration: timeEnd - timeStart
    };
  });

  const toothGroups = new Map();
  for (const row of segments) {
    const key = JSON.stringify([row.group_key, row.tooth]);
    const current = toothGroups.get(key) ?? {
      start: row.time_start,
      end: row.time_end,
      complete: false
    };

    current.start = Math.min(current.start, row.time_start);
    current.end = Math.max(current.end, row.time_end);
    current.complete = current.complete || row.value_end >= row[OUTPUT_FIELDS.binEnd];
    toothGroups.set(key, current);
  }

  return segments.map((row) => {
    const tooth = toothGroups.get(JSON.stringify([row.group_key, row.tooth]));
    const toothDuration = tooth.end - tooth.start;

    return {
      ...row,
      tooth_time_start: tooth.start,
      tooth_time_end: tooth.end,
      tooth_duration: toothDuration,
      elapsed_start: row.time_start - tooth.start,
      elapsed_end: row.time_end - tooth.start,
      tooth_complete: tooth.complete
    };
  });
}

export const sawtooth = timeToValue;

export function sawtoothSvg(data, spec = {}, options = {}) {
  const inputRows = Array.from(data);
  const rows = isSawtoothRows(inputRows) ? inputRows : sawtooth(inputRows, spec);
  const chart = normalizeSawtoothChartOptions(options);

  if (rows.length === 0) {
    return emptySawtoothSvg(chart);
  }

  const groupBy = chart.groupBy ?? spec.groupBy ?? spec.group_by;
  const groups = unique(rows.map((row) => labelForSawtooth(row, groupBy)));
  const groupIndex = new Map(groups.map((group, index) => [group, index]));
  const maxTooth = Math.max(...rows.map((row) => row.tooth));
  const maxDuration = chart.maxDuration ?? Math.max(...rows.map((row) => row.tooth_duration), 1);
  const plotWidth = (maxTooth + 1) * chart.toothWidth + maxTooth * chart.toothGap;
  const width = chart.width ?? chart.marginLeft + plotWidth + chart.marginRight;
  const height = chart.marginTop
    + groups.length * chart.bandHeight
    + Math.max(0, groups.length - 1) * chart.bandGap
    + chart.marginBottom;
  const colors = new Map(groups.map((group, index) => [
    group,
    chart.palette[index % chart.palette.length]
  ]));

  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${formatNumber(width)} ${formatNumber(height)}" role="img" aria-label="${escapeHtml(chart.ariaLabel)}">`,
    "<style>",
    ".sawtooth-bg{fill:#f7f9fc;stroke:#d9e0ea;stroke-width:1}",
    ".sawtooth-line{fill:none;stroke-linecap:round;stroke-width:2.4}",
    ".sawtooth-label{fill:#1f2937;font:600 12px system-ui,sans-serif}",
    ".sawtooth-axis{fill:#667085;font:11px system-ui,sans-serif}",
    "</style>",
    `<text class="sawtooth-axis" x="${formatNumber(chart.marginLeft)}" y="${formatNumber(chart.marginTop - 10)}">${escapeHtml(chart.title)}</text>`
  ];

  for (const group of groups) {
    const yTop = chart.marginTop + groupIndex.get(group) * (chart.bandHeight + chart.bandGap);
    parts.push(
      `<text class="sawtooth-label" x="${formatNumber(chart.marginLeft - 10)}" y="${formatNumber(yTop + chart.bandHeight / 2 + 4)}" text-anchor="end">${escapeHtml(group)}</text>`
    );

    for (let tooth = 0; tooth <= maxTooth; tooth += 1) {
      const x = chart.marginLeft + tooth * (chart.toothWidth + chart.toothGap);
      parts.push(
        `<rect class="sawtooth-bg" x="${formatNumber(x)}" y="${formatNumber(yTop)}" width="${formatNumber(chart.toothWidth)}" height="${formatNumber(chart.bandHeight)}" rx="2"/>`
      );
    }
  }

  for (const row of rows) {
    const group = labelForSawtooth(row, groupBy);
    const yTop = chart.marginTop + groupIndex.get(group) * (chart.bandHeight + chart.bandGap);
    const x0 = sawtoothX(row.tooth, row.elapsed_start, maxDuration, chart);
    const x1 = sawtoothX(row.tooth, row.elapsed_end, maxDuration, chart);
    const y0 = sawtoothY(row.local_value_start, row[OUTPUT_FIELDS.binEnd] - row[OUTPUT_FIELDS.binStart], yTop, chart);
    const y1 = sawtoothY(row.local_value_end, row[OUTPUT_FIELDS.binEnd] - row[OUTPUT_FIELDS.binStart], yTop, chart);
    const title = `${group}, ${chart.toothLabel} ${row.tooth}: ${formatNumber(row.tooth_duration)} ${chart.timeLabel}`;

    parts.push(
      `<line class="sawtooth-line" x1="${formatNumber(x0)}" y1="${formatNumber(y0)}" x2="${formatNumber(x1)}" y2="${formatNumber(y1)}" stroke="${escapeHtml(colors.get(group))}"><title>${escapeHtml(title)}</title></line>`
    );
  }

  for (let tooth = 0; tooth <= maxTooth; tooth += 1) {
    const x = chart.marginLeft + tooth * (chart.toothWidth + chart.toothGap) + chart.toothWidth / 2;
    parts.push(
      `<text class="sawtooth-axis" x="${formatNumber(x)}" y="${formatNumber(height - chart.marginBottom + 18)}" text-anchor="middle">${tooth + 1}</text>`
    );
  }

  parts.push("</svg>");
  return parts.join("");
}

export default sawtooth;

function normalizeTimeValueSpec(spec, rows) {
  const time = spec.time ?? spec.date ?? spec.x;

  if (time == null) {
    throw new TypeError("sawtooth-chart requires a time field");
  }

  const sampleRow = rows.find((row) => read(row, time) != null);
  const sampleTime = sampleRow == null ? null : read(sampleRow, time);

  return {
    time,
    groupBy: spec.groupBy ?? spec.group_by,
    originTime: spec.originTime ?? spec.origin_time,
    timeDivisor: timeDivisorFrom(spec.timeUnit ?? spec.time_unit, sampleTime),
    timeCursors: new Map()
  };
}

function read(row, accessor) {
  if (typeof accessor === "function") {
    return accessor(row);
  }

  return row?.[accessor];
}

function keyFor(row, groupBy) {
  if (groupBy == null) {
    return "";
  }

  const values = arrayOf(groupBy).map((field) => read(row, field));
  return JSON.stringify(values);
}

function fractionAlongSource(row, value) {
  const amount = row[OUTPUT_FIELDS.sourceAmount];
  return amount === 0 ? 0 : (value - row[OUTPUT_FIELDS.sourceStart]) / amount;
}

function interpolate(start, end, fraction) {
  return start + (end - start) * fraction;
}

const TIME_DIVISORS = {
  millisecond: 1,
  milliseconds: 1,
  ms: 1,
  second: 1000,
  seconds: 1000,
  s: 1000,
  minute: 60 * 1000,
  minutes: 60 * 1000,
  hour: 60 * 60 * 1000,
  hours: 60 * 60 * 1000,
  day: 24 * 60 * 60 * 1000,
  days: 24 * 60 * 60 * 1000,
  week: 7 * 24 * 60 * 60 * 1000,
  weeks: 7 * 24 * 60 * 60 * 1000
};

function timeDivisorFrom(unit, sampleTime) {
  if (unit == null) {
    return isTimeLike(sampleTime) ? TIME_DIVISORS.day : 1;
  }

  if (typeof unit === "number") {
    return numberFrom(unit, "timeUnit");
  }

  const divisor = TIME_DIVISORS[String(unit).toLowerCase()];
  if (divisor == null) {
    throw new TypeError(`sawtooth-chart expected a known timeUnit, got ${String(unit)}`);
  }

  return divisor;
}

function timeNumberFrom(value, divisor) {
  if (value instanceof Date) {
    return numberFrom(value.getTime() / divisor, "time");
  }

  const numeric = Number(value);
  if (Number.isFinite(numeric)) {
    return numeric / divisor;
  }

  const parsed = Date.parse(value);
  if (Number.isFinite(parsed)) {
    return parsed / divisor;
  }

  throw new TypeError("sawtooth-chart expected a finite number, Date, or date string for time");
}

function isTimeLike(value) {
  if (value instanceof Date) {
    return true;
  }

  if (typeof value !== "string" || Number.isFinite(Number(value))) {
    return false;
  }

  return Number.isFinite(Date.parse(value));
}

function isSawtoothRows(rows) {
  return rows.length > 0 && "local_value_start" in rows[0] && "elapsed_end" in rows[0];
}

function normalizeSawtoothChartOptions(options) {
  return {
    ariaLabel: options.ariaLabel ?? options.aria_label ?? "Sawtooth chart",
    bandGap: options.bandGap ?? options.band_gap ?? 22,
    bandHeight: options.bandHeight ?? options.band_height ?? 64,
    groupBy: options.groupBy ?? options.group_by,
    marginBottom: options.marginBottom ?? options.margin_bottom ?? 38,
    marginLeft: options.marginLeft ?? options.margin_left ?? 92,
    marginRight: options.marginRight ?? options.margin_right ?? 20,
    marginTop: options.marginTop ?? options.margin_top ?? 34,
    maxDuration: options.maxDuration ?? options.max_duration,
    palette: options.palette ?? ["#2166ac", "#b2182b", "#1b7837", "#762a83", "#a6611a", "#4d4d4d"],
    timeLabel: options.timeLabel ?? options.time_label ?? "time units",
    title: options.title ?? "Duration to reach each cumulative value band",
    toothGap: options.toothGap ?? options.tooth_gap ?? 7,
    toothLabel: options.toothLabel ?? options.tooth_label ?? "band",
    toothWidth: options.toothWidth ?? options.tooth_width ?? 48,
    width: options.width
  };
}

function emptySawtoothSvg(chart) {
  const width = chart.width ?? 640;
  const height = chart.marginTop + chart.bandHeight + chart.marginBottom;
  return [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${formatNumber(width)} ${formatNumber(height)}" role="img" aria-label="${escapeHtml(chart.ariaLabel)}">`,
    `<text x="${formatNumber(chart.marginLeft)}" y="${formatNumber(chart.marginTop)}" fill="#667085" font-family="system-ui, sans-serif" font-size="12">No sawtooth rows</text>`,
    "</svg>"
  ].join("");
}

function labelForSawtooth(row, groupBy) {
  if (groupBy == null) {
    return row.group_key || "series";
  }

  const values = arrayOf(groupBy).map((field) => typeof field === "function" ? field(row) : row[field]);
  return values.map((value) => String(value)).join(" / ");
}

function sawtoothX(tooth, elapsed, maxDuration, chart) {
  const x0 = chart.marginLeft + tooth * (chart.toothWidth + chart.toothGap);
  return x0 + (elapsed / maxDuration) * chart.toothWidth;
}

function sawtoothY(localValue, valueRange, yTop, chart) {
  return yTop + chart.bandHeight - (localValue / (valueRange || 1)) * chart.bandHeight;
}

function arrayOf(value) {
  if (Array.isArray(value)) {
    return value;
  }

  return value == null ? [] : [value];
}

function unique(values) {
  return [...new Set(values)];
}

function numberFrom(value, field) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    throw new TypeError(`sawtooth-chart expected a finite number for ${String(field)}`);
  }
  return number;
}

function formatNumber(value) {
  return Number.isInteger(value) ? String(value) : Number(value).toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
