"""Switch platform: Enabled toggle per active link."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from .helpers import build_link_device_info
from .links import ShareLink

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from . import DoorShareConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DoorShareConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DoorShare Enabled switches for each active link."""
    runtime = entry.runtime_data
    entities: dict[str, DoorShareEnabledSwitch] = {}

    def _sync(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}

        for link_id, link in active_by_id.items():
            existing = entities.get(link_id)
            if existing is None:
                sw = DoorShareEnabledSwitch(entry, link)
                entities[link_id] = sw
                async_add_entities(
                    [sw],
                    config_subentry_id=runtime.subentry_id_for_link(link_id),
                )
            else:
                existing.update_link(link)

        for stale_id in list(entities):
            if stale_id not in active_by_id:
                entities.pop(stale_id, None)

    runtime.platform_sync_callbacks.append(_sync)
    _sync(runtime.registry.list_links())


class DoorShareEnabledSwitch(SwitchEntity):
    """Temporarily enable or disable a link without revoking it."""

    _attr_has_entity_name = True
    _attr_translation_key = "enabled"
    _attr_icon = "mdi:key-chain"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        self._entry = entry
        self._link = link
        self._attr_unique_id = f"{link.id}_enabled"
        self._attr_device_info = build_link_device_info(link)

    def update_link(self, link: ShareLink) -> None:
        """Update link reference and push new state to HA."""
        self._link = link
        if self.hass is not None:
            self.async_write_ha_state()

    @property
    def is_on(self) -> bool:
        """Return True if the link is currently enabled."""
        return self._link.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable this share link."""
        await self._entry.runtime_data.async_set_enabled(self._link.id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Temporarily disable this share link."""
        await self._entry.runtime_data.async_set_enabled(self._link.id, False)
