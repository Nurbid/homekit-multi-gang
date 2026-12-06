"""HomeKit Multi-Gang custom integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .runtime import MultiGangRuntime, state_path

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start a bridge without modifying or depending on a native bridge config entry."""
    runtime = MultiGangRuntime(hass, entry)
    try:
        await runtime.async_start()
    except Exception as err:
        await runtime.async_stop()
        _LOGGER.warning("Multi-Gang startup failed for %s (%s)", entry.title, type(err).__name__, exc_info=True)
        raise ConfigEntryNotReady(f"Could not start HomeKit Multi-Gang ({type(err).__name__}); check logs") from err
    entry.runtime_data = runtime

    async def shutdown(_event):
        await runtime.async_stop()

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, shutdown))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Stop listener and subscriptions without deleting pairing identity."""
    await entry.runtime_data.async_stop()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Removing the entry intentionally destroys this entry's pairing identity."""
    await hass.async_add_executor_job(lambda: state_path(hass, entry.entry_id).unlink(missing_ok=True))
