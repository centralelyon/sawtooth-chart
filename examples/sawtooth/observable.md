# Observable Sawtooth Cells

Paste these cells into a new Observable notebook after the npm package is published.

```js
import { sawtooth, sawtoothSvg } from "npm:sawtooth-chart"
```

For a dynamic CDN import, use the browser-module endpoint for the current `0.1.0` package:

```js
sawtooth_chart = (await import("https://esm.unpkg.com/sawtooth-chart@0.1.0/sawtooth-chart.js")).default
```

The raw `https://unpkg.com/sawtooth-chart@0.1.0/sawtooth-chart.js` file leaves the `cumbin` dependency as a bare import, so browsers cannot resolve it without an import map. The next JavaScript package version includes a relative `cumbin.js` module, so this also works after `0.1.1` is published:

```js
sawtooth_chart = (await import("https://unpkg.com/sawtooth-chart@0.1.1/sawtooth-chart.js")).default
```

```js
data = [
  { country: "Arcadia", date: "2020-03-01", deaths: 0 },
  { country: "Arcadia", date: "2020-03-05", deaths: 160 },
  { country: "Arcadia", date: "2020-03-10", deaths: 520 },
  { country: "Arcadia", date: "2020-03-16", deaths: 1040 },
  { country: "Arcadia", date: "2020-03-22", deaths: 1510 },
  { country: "Arcadia", date: "2020-03-29", deaths: 1960 },

  { country: "Borealis", date: "2020-03-01", deaths: 0 },
  { country: "Borealis", date: "2020-03-07", deaths: 90 },
  { country: "Borealis", date: "2020-03-14", deaths: 300 },
  { country: "Borealis", date: "2020-03-21", deaths: 590 },
  { country: "Borealis", date: "2020-03-29", deaths: 960 },
  { country: "Borealis", date: "2020-04-06", deaths: 1350 }
]
```

```js
spec = ({ time: "date", cumulative: "deaths", binSize: 500, groupBy: "country" })
```

```js
rows = sawtooth(data, spec)
```

## Original cumulative line

```js
Plot.plot({
  color: {legend: true},
  marks: [Plot.line(data, {x: d => new Date(d.date), y: "deaths", stroke: "country"})]
})
```

## Sawtooth on continuous time

```js
plotPoints = rows.flatMap(row => [
  {series: `${row.country}:${row.tooth}`, country: row.country, x: new Date(row.time_start * 86400000), y: row.local_value_start},
  {series: `${row.country}:${row.tooth}`, country: row.country, x: new Date(row.time_end * 86400000), y: row.local_value_end}
])
```

```js
Plot.plot({
  y: {domain: [0, spec.binSize], label: "Within band"},
  color: {legend: true},
  marks: [Plot.line(plotPoints, {x: "x", y: "y", z: "series", stroke: "country"})]
})
```

## SVG helper

```js
new DOMParser().parseFromString(
  sawtoothSvg(rows, spec, { groupBy: "country", timeLabel: "days" }),
  "image/svg+xml"
).documentElement
```
