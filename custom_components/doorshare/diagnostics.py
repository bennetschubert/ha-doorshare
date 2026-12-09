"""Diagnostics support for DoorShare (redacts all secrets and tokens)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import CONF_BASE_URL, CONF_DOORS
from .links import LinkRegistry

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from . import DoorShareConfigEntry


def build_diagnostics_data(
    config: dict[str, Any], registry: LinkRegistry
) -> dict[str, Any]:
    """Build a secret-free diagnostics snapshot (never includes tokens/hashes)."""
    active = registry.list_links()
    return {
        "configured_doors": list(config.get(CONF_DOORS, [])),
        "custom_base_url_configured": bool(str(config.get(CONF_BASE_URL, "")).strip()),
        "active_link_count": len(active),
        "active_links": [
            {
                "id": link.id,
                "label": link.label,
                "doors": list(link.doors),
                "enabled": link.enabled,
                "pin_state": link.pin_state,
                "trusted_device_count": len(link.device_hashes),
                "use_count": link.use_count,
                "valid_from": link.valid_from.isoformat(),
                "valid_until": (
                    link.valid_until.isoformat() if link.valid_until else None
                ),
                "last_used_at": (
                    link.last_used_at.isoformat() if link.last_used_at else None
                ),
            }
            for link in active
        ],
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DoorShareConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a DoorShare config entry."""
    cfg = {**entry.data, **entry.options}
    return build_diagnostics_data(cfg, entry.runtime_data.registry)
