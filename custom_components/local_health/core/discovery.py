"""Recognise health entities of other integrations and convert their values."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, time, tzinfo
from typing import Any

from .model import METRICS, Measurement


@dataclass(frozen=True)
class Recognition:
    metric: str
    # A running total for the day (steps) or one value per day (sleep): one row per day, updated.
    daily: bool = False
    # Unique_id suffixes of the timestamp sensors beside it giving the end and the start of the
    # session the value is: a sensor showing the last session keeps showing it on restart, when
    # its own change would date it today; the day sums its sessions (a night and naps).
    session: tuple[str, str] | None = None
    # The store behind an app that relays several, part of the origin: each counts on its own.
    app: str | None = None
    # A count since the phone last restarted instead of one for the day.
    since_boot: bool = False


_R = Recognition
_GH_SLEEP = ("sleep_end_time", "sleep_start_time")


def _apple(metric: str, daily: bool = False) -> Recognition:
    return Recognition(metric, daily, app="Apple Health")


def _connect(metric: str, daily: bool = False) -> Recognition:
    return Recognition(metric, daily, app="Health Connect")


# Keyed on the unique_id suffix, which each integration keeps stable. Listed in the site's sources pages.
KNOWN: dict[str, dict[str, Recognition]] = {
    "withings": {
        "weight_kg": _R("weight"),
        "fat_ratio_pct": _R("body_fat"),
        "fat_mass_kg": _R("fat_mass"),
        "fat_free_mass_kg": _R("lean_body_mass"),
        "muscle_mass_kg": _R("muscle_mass"),
        "bone_mass_kg": _R("bone_mass"),
        "heart_pulse_bpm": _R("pulse"),
        "pulse_wave_velocity": _R("pulse_wave_velocity"),
        "activity_steps_today": _R("steps", daily=True),
        "activity_active_calories_burnt_today": _R("active_energy", daily=True),
        "activity_distance_today": _R("distance", daily=True),
        "sleep_total_sleep_time_seconds": _R("sleep_session", daily=True),
        "sleep_deep_duration_seconds": _R("sleep_deep", daily=True),
        "sleep_rem_duration_seconds": _R("sleep_rem", daily=True),
        "sleep_light_duration_seconds": _R("sleep_light", daily=True),
        "sleep_awake_during_sleep_seconds": _R("sleep_awake", daily=True),
        "sleep_score": _R("sleep_score", daily=True),
        "sleep_apnea_hypopnea_index": _R("apnea_hypopnea_index", daily=True),
        "sleep_respiratory_average_bpm": _R("respiratory_rate", daily=True),
        "systolic_blood_pressure_mmhg": _R("blood_pressure_systolic"),
        "diastolic_blood_pressure_mmhg": _R("blood_pressure_diastolic"),
        "spo2_pct": _R("spo2"),
        "temperature_c": _R("body_temperature"),
        "body_temperature_c": _R("body_temperature"),
        "skin_temperature_c": _R("skin_temperature"),
        "height_m": _R("height"),
        "vo2_max": _R("vo2_max"),
        "hydration": _R("body_water"),
        "extracellular_water": _R("extracellular_water"),
        "intracellular_water": _R("intracellular_water"),
        "visceral_fat": _R("visceral_fat"),
        "vascular_age": _R("vascular_age"),
        "metabolic_age": _R("metabolic_age"),
        "basal_metabolic_rate": _R("basal_metabolic_rate"),
        "electrodermal_activity_feet": _R("electrodermal_activity"),
        "electrodermal_activity_left_foot": _R("electrodermal_activity_left"),
        "electrodermal_activity_right_foot": _R("electrodermal_activity_right"),
        "sleep_total_time_in_bed_seconds": _R("sleep_in_bed", daily=True),
        "sleep_tosleep_duration_seconds": _R("sleep_latency", daily=True),
        "sleep_towakeup_duration_seconds": _R("sleep_after_wake", daily=True),
        "sleep_efficiency": _R("sleep_efficiency", daily=True),
        "sleep_wakeup_count": _R("sleep_wake_count", daily=True),
        "sleep_out_of_bed_count": _R("sleep_out_of_bed_count", daily=True),
        "sleep_rem_phase_count": _R("sleep_rem_count", daily=True),
        "sleep_heart_rate_average_bpm": _R("sleep_heart_rate", daily=True),
        "sleep_heart_rate_min_bpm": _R("sleep_heart_rate_min", daily=True),
        "sleep_heart_rate_max_bpm": _R("sleep_heart_rate_max", daily=True),
        "sleep_hrv_start_ms": _R("sleep_hrv_start", daily=True),
        "sleep_hrv_end_ms": _R("sleep_hrv_end", daily=True),
        "sleep_respiratory_min_bpm": _R("respiratory_rate_min", daily=True),
        "sleep_respiratory_max_bpm": _R("respiratory_rate_max", daily=True),
        "sleep_breathing_disturbances_intensity": _R("breathing_intensity", daily=True),
        "sleep_snoring": _R("snoring", daily=True),
        "sleep_snoring_eposode_count": _R("snoring_episodes", daily=True),
        "activity_total_calories_burnt_today": _R("total_energy", daily=True),
        # Withings names it floors but reports metres climbed.
        "activity_floors_climbed_today": _R("elevation", daily=True),
        "activity_soft_duration_today": _R("activity_light", daily=True),
        "activity_moderate_duration_today": _R("activity_moderate", daily=True),
        "activity_intense_duration_today": _R("activity_vigorous", daily=True),
        "activity_active_duration_today": _R("activity_active", daily=True),
    },
    "google_health": {
        "weight": _R("weight"),
        "body_fat": _R("body_fat"),
        "body_mass_index": _R("bmi"),
        "height": _R("height"),
        "steps": _R("steps", daily=True),
        "active_calories": _R("active_energy", daily=True),
        "distance": _R("distance", daily=True),
        "floors": _R("floors", daily=True),
        "resting_heart_rate": _R("resting_heart_rate", daily=True),
        "heart_rate_variability": _R("hrv_rmssd", daily=True),
        "oxygen_saturation": _R("spo2", daily=True),
        "respiratory_rate": _R("respiratory_rate", daily=True),
        "sleep_asleep": _R("sleep_session", daily=True, session=_GH_SLEEP),
        "sleep_deep": _R("sleep_deep", daily=True, session=_GH_SLEEP),
        "sleep_rem": _R("sleep_rem", daily=True, session=_GH_SLEEP),
        "sleep_light": _R("sleep_light", daily=True, session=_GH_SLEEP),
        "sleep_awake": _R("sleep_awake", daily=True, session=_GH_SLEEP),
        "vo2_max": _R("vo2_max", daily=True),
        "sleep_in_bed": _R("sleep_in_bed", daily=True, session=_GH_SLEEP),
        "sleep_to_fall_asleep": _R("sleep_latency", daily=True, session=_GH_SLEEP),
        "sleep_after_wakeup": _R("sleep_after_wake", daily=True, session=_GH_SLEEP),
        "total_calories": _R("total_energy", daily=True),
        "elevation": _R("elevation", daily=True),
        "light_activity": _R("activity_light", daily=True),
        "moderate_activity": _R("activity_moderate", daily=True),
        "vigorous_activity": _R("activity_vigorous", daily=True),
        "sedentary_time": _R("sedentary", daily=True),
        "active_zone_minutes": _R("zone_minutes", daily=True),
        "fat_burn_active_zone_minutes": _R("zone_fat_burn", daily=True),
        "cardio_active_zone_minutes": _R("zone_cardio", daily=True),
        "peak_active_zone_minutes": _R("zone_peak", daily=True),
        "hydration": _R("water_intake", daily=True),
        "calories_consumed": _R("energy_intake", daily=True),
        "calories_from_fat": _R("fat_energy", daily=True),
        "total_fat": _R("fat", daily=True),
        "total_carbohydrate": _R("carbohydrates", daily=True),
        "protein": _R("protein", daily=True),
        "dietary_fiber": _R("fiber", daily=True),
        "sugar": _R("sugar", daily=True),
        "sodium": _R("sodium", daily=True),
    },
    # The Home Assistant app. Ids and meanings read in the code of both apps, 2027-01-02.
    "mobile_app": {
        # iPhone, its own motion sensor: totals since midnight.
        "pedometer_steps": _R("steps", daily=True),
        "pedometer_distance": _R("distance", daily=True),
        "pedometer_floors_ascended": _R("floors", daily=True),
        # iPhone, Apple Health: totals since midnight, the last night, or the latest sample.
        "health_steps": _apple("steps", daily=True),
        "health_distance_walking_running": _apple("distance", daily=True),
        "health_active_energy_burned": _apple("active_energy", daily=True),
        "health_flights_climbed": _apple("floors", daily=True),
        "health_dietary_water": _apple("water_intake", daily=True),
        "health_sleep_duration": _apple("sleep_session", daily=True),
        "health_sleep_in_bed": _apple("sleep_in_bed", daily=True),
        "health_sleep_awake": _apple("sleep_awake", daily=True),
        "health_sleep_core": _apple("sleep_light", daily=True),
        "health_sleep_deep": _apple("sleep_deep", daily=True),
        "health_sleep_rem": _apple("sleep_rem", daily=True),
        "health_resting_heart_rate": _apple("resting_heart_rate", daily=True),
        "health_walking_heart_rate_average": _apple("walking_heart_rate", daily=True),
        "health_heart_rate": _apple("heart_rate"),
        "health_heart_rate_variability": _apple("hrv_sdnn"),
        "health_blood_pressure_systolic": _apple("blood_pressure_systolic"),
        "health_blood_pressure_diastolic": _apple("blood_pressure_diastolic"),
        "health_oxygen_saturation": _apple("spo2"),
        "health_respiratory_rate": _apple("respiratory_rate"),
        "health_body_temperature": _apple("body_temperature"),
        "health_blood_glucose": _apple("blood_glucose"),
        "health_body_mass": _apple("weight"),
        "health_body_fat_percentage": _apple("body_fat"),
        "health_lean_body_mass": _apple("lean_body_mass"),
        "health_height": _apple("height"),
        "health_vo2_max": _apple("vo2_max"),
        # Android, the phone's own step counter.
        "steps_sensor": Recognition("steps", daily=True, app="Phone", since_boot=True),
        # Android, Health Connect: totals since midnight, the last sleep, or the latest record.
        "health_connect_steps": _connect("steps", daily=True),
        "health_connect_distance": _connect("distance", daily=True),
        "health_connect_total_active_calories_burned": _connect("active_energy", daily=True),
        "health_connect_total_calories_burned": _connect("total_energy", daily=True),
        "health_connect_floors_climbed": _connect("floors", daily=True),
        "health_connect_elevation_gained": _connect("elevation", daily=True),
        "health_connect_hydration": _connect("water_intake", daily=True),
        "health_connect_sleep_duration": _connect("sleep_session", daily=True),
        "health_connect_sleep_light_duration": _connect("sleep_light", daily=True),
        "health_connect_sleep_deep_duration": _connect("sleep_deep", daily=True),
        "health_connect_sleep_rem_duration": _connect("sleep_rem", daily=True),
        "health_connect_sleep_awake_duration": _connect("sleep_awake", daily=True),
        "health_connect_resting_heart_rate": _connect("resting_heart_rate", daily=True),
        "health_connect_heart_rate": _connect("heart_rate"),
        "health_connect_heart_rate_variability": _connect("hrv_rmssd"),
        "health_connect_systolic_blood_pressure": _connect("blood_pressure_systolic"),
        "health_connect_diastolic_blood_pressure": _connect("blood_pressure_diastolic"),
        "health_connect_oxygen_saturation": _connect("spo2"),
        "health_connect_respiratory_rate": _connect("respiratory_rate"),
        "health_connect_body_temperature": _connect("body_temperature"),
        "health_connect_blood_glucose": _connect("blood_glucose"),
        "health_connect_weight": _connect("weight"),
        "health_connect_body_fat": _connect("body_fat"),
        "health_connect_lean_body_mass": _connect("lean_body_mass"),
        "health_connect_bone_mass": _connect("bone_mass"),
        "health_connect_body_water_mass": _connect("body_water"),
        "health_connect_basal_metabolic_rate": _connect("basal_metabolic_rate"),
        "health_connect_height": _connect("height"),
        "health_connect_vo2_max": _connect("vo2_max"),
    },
}

# Integrations Local Health reads by other means.
IGNORED_PLATFORMS = {"local_health", "ha_braun_ble"}


def recognize(
    platform: str, unique_id: str, device_class: str | None, unit: str | None
) -> Recognition | None:
    if platform in IGNORED_PLATFORMS:
        return None
    if platform in KNOWN:
        return found[1] if (found := _known(platform, unique_id)) else None
    if device_class == "weight" and unit in ("kg", "lb") and "goal" not in unique_id:
        return _R("weight")
    if unit == "bpm":
        return _R("heart_rate")
    return None


def _known(platform: str, unique_id: str) -> tuple[str, Recognition] | None:
    # The longest suffix wins: "_fat_burn_active_zone_minutes" also ends in "_active_zone_minutes".
    found = [(suffix, r) for suffix, r in KNOWN.get(platform, {}).items() if unique_id.endswith(f"_{suffix}")]
    return max(found, key=lambda f: len(f[0])) if found else None


def session_sensors(platform: str, unique_id: str) -> tuple[str, str] | None:
    """The unique_ids of the end and start sensors of the session this entity's value is, if any."""
    if not (found := _known(platform, unique_id)) or not found[1].session:
        return None
    prefix = unique_id[: -len(found[0])]
    return prefix + found[1].session[0], prefix + found[1].session[1]


