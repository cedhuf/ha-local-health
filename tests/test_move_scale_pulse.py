"""Moving the scale's heart rate to pulse, in a real Home Assistant."""

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.models import StatisticData, StatisticMeanType, StatisticMetaData
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    statistics_during_period,
)
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store as HAStore
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.local_health import async_setup_entry
from custom_components.local_health.const import DATABASE, DOMAIN
from custom_components.local_health.core.model import Measurement
from custom_components.local_health.core.store import Store
from custom_components.local_health.migrate import async_move_scale_pulse

SCALE, OXIMETER = "AA:BB:CC:DD:EE:01", "AA:BB:CC:DD:EE:02"
HOUR = dt_util.utcnow().replace(minute=0, second=0, microsecond=0) - timedelta(hours=5)


def reading(address, rid, metric, value, at, person, source="terraillon"):
    session = f"{address}_{rid}"
    return Measurement(
        id=f"{session}_{metric}",
        metric=metric,
        value=value,
        measured_at=at,
        source=source,
        person_id=person,
        device_id=address,
        session_id=session,
    )


def statistic(person, metric, *hours):
    metadata = StatisticMetaData(
        mean_type=StatisticMeanType.ARITHMETIC,
        has_sum=False,
        name=metric,
        source=DOMAIN,
        statistic_id=f"{DOMAIN}:{person}_{metric}",
        unit_class=None,
        unit_of_measurement="bpm",
    )
    return metadata, [StatisticData(start=start, mean=v, min=v, max=v) for start, v in hours]


@pytest.fixture
def store(tmp_path):
    store = Store(tmp_path / "health.db")
    yield store
    store.close()


def add_entry(hass):
    def device(address, model):
        return ConfigSubentryData(
            data={"model": model}, subentry_type="device", title=model, unique_id=address
        )

    entry = MockConfigEntry(
        domain=DOMAIN, subentries_data=[device(SCALE, "FI2319LB-C"), device(OXIMETER, "PM100")]
    )
    entry.add_to_hass(hass)
    return entry, {s.unique_id: s.subentry_id for s in entry.subentries.values()}


async def test_the_scale_heart_rate_becomes_pulse(recorder_mock, hass, store):
    entry, subentries = add_entry(hass)
    person = store.add_person("Ada")
    store.add_measurements(
        [
            reading(SCALE, "1_1", "heart_rate", 80, HOUR, person),
            reading(SCALE, "1_1", "weight", 60, HOUR, person),
            reading(OXIMETER, "2_", "pulse", 90, HOUR + timedelta(minutes=1), person, "medisana"),
            reading(SCALE, "3_1", "heart_rate", 70, HOUR + timedelta(hours=1), person),
            reading(SCALE, "4_", "heart_rate", 75, HOUR + timedelta(hours=2), None),
        ]
    )
    # A heart rate that no scale read stays where it is.
    other = Measurement(
        id="x", metric="heart_rate", value=66, measured_at=HOUR, source="withings", person_id=person
    )
    store.add_measurements([other])
    async_add_external_statistics(
        hass, *statistic(person, "heart_rate", (HOUR, 80), (HOUR + timedelta(hours=1), 70))
    )
    async_add_external_statistics(
        hass, *statistic(person, "pulse", (HOUR, 90), (HOUR - timedelta(hours=1), 88))
    )
    ent_reg = er.async_get(hass)
    for unique_id, name in ((f"{SCALE}_heart_rate", "scale_hr"), (f"{SCALE}_{person}_heart_rate", "ada_hr")):
        ent_reg.async_get_or_create(
            "sensor",
            DOMAIN,
            unique_id,
            suggested_object_id=name,
            config_entry=entry,
            config_subentry_id=subentries[SCALE],
        )
    state = HAStore(hass, 1, f"{DOMAIN}.device.{subentries[SCALE]}")
    waiting = {"id": "4_", "weight": 60, "heart_rate": 75}
    await state.async_save({"pending": [waiting], "latest_record": dict(waiting), "last_synced": "x"})
    await async_wait_recording_done(hass)

    await async_move_scale_pulse(hass, entry, store)
    await async_wait_recording_done(hass)

    rows = store._db.execute("SELECT id, metric, value FROM measurements ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [
        (f"{SCALE}_1_1_pulse", "pulse", 80),
        (f"{SCALE}_1_1_weight", "weight", 60),
        (f"{SCALE}_3_1_pulse", "pulse", 70),
        (f"{SCALE}_4__pulse", "pulse", 75),
        (f"{OXIMETER}_2__pulse", "pulse", 90),
        ("x", "heart_rate", 66),
    ]

    # Statistics: the shared hour counts both devices, the others are kept, the old id is gone.
    old_id, new_id = (f"{DOMAIN}:{person}_{metric}" for metric in ("heart_rate", "pulse"))
    found = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        HOUR - timedelta(days=1),
        None,
        {old_id, new_id},
        "hour",
        None,
        {"mean", "min", "max"},
    )
    assert old_id not in found
    assert [(r["mean"], r["min"], r["max"]) for r in found[new_id]] == [
        (88, 88, 88),
        (85, 80, 90),
        (70, 70, 70),
    ]

    # Entity ids stay.
    assert ent_reg.async_get("sensor.scale_hr").unique_id == f"{SCALE}_pulse"
    assert ent_reg.async_get("sensor.ada_hr").unique_id == f"{SCALE}_{person}_pulse"

    kept = await HAStore(hass, 1, f"{DOMAIN}.device.{subentries[SCALE]}").async_load()
    moved = {"id": "4_", "weight": 60, "pulse": 75}
    assert kept == {"pending": [moved], "latest_record": moved, "last_synced": "x"}


