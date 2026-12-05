"""Teach ring_doorbell about the 2026 Stick Up Cam (kind cocoa_camera_v2).

Stop-gap for https://github.com/clumsyjedi/python-ring-doorbell/tree/cocoa-camera-v2
until upstream ships support. ring-doorbell is baked into the HA Core image, so
instead of replacing the package this appends the new kind to the module-level
kinds list that RingStickUpCam reads at call time, then reloads the Ring config
entries so their devices re-evaluate capabilities (motion events, siren, battery).
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant

_LOGGER = logging.getLogger(__name__)

KIND = "cocoa_camera_v2"


async def _reload_ring_entries(hass: HomeAssistant) -> None:
    for ring_entry in hass.config_entries.async_entries("ring"):
        _LOGGER.info("Reloading Ring entry %s to pick up %s", ring_entry.entry_id, KIND)
        await hass.config_entries.async_reload(ring_entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from ring_doorbell import const as ring_const

    if KIND not in ring_const.STICKUP_CAM_GEN3_KINDS:
        ring_const.STICKUP_CAM_GEN3_KINDS.append(KIND)
        _LOGGER.info("Added %s to ring_doorbell STICKUP_CAM_GEN3_KINDS", KIND)

        if hass.state is CoreState.running:
            await _reload_ring_entries(hass)
        else:

            async def _on_started(_: Event) -> None:
                await _reload_ring_entries(hass)

            hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _on_started)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from ring_doorbell import const as ring_const

    if KIND in ring_const.STICKUP_CAM_GEN3_KINDS:
        ring_const.STICKUP_CAM_GEN3_KINDS.remove(KIND)
        _LOGGER.info("Removed %s from ring_doorbell STICKUP_CAM_GEN3_KINDS", KIND)
    return True
