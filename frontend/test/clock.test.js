import assert from "node:assert/strict";
import { test } from "node:test";
import * as i18n from "../src/i18n.js";

// The panel's own time format, as in MetricPage, SleepCard, the chart and the tiles.
const clock = (locale, hour) =>
  new Date(2026, 0, 15, hour, 5).toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" }).replace(/\s/g, " ");
const hass = (language, time_format) => ({ language, locale: { language, time_format } });
const locale = i18n.locale ?? i18n.language; // before the fix there was only language()

// Home Assistant's time_format: "language" is its default, "24" and "12" are the choices of the profile.
const scenarios = [
  // language, time_format, 21:05, 00:05
  ["en", "language", "09:05 PM", "12:05 AM"],
  ["en", "24", "21:05", "00:05"],
  ["en", "12", "09:05 PM", "12:05 AM"],
  ["en-GB", "language", "21:05", "00:05"],
  ["en-GB", "24", "21:05", "00:05"],
  ["en-GB", "12", "09:05 PM", "12:05 AM"],
  ["fr", "language", "21:05", "00:05"],
  ["fr", "24", "21:05", "00:05"],
  ["fr", "12", "09:05 PM", "12:05 AM"],
  // No translation: English texts, the clock of the language.
  ["de", "language", "21:05", "00:05"],
  ["es", "12", "09:05 PM", "12:05 AM"],
];

for (const [language, format, evening, midnight] of scenarios) {
  test(`${language}, time format ${format}`, () => {
    const l = locale(hass(language, format));
    assert.deepEqual([clock(l, 21), clock(l, 0)], [evening, midnight]);
  });
}

test("time format system follows the browser, not the language", () => {
  const browser = new Intl.DateTimeFormat(undefined, { hour: "numeric" }).resolvedOptions().hour12;
  for (const language of ["en", "en-GB"]) {
    assert.equal(clock(locale(hass(language, "system")), 21), browser ? "09:05 PM" : "21:05");
  }
});

test("only the clock changes, not dates, numbers or texts", () => {
  const day = (l) => new Date(2026, 0, 15).toLocaleDateString(l, { day: "numeric", month: "short", year: "numeric" });
  const number = (l) => new Intl.NumberFormat(l, { minimumFractionDigits: 1 }).format(1234.5);
  for (const [language, texts] of [["en-GB", "en"], ["fr", "fr"], ["de", "en"]]) {
    const h = hass(language, "24");
    assert.equal(i18n.language(h), texts);
    assert.equal(day(locale(h)), day(texts));
    assert.equal(number(locale(h)), number(texts));
  }
});

test("works before Home Assistant is ready", () => {
  assert.doesNotThrow(() => clock(locale(undefined), 21));
});
