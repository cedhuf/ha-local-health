import en from "./i18n/en.js";
import fr from "./i18n/fr.js";

// A language is one file in i18n/, keyed by its code; a missing string falls back to English.
const strings = { en, fr };

export function language(hass) {
  const code = hass?.language?.split("-")[0];
  return code in strings ? code : "en";
}

// The language of the texts, with the clock of the Home Assistant profile: 12 or 24 hours, or the
// habit of the language ("en-GB" has 24 hours, "en" 12) or of the browser.
export function locale(hass) {
  const { language: code, time_format: format } = hass?.locale ?? {};
  const own = new Intl.DateTimeFormat(format === "system" ? undefined : code, { hour: "numeric" });
  const hour12 = format === "12" || (format !== "24" && own.resolvedOptions().hour12);
  return `${language(hass)}-u-hc-${hour12 ? "h12" : "h23"}`;
}

export const clock = (at, lang) => new Date(at).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" });

export function t(hass, key, vars = {}) {
  const text = strings[language(hass)][key] ?? strings.en[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (_, name) => vars[name] ?? "");
}
