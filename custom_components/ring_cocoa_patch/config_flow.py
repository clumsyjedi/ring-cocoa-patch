"""Config flow for the Ring cocoa_camera_v2 patch (single instance, no options)."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

DOMAIN = "ring_cocoa_patch"


class RingCocoaPatchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create the single patch entry with no questions asked."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_create_entry(title="Ring cocoa_camera_v2 patch", data={})
