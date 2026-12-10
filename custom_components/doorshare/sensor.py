"""Sensor platform: Status, Last used, and Uses sensors per active link."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN
from .links import ShareLink

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from . import DoorShareConfigEntry


def build_link_device_info(link: ShareLink) -> DeviceInfo:
    """Return consistent DeviceInfo for all entities belonging to a link."""
    return DeviceInfo(
        identifiers={(DOMAIN, link.id)},
        name=f"DoorShare: {link.label}",
        manufacturer="DoorShare",
        model="Permanent Link" if link.valid_until is None else "Temporary Link",
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DoorShareConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DoorShare link sensors with dynamic add/refresh."""
    runtime = entry.runtime_data
    entities: dict[str, list[_BaseLinkSensor]] = {}

    def _sync(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}

        for link_id, link in active_by_id.items():
            existing = entities.get(link_id)
            if existing is None:
                group: list[_BaseLinkSensor] = [
                    DoorShareStatusSensor(link),
                    DoorShareLastUsedSensor(link),
                    DoorShareUseCountSensor(link),
                ]
                entities[link_id] = group
                async_add_entities(
                    group,
                    config_subentry_id=runtime.subentry_id_for_link(link_id),
                )
            else:
                for sensor in existing:
                    sensor.update_link(link)

        for stale_id in list(entities):
            if stale_id not in active_by_id:
                entities.pop(stale_id, None)

    runtime.platform_sync_callbacks.append(_sync)
    _sync(runtime.registry.list_links())


class _BaseLinkSensor(SensorEntity):
    """Base sensor for an active Share Link (never exposes token or URL)."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, link: ShareLink, suffix: str) -> None:
        self._link = link
        self._attr_unique_id = f"{link.id}_{suffix}"
        self._attr_device_info = build_link_device_info(link)

    def update_link(self, link: ShareLink) -> None:
        """Update link reference and push new state to HA."""
        self._link = link
        if self.hass is not None:
            self.async_write_ha_state()


class DoorShareStatusSensor(_BaseLinkSensor):
    """Shows whether the link is active, scheduled, or disabled."""

    _attr_translation_key = "status"
    _attr_icon = "mdi:key-variant"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["active", "scheduled", "disabled"]

    def __init__(self, link: ShareLink) -> None:
        super().__init__(link, "status")

    @property
    def native_value(self) -> str:
        """Return 'disabled', 'scheduled', or 'active'."""
        if not self._link.enabled:
            return "disabled"
        if datetime.now(UTC) < self._link.valid_from:
            return "scheduled"
        return "active"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose non-secret link metadata (never token or URL)."""
        return {
            "link_id": self._link.id,
            "label": self._link.label,
            "doors": list(self._link.doors),
            "valid_from": self._link.valid_from.isoformat(),
            "valid_until": (
                self._link.valid_until.isoformat()
                if self._link.valid_until
                else None
            ),
            "pin_state": self._link.pin_state,
        }


class DoorShareLastUsedSensor(_BaseLinkSensor):
    """Shows when the link was last used to open a door."""

    _attr_translation_key = "last_used"
    _attr_icon = "mdi:clock-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, link: ShareLink) -> None:
        super().__init__(link, "last_used")

    @property
    def native_value(self) -> datetime | None:
        """Return the last_used_at UTC timestamp, or None if unused."""
        return self._link.last_used_at


class DoorShareUseCountSensor(_BaseLinkSensor):
    """Shows how many times the link has opened a door."""

    _attr_translation_key = "uses"
    _attr_icon = "mdi:counter"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, link: ShareLink) -> None:
        super().__init__(link, "uses")

    @property
    def native_value(self) -> int:
        """Return total number of times this link was used."""
        return self._link.use_count
