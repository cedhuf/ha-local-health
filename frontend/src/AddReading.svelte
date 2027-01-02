<script>
  import { onMount } from "svelte";
  import { MANUAL, rowOf } from "./readings.js";

  // row: the metric page it was opened from, chosen at once when it can be entered by hand.
  let { hass, person, row = null, t, onClose } = $props();

  const pad = (n) => String(n).padStart(2, "0");
  const d = new Date();
  const now = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  // A measurement of two values, blood pressure, is named by its row.
  const rowFor = (name) => rowOf(name) ?? rowOf(`${name}_systolic`);
  const house = hass.config.unit_system;
  const usual = (name) => MANUAL[name].find((unit) => unit === house.mass || unit === house.temperature) ?? MANUAL[name][0];

  let dialog;
  let name = $state(Object.keys(MANUAL).find((n) => rowFor(n) === row) ?? "weight");
  let values = $state(["", ""]);
  let unit = $derived(usual(name));
  let at = $state(now);
  let busy = $state(false);
  let error = $state(null);
  const metrics = $derived(rowFor(name).metrics);

  onMount(() => dialog.showModal());

  async function save() {
    busy = true;
    error = null;
    try {
      await hass.callService(
        "local_health",
        "add_reading",
        {
          person: person.storeId ?? person.haPerson,
          measurement: name,
          value: metrics.map((_, i) => values[i]).join("/"),
          ...(unit ? { unit } : {}),
          date: new Date(at).toISOString(),
        },
        undefined,
        false, // the error shows here, not as a toast
      );
      close(true);
    } catch (e) {
      error = e.message;
      busy = false;
    }
  }

  function close(added = false) {
    dialog.close();
    onClose(added);
  }
</script>

<dialog bind:this={dialog} aria-labelledby="add-title" oncancel={(e) => (e.preventDefault(), close())}>
  <form
    onsubmit={(e) => {
      e.preventDefault();
      save();
    }}
  >
    <h2 id="add-title">{t("addReadingFor", { name: person.name })}</h2>
    <label>
      <span>{t("measurement")}</span>
      <select class="lh-select" bind:value={name} onchange={() => (values = ["", ""])} disabled={busy}>
        {#each Object.keys(MANUAL) as n (n)}<option value={n}>{t(rowFor(n).key)}</option>{/each}
      </select>
    </label>
    <div class="values">
      {#each metrics as metric, i (metric)}
        <label>
          <span>{t(metrics.length > 1 ? metric : "value")}</span>
          <input class="lh-select" type="number" inputmode="decimal" step="any" min="0" required bind:value={values[i]} disabled={busy} />
        </label>
      {/each}
      {#if MANUAL[name].length > 1}
        <label>
          <span>{t("unit")}</span>
          <select class="lh-select" bind:value={unit} disabled={busy}>
            {#each MANUAL[name] as u (u)}<option>{u}</option>{/each}
          </select>
        </label>
      {:else if MANUAL[name][0]}
        <span class="fixed">{MANUAL[name][0]}</span>
      {/if}
    </div>
    <label>
      <span>{t("measuredAt")}</span>
      <input class="lh-select" type="datetime-local" required max={now} bind:value={at} disabled={busy} />
    </label>
    {#if error}<p class="lh-error" role="alert">{error}</p>{/if}
    <footer>
      <button type="button" class="flat" onclick={() => close()}>{t("cancel")}</button>
      <button type="submit" class="lh-button" disabled={busy}>{busy ? t("working") : t("save")}</button>
    </footer>
  </form>
</dialog>

<style>
  dialog {
    box-sizing: border-box;
    width: min(420px, calc(100vw - 32px));
    max-height: calc(100vh - 64px);
    padding: 24px;
    border: 0;
    border-radius: var(--ha-dialog-border-radius, 28px);
    background: var(--ha-dialog-surface-background, var(--card-background-color));
    color: var(--primary-text-color);
    box-shadow: 0 12px 48px rgb(0 0 0 / 0.24);
  }
  dialog::backdrop {
    background: rgb(0 0 0 / 0.32);
  }
  form {
    display: grid;
    gap: 16px;
  }
  h2 {
    margin: 0;
    font-size: 1.5rem;
    font-weight: 400;
  }
  label {
    display: grid;
    flex: 1;
    gap: 6px;
    min-width: 0;
    font-size: 0.875rem;
  }
  input,
  select {
    box-sizing: border-box;
    width: 100%;
    min-width: 0;
    min-height: 40px;
    font-size: 1rem;
  }
  .values {
    display: flex;
    align-items: end;
    gap: 8px;
  }
  .fixed {
    line-height: 40px;
    color: var(--secondary-text-color);
  }
  .lh-error {
    margin: 0;
    font-size: 0.875rem;
  }
  footer {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
  }
  .flat {
    min-height: 36px;
    padding: 0 18px;
    font: inherit;
    font-size: 0.875rem;
    font-weight: 500;
    color: var(--primary-color);
    background: none;
    border: 0;
    border-radius: 999px;
    cursor: pointer;
  }
  .flat:hover {
    background: color-mix(in srgb, var(--primary-color) 10%, transparent);
  }
</style>