async def test_it_runs_once(recorder_mock, hass, store):
    entry, _ = add_entry(hass)
    await async_move_scale_pulse(hass, entry, store)
    store.add_measurements([reading(SCALE, "1_1", "heart_rate", 80, HOUR, None)])
    await async_move_scale_pulse(hass, entry, store)
    assert store._db.execute("SELECT metric FROM measurements").fetchone()[0] == "heart_rate"


async def test_a_move_cut_short_is_finished_at_the_next_start(recorder_mock, hass, store):
    """The readings were moved, the statistics and entities were not."""
    entry, subentries = add_entry(hass)
    person = store.add_person("Ada")
    store.add_measurements([reading(SCALE, "1_1", "heart_rate", 80, HOUR, person)])
    store.move_device_metric("terraillon", "heart_rate", "pulse")
    async_add_external_statistics(hass, *statistic(person, "heart_rate", (HOUR, 80)))
    ent_reg = er.async_get(hass)
    for metric in ("heart_rate", "pulse"):
        ent_reg.async_get_or_create(
            "sensor",
            DOMAIN,
            f"{SCALE}_{metric}",
            suggested_object_id=metric,
            config_entry=entry,
            config_subentry_id=subentries[SCALE],
        )
    await async_wait_recording_done(hass)

    await async_move_scale_pulse(hass, entry, store)
    await async_wait_recording_done(hass)

    new_id = f"{DOMAIN}:{person}_pulse"
    found = await get_instance(hass).async_add_executor_job(
        statistics_during_period, hass, HOUR - timedelta(days=1), None, {new_id}, "hour", None, {"mean"}
    )
    assert [r["mean"] for r in found[new_id]] == [80]
    assert ent_reg.async_get("sensor.heart_rate") is None
    assert ent_reg.async_get("sensor.pulse").unique_id == f"{SCALE}_pulse"


def test_a_reading_already_filed_as_pulse_is_not_doubled(store):
    store.add_measurements(
        [
            reading(SCALE, "1_1", "heart_rate", 80, HOUR, None),
            reading(SCALE, "1_1", "pulse", 80, HOUR, None),
        ]
    )
    store.move_device_metric("terraillon", "heart_rate", "pulse")
    rows = store._db.execute("SELECT id FROM measurements").fetchall()
    assert [r[0] for r in rows] == [f"{SCALE}_1_1_pulse"]


async def test_the_old_entities_survive_the_start(recorder_mock, hass, tmp_path):
    """The start removes the entities a device no longer has: the move comes before."""
    hass.config.config_dir = str(tmp_path)
    (tmp_path / DATABASE).parent.mkdir()
    store = Store(tmp_path / DATABASE)
    store.set_setting("totals_built", "1")
    store.close()
    entry, subentries = add_entry(hass)
    ent_reg = er.async_get(hass)
    ent_reg.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{SCALE}_heart_rate",
        suggested_object_id="scale_hr",
        config_entry=entry,
        config_subentry_id=subentries[SCALE],
    )
    module = "custom_components.local_health"
    with (
        patch(f"{module}.Device.async_setup", AsyncMock()),
        patch(f"{module}.Collector.async_start", AsyncMock()),
        patch(f"{module}.async_register_panel", AsyncMock()),
        patch.object(hass.config_entries, "async_forward_entry_setups", AsyncMock()),
    ):
        assert await async_setup_entry(hass, entry)
    assert ent_reg.async_get("sensor.scale_hr").unique_id == f"{SCALE}_pulse"
    entry.runtime_data.store.close()
