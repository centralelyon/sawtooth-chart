# sawtooth-chart

_A time-to-value chart for cumulative series_

By [Romain Vuillemot](https://romain.vuillemot.net/), originally from this Observable [notebook](https://observablehq.com/@romsson/sawtooth-chart) and the [BioVis 2020 paper](https://hal.science/hal-03275778v1/document).

How it works? The chart splits cumulative values into fixed value bands with a [`cumbin`](https://github.com/centralelyon/cumbin/) operator, resets each band to zero, and uses each segment slope to show how long that band took to accumulate. The result looks like the teeth of a sawtooth, where its name comes from, also found in [signal processing](https://en.wikipedia.org/wiki/Sawtooth_wave).

To cite this work:


Romain Vuillemot _"The Sawtooth Chart for Compact Cumulative Data Visualization"_  [BioVis Workshop 2020](http://biovis.net/2020/program_ieee/), 2020 IEEE Visualization Conference (VIS) Workshops. [(pdf)](https://hal.science/hal-03275778v1/document)

In BibTex:

```
@inproceedings{vuillemot2020sawtooth,
  author    = {Romain Vuillemot},
  title     = {The Sawtooth Chart for Compact Cumulative Data Visualization},
  booktitle = {2020 IEEE Visualization Conference (VIS) Workshops},
  year      = {2020},
  url       = {http://biovis.net/2020/program_ieee/}
}
```

## Simple example: 0 to 1234

A monotonic cumulative line becomes six complete teeth of 200 and a final tooth of 34. X always represents time: at each threshold, the next line starts at exactly the previous line's ending X, with Y reset to zero. Crossings between observations are interpolated.

Each example below contains one line, uses the same scales, and shows the original cumulative line above its sawtooth representation. Click an illustration to open the full-size SVG. [Browse the simple examples](https://github.com/centralelyon/sawtooth-chart/tree/main/examples/simple).

### Steady growth

Constant growth produces evenly spaced teeth.

[![Steady growth: original and sawtooth](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/images/steady.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/images/steady.svg)

### Accelerating growth

As growth accelerates, slopes steepen and teeth become narrower.

[![Accelerating growth: original and sawtooth](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/images/acceleration.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/images/acceleration.svg)

### Plateau

Growth pauses at 450 from time 3 to 5, creating a flat stretch, then resumes.

[![Plateau: original and sawtooth](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/images/plateau.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/images/plateau.svg)

### Anomaly

A sudden jump from 300 to 934 crosses several thresholds in one interval. The narrow teeth make this burst visible.

[![Growth anomaly: original and sawtooth](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/images/anomaly.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/images/anomaly.svg)

```js
const data = [0, 80, 260, 410, 720, 890, 1100, 1234]
  .map((value, time) => ({ time, value }));
const svg = sawtoothSvg(data, { time: "time", cumulative: "value", binSize: 200 });
```

## JavaScript

[![Original cumulative lines](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/images/comparison.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/images/comparison.svg)

[![JavaScript sawtooth result](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/images/javascript.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/images/javascript.svg)

```js
import { sawtooth, sawtoothSvg } from "sawtooth-chart";

const data = [
  { country: "A", date: "2020-03-01", deaths: 0 },
  { country: "A", date: "2020-03-06", deaths: 500 },
  { country: "A", date: "2020-03-10", deaths: 1000 }
];

const spec = {
  time: "date",
  cumulative: "deaths",
  binSize: 500,
  groupBy: "country"
};

const rows = sawtooth(data, spec);
const svg = sawtoothSvg(rows, spec, { groupBy: "country", timeLabel: "days" });
document.querySelector("#chart").innerHTML = svg;
```



## Python

[![Python sawtooth result](https://raw.githubusercontent.com/centralelyon/sawtooth-chart/main/examples/sawtooth/sawtooth-python.svg)](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/sawtooth/sawtooth-python.svg)

```python
from sawtooth_chart import sawtooth, sawtooth_svg

data = [
    {"country": "A", "date": "2020-03-01", "deaths": 0},
    {"country": "A", "date": "2020-03-06", "deaths": 500},
    {"country": "A", "date": "2020-03-10", "deaths": 1000},
]

spec = {
    "time": "date",
    "cumulative": "deaths",
    "binSize": 500,
    "groupBy": "country",
}

rows = sawtooth(data, spec)
svg = sawtooth_svg(rows, spec, chart={"group_by": "country", "time_label": "days"})
```

Browse the example source: [D3](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/sawtooth/index.html) · [Vega](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/sawtooth/vega.html) · [Simple example](https://github.com/centralelyon/sawtooth-chart/tree/main/examples/simple)

The default browser example is written directly in D3.js and mirrors the original sawtooth design: values wrap into fixed bands on a continuous time axis, with slope encoding time-to-value. The Vega example uses the same `sawtooth()` rows as inline Vega data. The [Python notebook](https://github.com/centralelyon/sawtooth-chart/blob/main/examples/sawtooth/python_notebook.ipynb) demonstrates the Python mirror against the same sample data.

Observable notebooks can import the package directly:

```js
import { sawtooth, sawtoothSvg } from "npm:sawtooth-chart"
```

For a dynamic CDN import of the JavaScript package `0.1.1`, use:

```js
sawtooth_chart = (await import("https://esm.unpkg.com/sawtooth-chart@0.1.1/sawtooth-chart.js")).default
```

The raw UNPKG file also works because `cumbin` is packaged as a relative module:

```js
sawtooth_chart = (await import("https://unpkg.com/sawtooth-chart@0.1.1/sawtooth-chart.js")).default
```
