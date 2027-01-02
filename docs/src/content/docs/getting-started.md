---
title: "Getting started"
---
## Install

Local Health needs Home Assistant 2026.9 or later.

1. Open **Marketplace** (HACS before 2026.11) and download **Local Health**. If Braun Health BLE is installed, update it instead: it is the same repository.
2. Restart Home Assistant.
3. Add **Local Health** under **Settings** > **Devices & services**.

Manual installation: copy `custom_components/local_health` from a [release](https://github.com/cedhuf/ha-local-health/releases) into `<config_dir>/custom_components/`, then restart.

### Coming from Braun Health BLE

Make a Home Assistant backup first. On the first start, Local Health takes over your Braun devices, then deletes the Braun Health BLE entries:

- devices keep their keys (no new pairing), their people, A/B buttons, phones and pending readings;
- entity ids stay the same;
- long-term statistics move to `local_health:<person>_<metric>` (update *Statistics graph* cards that used the old `ha_braun_ble:` ids);
- events become `local_health_measurement`, `local_health_attribution`, `local_health_ignored`, and the service `local_health.sync`.

A repair then offers to delete the old code. Do not remove Braun Health BLE in Marketplace yourself: it is the same entry as Local Health, which would be deleted and no longer updated. If you already did, download **Local Health** in Marketplace again and restart: your devices and measurements are kept.

Braun Health BLE itself, as it was at 0.1.21, stays on the [`braun-health-ble`](https://github.com/cedhuf/ha-local-health/tree/braun-health-ble) branch.

## Add a device

Open the **Local Health** panel, then **Settings** (cog, top right). A supported device in range is listed with an **Add** button, and Home Assistant also shows it under **Discovered**. **Add a device** works for one not seen yet.

:::caution
A ThermoScan **must** be put into pairing mode from the **powered-off** state: hold the power button for about 5 seconds until the display turns **blue** with **`bt`** flashing. Then type the 6-digit PIN it shows.
:::

The last step asks who uses the device and which phones to notify. **People and phones** changes that later.

A scale also needs each person's height, birth date and sex, to recognise them by weight: set them in **Settings** > **People**. Someone without them is not sent to the scale.

## People

**Settings** > **People** lists everyone in the household: their link to a Home Assistant person, their height, birth date and sex, and where their measurements come from. Deleting someone deletes their data too, and offers an export first. A guest can still be added while setting up a device.

## Who was it for?

A thermometer does not know who is being measured, so each reading waits to be attributed. It is stored right away; attributing it only files it under someone.

- **On your phone**: each new reading sends a notification such as *"36.7 °C measured 11/10 13:35. Who was it for?"* with one button per person and **Ignore**. Android shows three buttons at most.
- **In the panel**: readings to attribute are at the top of the home page.
- **On the device page**: **Assign to &lt;name&gt;** and **Ignore pending measurement** apply to the oldest waiting reading.

To skip attribution, choose a person to receive every reading. On a blood pressure monitor, a **button (A or B) with a name** sends its readings straight to that person, and a button without one asks; **Always ask** asks every time.

Each person gets per-device sensors (latest reading) and long-term statistics `local_health:<person>_<metric>`, dated at the real measurement time, shared by every device that measures them.

Events for automations: `local_health_measurement`, `local_health_attribution`, `local_health_ignored`, `local_health_failed_reading`.

## Link your other integrations

Local Health finds the health sensors of Withings, Google Health, the Home Assistant app and others in **Settings** > **Integrations**. Link the ones you want and every value is kept from then on, with what the recorder still holds. [Sources](/ha-local-health/sources/) lists what each one gives.

## Enter a reading by hand

On a person's page, the **+** button at the top adds a reading: weight, blood pressure, glucose, ketones, pulse, temperature, SpO₂, respiratory rate, BMI or body composition, now or at a past date.

The `local_health.add_reading` action does the same from an automation, a script or your own dashboard:

```yaml
action: local_health.add_reading
data:
  person: person.ann
  measurement: blood_pressure
  value: "120/80"
  date: "2026-05-01 08:30:00"
```

- `person` is a Home Assistant person, or the name of someone without an account.
- `value` is a number with a point for decimals. Blood pressure takes both values, as above.
- `unit` is optional. Without it, values are in kg, °C, mg/dL for glucose and mmol/L for ketones; lb, °F, and mmol/L or g/L for glucose are converted.
- `date` is optional, and now by default. A script can send years of old readings this way: the same reading sent twice is stored once.

Totals of a day, such as steps, sleep or food, cannot be entered by hand.

## Import your history

**Settings** > **Imported files** takes an [Apple Health](/ha-local-health/sources/apple-health/) export or a [Google Takeout](/ha-local-health/sources/google-takeout/) export, and runs in the background. Importing the same file again adds nothing twice.
