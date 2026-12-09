"""DateTime platform: editable 'Valid until' expiration per active link."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from homeassistant.components.datetime import DateTimeEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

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
    """Set up 'Valid until' datetime entities for active links."""
    runtime = entry.runtime_data
    entities: dict[str, DoorShareValidUntilDateTime] = {}

    def _sync(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}
        to_add: list[DoorShareValidUntilDateTime] = []

        for link_id, link in active_by_id.items():
            existing = entities.get(link_id)
            if existing is None:
                dt_ent = DoorShareValidUntilDateTime(entry, link)
                entities[link_id] = dt_ent
                to_add.append(dt_ent)
            else:
                existing.update_link(link)

        for stale_id in list(entities):
            if stale_id not in active_by_id:
                entities.pop(stale_id, None)

        if to_add:
            async_add_entities(to_add)

    runtime.platform_sync_callbacks.append(_sync)
    _sync(runtime.registry.list_links())


class DoorShareValidUntilDateTime(DateTimeEntity):
    """Editable expiration timestamp for a DoorShare link (None = permanent)."""

    _attr_has_entity_name = True
    _attr_translation_key = "valid_until"
    _attr_icon = "mdi:calendar-clock"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        self._entry = entry
        self._link = link
        self._attr_unique_id = f"{link.id}_valid_until"
        self._attr_device_info = build_link_device_info(link)

    def update_link(self, link: ShareLink) -> None:
        """Update link reference and push new state to HA."""
        self._link = link
        if self.hass is not None:
            self.async_write_ha_state()

    @property
    def native_value(self) -> datetime | None:
        """Return expiration UTC datetime, or None for permanent links."""
        return self._link.valid_until

    async def async_set_value(self, value: datetime) -> None:
        """Update the link's expiration timestamp."""
        try:
            await self._entry.runtime_data.async_set_valid_until(
                self._link.id, value
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
