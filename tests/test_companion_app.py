"""The health sensors of the Home Assistant app, in a real Home Assistant."""

from datetime import UTC, datetime

from pytest_homeassistant_custom_component.common import MockConfigEntry
import pytest

from homeassistant.core import State
from homeassistant.helpers import entity_registry as er

from custom_components.local_health.collector import Collector
from custom_components.local_health.core.discovery import recognize, to_canonical, told
from custom_components.local_health.core.store import Store


def at(hour, minute=0, day=2):
    return datetime(2027, 1, day, hour, minute, tzinfo=UTC)


@pytest.fixture
async def phone(hass, tmp_path):
    await hass.config.async_set_time_zone("UTC")
    store = Store(tmp_path / "health.db", UTC)
    entry = MockConfigEntry(domain="mobile_app", title="Phone")
    entry.add_to_hass(hass)
    ann = store.person_for_ha("person.ann", "Ann")
    started = []

    class Phone:
        def __init__(self):
            self.store, self.ann = store, ann

        def sensor(self, name, metric=None):
            """A sensor of the app, linked as found or as an older version linked it."""
            found = recognize("mobile_app", f"hook_{name}", None, None)
            entity = er.async_get(hass).async_get_or_create(
                "sensor", "mobile_app", f"hook_{name}", config_entry=entry
            )
            link = {"entity_id": entity.entity_id, "config_entry_id": entry.entry_id}
            link |= {"platform": "mobile_app", "metric": metric or found.metric, "person_id": ann}
            store.link([{**link, "daily": found.daily and not metric}])
            return entity.entity_id

        async def start(self):
            """A collector as after a restart of Home Assistant."""
            self.collector = Collector(hass, store, False)
            started.append(self.collector)
            await self.collector.async_start()

        async def send(self, entity_id, value, unit, when, **attributes):
            attributes["unit_of_measurement"] = unit
            state = State(entity_id, str(value), attributes, last_changed=when, last_updated=when)
            return await self.collector._async_store([state])

        def rows(self, metric):
            return [(r["measured_at"], r["value"]) for r in store.readings(ann, [metric], None, 100)]

    yield Phone()
    for collector in started:
        collector.async_stop()
    store.close()


def ms(moment):
    return int(moment.timestamp() * 1000)


def test_units_of_both_apps():
    assert to_canonical("weight", 72400, "g") == pytest.approx(72.4)
    assert to_canonical("vo2_max", 41.2, "mL/kg·min") == 41.2
    assert to_canonical("respiratory_rate", 14, "bpm") == 14
    assert to_canonical("blood_pressure_systolic", 4.7244, "inHg") == pytest.approx(120, abs=0.01)
    assert to_canonical("distance", 2, "mi") == pytest.approx(3.218688)


def test_a_total_has_no_time_of_its_own():
    assert told({"endTime": "2027-01-02T10:00:00Z", "sources": []}) == (None, None)
    assert told({"date": "2027-01-02T10:00:00.123456789Z"})[0].second == 0
    assert told({"date": "yesterday"}) == (None, None)
    assert told({}) == (None, None)


async def test_health_connect_reading_keeps_its_own_time(phone):
    weight = phone.sensor("health_connect_weight")
    await phone.start()
    await phone.send(weight, 72400, "g", at(12), date="2027-01-01T07:30:00Z")
    # The same weight on another day is another weighing.
    await phone.send(weight, 72400, "g", at(13), date="2027-01-02T07:30:00Z")
    await phone.send(weight, 72400, "g", at(14), date="2027-01-02T07:30:00Z")
    assert sorted(phone.rows("weight")) == [(ms(at(7, 30, 1)), 72.4), (ms(at(7, 30)), 72.4)]