# Canonical units that integrations report without a unit.
_UNITLESS = ("steps", "floors", "points", "count", "index", "years", "AZM")

_SYNONYMS = {
    "br/min": "/min",
    "breaths/min": "/min",
    "ml/min/kg": "mL/kg/min",
    "mL/kg·min": "mL/kg/min",
    "beats/min": "bpm",
    # Withings reports kilocalories under this name.
    "calories": "kcal",
    "events/h": "/h",
    "times": "count",
}
_FACTORS = {
    ("g", "kg"): 0.001,
    ("lb", "kg"): 0.45359237,
    ("s", "min"): 1 / 60,
    ("h", "min"): 60,
    ("d", "min"): 1440,
    ("km/h", "m/s"): 1 / 3.6,
    ("m", "km"): 0.001,
    ("m", "cm"): 100,
    ("mL", "L"): 0.001,
    ("mg", "g"): 0.001,
    # Glucose: 18 is the factor Home Assistant uses too.
    ("mmol/L", "mg/dL"): 18,
    ("g/L", "mg/dL"): 100,
    # Health Connect's respiratory rate comes in bpm.
    ("bpm", "/min"): 1,
    # What Home Assistant converts to in a US household.
    ("oz", "kg"): 0.028349523125,
    ("st", "kg"): 6.35029318,
    ("mi", "km"): 1.609344,
    ("ft", "km"): 0.0003048,
    ("ft", "m"): 0.3048,
    ("ft", "cm"): 30.48,
    ("in", "cm"): 2.54,
    ("fl. oz.", "L"): 0.0295735295625,
    ("gal", "L"): 3.785411784,
    ("inHg", "mmHg"): 25.4,
    ("psi", "mmHg"): 51.714932572,
}


