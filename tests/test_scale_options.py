"""The scale's settings form, in a real Home Assistant."""

from types import SimpleNamespace

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.local_health.const import CONF_ALWAYS_ASK, CONF_USE_HEART_RATE, DOMAIN
from custom_components.local_health.core.store import Store
from custom_components.local_health.devices import PROFILES
from custom_components.local_health.devices.flow import DeviceSubentryFlow


@pytest.fixture
def flow_for(hass, tmp_path):
    store = Store(tmp_path / "health.db")
    entry = MockConfigEntry(domain=DOMAIN)
    entry.runtime_data = SimpleNamespace(store=store)
    entry.add_to_hass(hass)

    def make(model):
        flow = DeviceSubentryFlow()
        flow.hass, flow.handler, flow._profile, flow._data = (
            hass,
            (entry.entry_id, "device"),
            PROFILES[model],
            {},
        )
        return flow

    yield make
    store.close()


def default(form, key):
    return next((marker.default() for marker in form["data_schema"].schema if marker == key), None)


async def test_the_scale_offers_to_ignore_its_heart_rate(flow_for):
    flow = flow_for("FI2319LB-C")
    # On for a new scale, and for one set up before the option existed.
    assert default(await flow._async_show_people({CONF_ALWAYS_ASK: True}), CONF_USE_HEART_RATE) is True
    assert default(await flow._async_show_people({CONF_USE_HEART_RATE: False}), CONF_USE_HEART_RATE) is False
    assert (await flow._async_people_data({CONF_USE_HEART_RATE: False}))[CONF_USE_HEART_RATE] is False


@pytest.mark.parametrize("model", ["BUA6350", "PM100", "IRT6575"])
async def test_other_devices_do_not(flow_for, model):
    flow = flow_for(model)
    assert default(await flow._async_show_people(), CONF_USE_HEART_RATE) is None
    assert CONF_USE_HEART_RATE not in await flow._async_people_data({})
