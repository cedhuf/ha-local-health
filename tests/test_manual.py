"""The add_reading action, in a real Home Assistant."""

from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
import yaml

from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.local_health import async_setup
from custom_components.local_health.const import DOMAIN
from custom_components.local_health.core.model import MANUAL
from custom_components.local_health.core.sources import APP, default
from custom_components.local_health.core.store import Store


@pytest.fixture
async def add(hass, tmp_path):
    store = Store(tmp_path / "health.db")
    entry = MockConfigEntry(domain=DOMAIN, state=ConfigEntryState.LOADED)
    entry.runtime_data = SimpleNamespace(store=store)
    entry.add_to_hass(hass)
    await async_setup(hass, {})
    hass.states.async_set("person.ann", "home", {"friendly_name": "Ann"})

    async def call(**data):
        data = {"person": "person.ann", **data}
        await hass.services.async_call(DOMAIN, "add_reading", data, blocking=True)
        ann = store.person_for_ha("person.ann", "Ann")
        rows = store.readings(ann, [m for metrics in MANUAL.values() for m in metrics], None, 100)
        return {r["metric"]: r for r in rows}, rows

    call.store = store
    yield call
    store.close()


async def test_a_weight_in_pounds_at_a_past_date(add):
    found, _ = await add(measurement="weight", value="160", unit="lb", date="2020-05-01 08:30:00")
    assert found["weight"]["value"] == pytest.approx(72.575, abs=0.001)
    at = dt_util.parse_datetime("2020-05-01 08:30:00").replace(tzinfo=dt_util.get_default_time_zone())
    assert found["weight"]["measured_at"] == int(at.timestamp() * 1000)
    assert found["weight"]["origin"] == "manual"
    assert default("manual") == ("manual", APP)


async def test_blood_pressure_is_one_reading_of_two_values(add):
    found, _ = await add(measurement="blood_pressure", value="120/80")
    systolic, diastolic = found["blood_pressure_systolic"], found["blood_pressure_diastolic"]
    assert (systolic["value"], diastolic["value"]) == (120, 80)
    assert systolic["measured_at"] == diastolic["measured_at"]


@pytest.mark.parametrize(
    ("value", "unit", "stored"), [("5.5", "mmol/L", 99), ("0.99", "g/L", 99), ("99", None, 99)]
)
async def test_glucose_units(add, value, unit, stored):
    found, _ = await add(measurement="blood_glucose", value=value, **({"unit": unit} if unit else {}))
    assert found["blood_glucose"]["value"] == pytest.approx(stored)


async def test_sent_again_it_is_stored_once_and_another_value_is_kept(add):
    reading = {"measurement": "blood_ketones", "date": "2026-01-01 08:00:00"}
    await add(value="0.4", **reading)
    _, rows = await add(value="0.4", **reading)
    assert len(rows) == 1
    _, rows = await add(value="1.2", **reading)
    assert sorted(r["value"] for r in rows) == [0.4, 1.2]


async def test_someone_without_an_account_by_name(add):
    guest = add.store.add_person("Bob")
    await add(person="bob", measurement="weight", value=80)
    assert [r["value"] for r in add.store.readings(guest, ["weight"], None, 10)] == [80]


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ({"measurement": "weight", "value": "72,4"}, "invalid_value"),
        ({"measurement": "weight", "value": "0"}, "invalid_value"),
        ({"measurement": "weight", "value": "nan"}, "invalid_value"),
        ({"measurement": "weight", "value": "unknown"}, "invalid_value"),
        ({"measurement": "blood_pressure", "value": "120"}, "invalid_pressure"),
        ({"measurement": "weight", "value": "72", "unit": "mmHg"}, "invalid_unit"),
        ({"measurement": "blood_ketones", "value": "9", "unit": "mg/dL"}, "invalid_unit"),
        ({"measurement": "weight", "value": "72", "person": "Nobody"}, "unknown_person"),
        ({"measurement": "weight", "value": "72", "person": "person.gone"}, "unknown_person"),
    ],
)
async def test_what_it_refuses(add, data, key):
    with pytest.raises(ServiceValidationError) as err:
        await add(**data)
    assert err.value.translation_key == key
    assert add.store.latest() == []


async def test_a_date_in_the_future_is_refused(add):
    with pytest.raises(ServiceValidationError) as err:
        await add(measurement="weight", value="72", date=dt_util.now() + timedelta(days=1))
    assert err.value.translation_key == "future_date"


def test_the_form_offers_what_the_action_takes():
    path = Path(__file__).parents[1] / "custom_components/local_health/services.yaml"
    fields = yaml.safe_load(path.read_text())["add_reading"]["fields"]
    assert fields["measurement"]["selector"]["select"]["options"] == list(MANUAL)