def to_canonical(metric: str, value: float, unit: str | None) -> float:
    """Convert a value to the metric's canonical unit; raise ValueError when it cannot."""
    target = METRICS[metric].unit
    unit = _SYNONYMS.get(unit or "", unit or "")
    if unit == target or (unit == "" and target in _UNITLESS):
        return value
    if (unit, target) in _FACTORS:
        return value * _FACTORS[(unit, target)]
    if (unit, target) == ("°F", "°C"):
        return (value - 32) * 5 / 9
    raise ValueError(f"cannot convert {unit!r} to {target!r} for {metric}")


def told(attributes: Mapping[str, Any]) -> tuple[datetime | None, datetime | None]:
    """When a Health Connect sensor says its value was measured, and for a sleep when it started.
    Totals of the day carry an end time alone, the moment they were read: not a measurement's."""
    try:
        if "startTime" in attributes:
            return _moment(attributes["endTime"]), _moment(attributes["startTime"])
        return _moment(attributes["date"]), None
    except (KeyError, TypeError, ValueError):
        return None, None


def _moment(text: str) -> datetime:
    at = datetime.fromisoformat(text)
    if at.tzinfo is None:
        raise ValueError(f"{text} has no time zone")
    return at


def measurement(
    link: dict[str, Any],
    entity_id: str,
    state: str,
    unit: str | None,
    changed: datetime,
    tz: tzinfo,
    app: str | None = None,
) -> Measurement | None:
    """The reading a linked entity's state carries, or None when it carries none."""
    try:
        value = to_canonical(link["metric"], float(state), unit)
    except ValueError:
        return None
    if link["daily"]:
        # A daily value belongs to its day, dated at midnight like Apple Health's daily summaries.
        at = datetime.combine(changed.astimezone(tz).date(), time(), tz)
        key = at.date().isoformat()
    else:
        at = changed
        key = str(int(at.timestamp() * 1000))
    return Measurement(
        id=f"{entity_id}@{key}",
        metric=link["metric"],
        value=value,
        measured_at=at,
        source=link["platform"],
        person_id=link["person_id"],
        extra={"entity_id": entity_id, **({"app": app} if app else {})},
    )
