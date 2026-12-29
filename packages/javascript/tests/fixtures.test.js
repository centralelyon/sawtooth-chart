import assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import test from "node:test";

import { sawtooth, sawtoothSvg, timeToValue } from "../sawtooth-chart.js";

const fixturesDir = new URL("../../../fixtures/", import.meta.url);
const fixtureFiles = (await readdir(fixturesDir))
  .filter((name) => name.endsWith(".json"))
  .sort();

for (const file of fixtureFiles) {
  test(`fixture: ${file}`, async () => {
    const fixture = JSON.parse(await readFile(join(fileURLToPath(fixturesDir), file), "utf8"));
    const actual = sawtooth(fixture.input, fixture.spec);
    assertRowsAlmostEqual(actual, fixture.expected);

    if (fixture.svg) {
      const svg = sawtoothSvg(fixture.input, fixture.spec, fixture.svg.options);
      for (const expected of fixture.svg.expectedContains) {
        assert.ok(svg.includes(expected), `expected SVG to include ${expected}`);
      }
    }
  });
}

test("timeToValue is the sawtooth transform", () => {
  assert.equal(timeToValue, sawtooth);
});

test("rejects non-monotone time within a group", () => {
  assert.throws(
    () => sawtooth(
      [
        { country: "A", date: "2020-01-02", deaths: 0 },
        { country: "A", date: "2020-01-01", deaths: 10 }
      ],
      { time: "date", cumulative: "deaths", binSize: 10, groupBy: "country" }
    ),
    /monotone time values/
  );
});

test("renders an empty SVG for no rows", () => {
  const svg = sawtoothSvg([], { time: "date", cumulative: "deaths", binSize: 500 });
  assert.ok(svg.startsWith("<svg "));
  assert.ok(svg.includes("No sawtooth rows"));
});

test("rejects non-numeric SVG geometry options", () => {
  assert.throws(
    () => sawtoothSvg(
      [{ time: 0, value: 10 }],
      { time: "time", cumulative: "value", binSize: 10 },
      { marginLeft: "not-a-number" }
    ),
    /finite number for marginLeft/
  );
});

function assertRowsAlmostEqual(actual, expected) {
  assert.equal(actual.length, expected.length);

  for (let rowIndex = 0; rowIndex < expected.length; rowIndex += 1) {
    const actualRow = actual[rowIndex];
    const expectedRow = expected[rowIndex];
    const keys = new Set([...Object.keys(actualRow), ...Object.keys(expectedRow)]);

    for (const key of keys) {
      if (typeof expectedRow[key] === "number") {
        assert.ok(
          Math.abs(actualRow[key] - expectedRow[key]) <= 1e-12,
          `row ${rowIndex}.${key}: expected ${expectedRow[key]}, got ${actualRow[key]}`
        );
      } else {
        assert.deepEqual(actualRow[key], expectedRow[key], `row ${rowIndex}.${key}`);
      }
    }
  }
}

test('wraps share X while Y resets, including multiple crossings in one interval', () => {
  const data = [{t:0,v:0},{t:2,v:350},{t:7,v:1234}];
  const spec = {time:'t', cumulative:'v', binSize:200};
  const rows = sawtooth(data,spec);
  const lines = [...sawtoothSvg(rows,spec).matchAll(/<line class="sawtooth-line" x1="([^"]+)" y1="([^"]+)" x2="([^"]+)" y2="([^"]+)"/g)];
  let wraps = 0;
  for(let i=1;i<rows.length;i++) if(rows[i].tooth !== rows[i-1].tooth) {
    assert.equal(lines[i][1],lines[i-1][3]);
    assert.notEqual(lines[i][2],lines[i-1][4]);
    wraps++;
  }
  assert.equal(wraps,6);
  assert.equal(rows.at(-1).local_value_end,34);
});
