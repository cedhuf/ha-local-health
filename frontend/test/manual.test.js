import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import en from "../src/i18n/en.js";
import { MANUAL, rowOf } from "../src/readings.js";

const services = readFileSync(new URL("../../custom_components/local_health/services.yaml", import.meta.url), "utf8");
const list = services.match(/translation_key: measurement\n\s+options:\n((?:\s+- \w+\n)+)/)[1];

test("the panel's form offers what the add_reading action takes", () => {
  assert.deepEqual(Object.keys(MANUAL), list.match(/\w+/g));
});

test("each measurement has a row, a name and the unit it is shown in", () => {
  for (const [name, units] of Object.entries(MANUAL)) {
    const row = rowOf(name) ?? rowOf(`${name}_systolic`);
    assert.ok(en[row.key], name);
    assert.ok(units.includes(row.unit), name);
  }
});
