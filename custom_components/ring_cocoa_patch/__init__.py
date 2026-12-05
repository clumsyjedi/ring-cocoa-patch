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

_ORIG_DECRYPT = None


def _apply_fcm_padding_fix() -> None:
    """Pad base64 crypto-key/salt before decrypt in firebase_messaging.

    Ring now sends these values without base64 padding; FcmPushClient decodes
    them strictly, raises binascii.Error ("Incorrect padding") and shuts down,
    killing all live motion/ding events (home-assistant/core#196376). The same
    file already pads the other two values it decodes; this wrapper pads all.
    """
    global _ORIG_DECRYPT
    from firebase_messaging.fcmpushclient import FcmPushClient

    orig = FcmPushClient._decrypt_raw_data
    if getattr(orig, "_cocoa_padded", False):
        return
    _ORIG_DECRYPT = orig

    def _padded_decrypt(credentials, crypto_key_str, salt_str, raw_data):
        def pad(value: str) -> str:
            return value + "=" * (-len(value) % 4)

        try:
            return orig(credentials, pad(crypto_key_str), pad(salt_str), raw_data)
        except Exception as err:  # noqa: BLE001
            # Ring appears to have moved to RFC 8188 aes128gcm payloads, where
            # the salt and sender key live in the payload header and the
            # crypto-key/encryption app-data are absent or invalid ("Invalid
            # EC key"). Retry decoding the raw payload as aes128gcm.
            from base64 import urlsafe_b64decode

            from cryptography.hazmat.backends import default_backend
            from cryptography.hazmat.primitives.serialization import (
                load_der_private_key,
            )
            from http_ece import decrypt as http_decrypt

            _LOGGER.debug("aesgcm decrypt failed (%s); retrying as aes128gcm", err)
            der_data = urlsafe_b64decode(
                credentials["keys"]["private"].encode("ascii") + b"========"
            )
            secret = urlsafe_b64decode(
                credentials["keys"]["secret"].encode("ascii") + b"========"
            )
            privkey = load_der_private_key(
                der_data, password=None, backend=default_backend()
            )
            return http_decrypt(
                raw_data,
                private_key=privkey,
                auth_secret=secret,
                version="aes128gcm",
            )

    _padded_decrypt._cocoa_padded = True
    FcmPushClient._decrypt_raw_data = staticmethod(_padded_decrypt)
    _LOGGER.info("Patched FcmPushClient._decrypt_raw_data with base64 padding fix")


def _remove_fcm_padding_fix() -> None:
    global _ORIG_DECRYPT
    if _ORIG_DECRYPT is None:
        return
    from firebase_messaging.fcmpushclient import FcmPushClient

    FcmPushClient._decrypt_raw_data = staticmethod(_ORIG_DECRYPT)
    _ORIG_DECRYPT = None


async def _reload_ring_entries(hass: HomeAssistant) -> None:
    for ring_entry in hass.config_entries.async_entries("ring"):
        _LOGGER.info("Reloading Ring entry %s to pick up %s", ring_entry.entry_id, KIND)
        await hass.config_entries.async_reload(ring_entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from ring_doorbell import const as ring_const

    changed = False
    if KIND not in ring_const.STICKUP_CAM_GEN3_KINDS:
        ring_const.STICKUP_CAM_GEN3_KINDS.append(KIND)
        _LOGGER.info("Added %s to ring_doorbell STICKUP_CAM_GEN3_KINDS", KIND)
        changed = True

    if _ORIG_DECRYPT is None:
        _apply_fcm_padding_fix()
        changed = True

    if changed:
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
    _remove_fcm_padding_fix()
    return True