async def test_health_connect_sleep_counts_on_the_day_it_ends(phone):
    sleep = phone.sensor("health_connect_sleep_duration")
    await phone.start()
    night = {"startTime": "2027-01-01T22:00:00Z"}
    await phone.send(sleep, 300, "min", at(4), **night, endTime="2027-01-02T03:30:00Z")
    await phone.send(sleep, 450, "min", at(8), **night, endTime="2027-01-02T06:30:00Z")
    nap = {"startTime": "2027-01-02T13:00:00Z", "endTime": "2027-01-02T13:30:00Z"}
    await phone.send(sleep, 30, "min", at(14), **nap)
    assert phone.rows("sleep_session") == [(ms(at(0)), 480)]


async def test_a_restart_does_not_repeat_yesterday(phone):
    steps = phone.sensor("health_steps")
    weight = phone.sensor("health_body_mass")
    await phone.start()
    await phone.send(steps, 8000, "steps", at(22, 0, 1))
    await phone.send(weight, 72.4, "kg", at(8, 0, 1))
    await phone.start()
    await phone.send(steps, 8000, "steps", at(9))
    await phone.send(weight, 72.4, "kg", at(9))
    assert [v for _, v in phone.rows("weight")] == [72.4]
    assert phone.store.counted_hours(phone.ann, "steps", at(0), at(23)) == []
    await phone.send(steps, 500, "steps", at(10))
    assert sum(n for _, n in phone.store.counted_hours(phone.ann, "steps", at(0), at(23))) == 500


async def test_both_halves_of_a_blood_pressure_share_their_time(phone):
    high, low = (
        phone.sensor("health_blood_pressure_systolic"),
        phone.sensor("health_blood_pressure_diastolic"),
    )
    await phone.start()
    await phone.send(high, 120, "mmHg", at(8).replace(second=10))
    await phone.send(low, 80, "mmHg", at(8).replace(second=11))
    assert phone.rows("blood_pressure_systolic")[0][0] == phone.rows("blood_pressure_diastolic")[0][0]


async def test_android_steps_since_the_phone_restarted(phone):
    steps = phone.sensor("steps_sensor")
    await phone.start()

    def day(number):
        start, end = at(0, 0, number), at(23, 59, number)
        return sum(n for _, n in phone.store.counted_hours(phone.ann, "steps", start, end))

    # The first value holds every step since the phone started: no day to give them to.
    assert not await phone.send(steps, 50_000, "steps", at(8))
    await phone.send(steps, 50_300, "steps", at(9))
    await phone.start()
    assert not await phone.send(steps, 50_300, "steps", at(9, 30))
    await phone.send(steps, 50_500, "steps", at(10))
    assert day(2) == 500
    # The phone restarted.
    await phone.send(steps, 40, "steps", at(11))
    assert day(2) == 540
    # Three days without news: those steps belong to no known day.
    await phone.send(steps, 9000, "steps", at(11, 0, 5))
    await phone.send(steps, 9100, "steps", at(12, 0, 5))
    assert (day(2), day(5)) == (540, 100)


async def test_phone_and_health_store_do_not_add_up(phone):
    chip, connect = phone.sensor("steps_sensor"), phone.sensor("health_connect_steps")
    await phone.start()
    for hour, count in ((8, 0), (9, 300), (10, 500)):
        await phone.send(chip, 1000 + count, "steps", at(hour))
        await phone.send(connect, count, "steps", at(hour))
    assert sum(n for _, n in phone.store.counted_hours(phone.ann, "steps", at(0), at(23))) == 500


async def test_a_breathing_rate_linked_as_a_heart_rate_is_put_right(phone):
    breathing = phone.sensor("health_connect_respiratory_rate", metric="heart_rate")
    await phone.start()
    await phone.send(breathing, 14, "bpm", at(8), date="2027-01-02T07:00:00Z")
    assert phone.store.links()[0]["metric"] == "respiratory_rate"
    assert (phone.rows("heart_rate"), phone.rows("respiratory_rate")) == ([], [(ms(at(7)), 14)])
