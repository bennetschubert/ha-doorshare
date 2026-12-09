"""Switch platform: Enabled, Require PIN, and per-door config switches."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from . import resolve_door_info
from .const import CONF_DOORS
from .links import ShareLink
from .sensor import build_link_device_info

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from . import DoorShareConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DoorShareConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DoorShare configuration switches for each active link."""
    runtime = entry.runtime_data
    cfg = {**entry.data, **entry.options}
    configured_doors = resolve_door_info(hass, list(cfg.get(CONF_DOORS, [])))
    entities: dict[str, list[_BaseLinkSwitch]] = {}

    def _sync(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}
        to_add: list[_BaseLinkSwitch] = []

        for link_id, link in active_by_id.items():
            existing = entities.get(link_id)
            if existing is None:
                group: list[_BaseLinkSwitch] = [
                    DoorShareEnabledSwitch(entry, link),
                    DoorSharePinRequiredSwitch(entry, link),
                    *(
                        DoorShareDoorSwitch(
                            entry, link, door["entity_id"], door["name"]
                        )
                        for door in configured_doors
                    ),
                ]
                entities[link_id] = group
                to_add.extend(group)
            else:
                for sw in existing:
                    sw.update_link(link)

        for stale_id in list(entities):
            if stale_id not in active_by_id:
                entities.pop(stale_id, None)

        if to_add:
            async_add_entities(to_add)

    runtime.platform_sync_callbacks.append(_sync)
    _sync(runtime.registry.list_links())


class _BaseLinkSwitch(SwitchEntity):
    """Base configuration switch belonging to a DoorShare link device."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(
        self, entry: DoorShareConfigEntry, link: ShareLink, suffix: str
    ) -> None:
        self._entry = entry
        self._link = link
        self._attr_unique_id = f"{link.id}_{suffix}"
        self._attr_device_info = build_link_device_info(link)

    def update_link(self, link: ShareLink) -> None:
        """Update link reference and push new state to HA."""
        self._link = link
        if self.hass is not None:
            self.async_write_ha_state()


class DoorShareEnabledSwitch(_BaseLinkSwitch):
    """Temporarily enable or disable a link without revoking it."""

    _attr_translation_key = "enabled"
    _attr_icon = "mdi:key-chain"

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        super().__init__(entry, link, "enabled")

    @property
    def is_on(self) -> bool:
        return self._link.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._entry.runtime_data.async_set_enabled(self._link.id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._entry.runtime_data.async_set_enabled(self._link.id, False)


class DoorSharePinRequiredSwitch(_BaseLinkSwitch):
    """Toggle self-service PIN protection for a link."""

    _attr_translation_key = "pin_required"
    _attr_icon = "mdi:dialpad"

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        super().__init__(entry, link, "pin_required")

    @property
    def is_on(self) -> bool:
        return self._link.pin_required

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._entry.runtime_data.async_set_pin_required(
            self._link.id, True
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._entry.runtime_data.async_set_pin_required(
            self._link.id, False
        )


class DoorShareDoorSwitch(_BaseLinkSwitch):
    """Toggle whether a specific door is allowed for a link."""

    _attr_translation_key = "allow_door"
    _attr_icon = "mdi:door-open"

    def __init__(
        self,
        entry: DoorShareConfigEntry,
        link: ShareLink,
        door_entity_id: str,
        door_name: str,
    ) -> None:
        safe_key = door_entity_id.replace(".", "_")
        super().__init__(entry, link, f"door_{safe_key}")
        self._door_entity_id = door_entity_id
        self._attr_translation_placeholders = {"door": door_name}

    @property
    def is_on(self) -> bool:
        return self._door_entity_id in self._link.doors

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._entry.runtime_data.async_set_door_allowed(
            self._link.id, self._door_entity_id, True
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._entry.runtime_data.async_set_door_allowed(
            self._link.id, self._door_entity_id, False
        )
