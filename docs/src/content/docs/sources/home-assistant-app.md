---
title: "Home Assistant app"
---
The Home Assistant app on a phone can send what Apple Health (iPhone) and Health Connect (Android) hold, next to the steps the phone counts itself. Turn on the sensors you want in the app, **Settings** > **Companion app** > **Sensors**, then link them in Local Health.

Sensor names below are the end of each sensor's unique id. They were read in the code of both apps on 2027-01-02 and have not been checked on a real Android phone or with Apple Health sensors yet: if a value looks wrong, [open an issue](https://github.com/cedhuf/ha-local-health/issues/new).

## Which step sensor?

| Sensor | Phone | What it counts |
|---|---|---|
| `health_steps` | iPhone | The day's steps in Apple Health, a watch's included |
| `pedometer_steps` | iPhone | The day's steps, counted by the phone alone |
| `health_connect_steps` | Android | The day's steps in Health Connect, a watch's included if its app shares them |
| `steps_sensor` | Android | Every step since the phone last restarted, counted by the phone alone |

Local Health turns `steps_sensor` into steps per day by adding up what it gains between two values. The steps before its first value, and those of a gap of more than a day, belong to no known day and are left out. Steps between the last value of one day and the first of the next count on the second.

Linking two of them does not count steps twice: **Settings** > **Your data** > **Order of sources** decides which one comes first. Apple Health and Health Connect do by default.

## Kept from an iPhone

| Sensor | Kept as |
|---|---|
| `health_steps`, `pedometer_steps` | Steps, per day and through the day |
| `health_distance_walking_running`, `pedometer_distance` | Distance, per day and through the day |
| `health_flights_climbed`, `pedometer_floors_ascended` | Floors climbed, per day and through the day |
| `health_active_energy_burned` | Active energy, per day and through the day |
| `health_dietary_water` | Water drunk, per day |
| `health_sleep_duration`, `health_sleep_in_bed` | Sleep and time in bed, per night |
| `health_sleep_deep`, `health_sleep_core`, `health_sleep_rem`, `health_sleep_awake` | Deep, light and REM sleep, awake in the night, per night |
| `health_resting_heart_rate`, `health_walking_heart_rate_average` | Resting and walking heart rate, per day |
| `health_heart_rate` | Heart rate |
| `health_heart_rate_variability` | Heart rate variability (SDNN) |
| `health_blood_pressure_systolic`, `health_blood_pressure_diastolic` | Blood pressure |
| `health_oxygen_saturation`, `health_respiratory_rate` | SpO₂ and respiratory rate |
| `health_body_temperature` | Body temperature |
| `health_blood_glucose` | Blood glucose |
| `health_body_mass`, `health_body_fat_percentage`, `health_lean_body_mass`, `health_height` | Weight, body fat, lean body mass, height |
| `health_vo2_max` | VO₂ max |

The app sends the latest value without saying when it was measured, so Local Health dates it when it arrives. Two things follow:

- a reading that reaches the phone late is dated late, and the same reading coming from another source (Withings, an Apple Health import) may be stored twice;
- two equal readings in a row, or two nights of the same length, look like one.

For full history and exact times, use the [Apple Health import](/ha-local-health/sources/apple-health/).

## Kept from an Android phone

Each name starts with `health_connect_`, except `steps_sensor`.

| Sensor | Kept as |
|---|---|
| `steps`, and `steps_sensor` | Steps, per day and through the day |
| `distance` | Distance, per day and through the day |
| `floors_climbed` | Floors climbed, per day and through the day |
| `total_active_calories_burned` | Active energy, per day and through the day |
| `total_calories_burned` | Total energy, per day |
| `elevation_gained` | Elevation gained, per day |
| `hydration` | Water drunk, per day |
| `sleep_duration` | Sleep, per day, naps included |
| `sleep_deep_duration`, `sleep_light_duration`, `sleep_rem_duration`, `sleep_awake_duration` | Deep, light and REM sleep, awake in the night, per day |
| `resting_heart_rate` | Resting heart rate, per day |
| `heart_rate` | Heart rate |
| `heart_rate_variability` | Heart rate variability (RMSSD) |
| `systolic_blood_pressure`, `diastolic_blood_pressure` | Blood pressure |
| `oxygen_saturation`, `respiratory_rate` | SpO₂ and respiratory rate |
| `body_temperature` | Body temperature |
| `blood_glucose` | Blood glucose |
| `weight`, `body_fat`, `lean_body_mass`, `bone_mass`, `body_water_mass`, `height` | Weight, body fat, lean body mass, bone mass, body water, height |
| `basal_metabolic_rate` | Basal metabolic rate |
| `vo2_max` | VO₂ max |

Readings keep the time Health Connect gives them. The app sends only the latest one each time it updates: of several readings taken in between, the earlier ones never reach Home Assistant.

## Not kept yet

| Sensor | What it is |
|---|---|
| `health_basal_energy_burned` | Energy burned at rest |
| `health_apple_exercise_time`, `health_apple_stand_hours` | Exercise minutes and stand hours |
| `health_basal_body_temperature`, `health_connect_basal_body_temperature` | Body temperature at rest |
| `pedometer_floors_descended` | Floors walked down |
| `health_connect_sleep_awake_in_bed_duration`, `_out_of_bed_`, `_unspecified_`, `_unknown_duration` | Other parts of a night; unspecified and unknown sleep are in the sleep total |

Left out on purpose: goals, paces and cadence, `health_connect_active_calories_burned` (the last record only, the day's total is kept), and `health_connect_sleep_start` and `_end`, whose times Local Health reads from the other sleep sensors.
