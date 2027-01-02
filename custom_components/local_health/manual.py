"""The add_reading action: a reading typed by hand, or sent by an automation or a script."""

from __future__ import annotations

from datetime import timedelta
import math

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SIGNAL_UPDATED
from .core.discovery import to_canonical
from .core.model import MANUAL, Measurement
from .core.store import Store

SCHEMA = vol.Schema(
    {
        vol.Required("person"): cv.string,
        vol.Required("measurement"): vol.In(MANUAL),
        vol.Required("value"): cv.string,
        vol.Optional("unit"): cv.string,
        vol.Optional("date"): cv.datetime,
    }
)


def _error(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders
    )


async def async_add_reading(call: ServiceCall) -> None:
    hass, name, text = call.hass, call.data["measurement"], call.data["value"]
    if not (entries := hass.config_entries.async_loaded_entries(DOMAIN)):
        raise _error("not_loaded")
    store: Store = entries[0].runtime_data.store

    at = call.data.get("date") or dt_util.now()
    if at.tzinfo is None:
        at = at.replace(tzinfo=dt_util.get_default_time_zone())
    # Ahead of everything else, it would stay the latest reading until its date comes.
    if at > dt_util.utcnow() + timedelta(minutes=5):
        raise _error("future_date")

    try:
        values = [float(part) for part in text.split("/")]
    except ValueError:
        values = []
    if len(values) != len(MANUAL[name]) or not all(math.isfinite(v) and v > 0 for v in values):
        raise _error("invalid_pressure" if len(MANUAL[name]) > 1 else "invalid_value", value=text)
    if unit := call.data.get("unit"):
        try:
            values = [to_canonical(m, v, unit) for m, v in zip(MANUAL[name], values, strict=True)]
        except ValueError as err:
            raise _error("invalid_unit", unit=unit) from err

    person_id = await _async_person(hass, store, call.data["person"])
    await hass.async_add_executor_job(
        store.add_measurements,
        [
            Measurement(
                # The same reading sent twice is stored once: a script can be run again.
                id=f"manual@{person_id}@{metric}@{int(at.timestamp() * 1000)}@{value}",
                metric=metric,
                value=value,
                measured_at=at,
                source="manual",
                person_id=person_id,
            )
            for metric, value in zip(MANUAL[name], values, strict=True)
        ],
    )
    async_dispatcher_send(hass, SIGNAL_UPDATED)


async def _async_person(hass: HomeAssistant, store: Store, who: str) -> str:
    """The id of a Home Assistant person, or of someone Local Health knows by id or name."""
    if who.startswith("person.") and (state := hass.states.get(who)):
        name = state.attributes.get("friendly_name", who)
        return await hass.async_add_executor_job(store.person_for_ha, who, name)
    persons = await hass.async_add_executor_job(store.persons)
    found = [p["id"] for p in persons if who == p["id"] or who.casefold() == p["name"].casefold()]
    if len(found) != 1:
        raise _error("unknown_person", person=who)
    return found[0]
