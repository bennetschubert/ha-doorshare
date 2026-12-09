"""Text platform: editable 'Guest note' per active link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.text import TextEntity
from homeassistant.const import EntityCategory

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
    """Set up 'Guest note' text entities for active links."""
    runtime = entry.runtime_data
    entities: dict[str, DoorShareNoteText] = {}

    def _sync(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}
        to_add: list[DoorShareNoteText] = []

        for link_id, link in active_by_id.items():
            existing = entities.get(link_id)
            if existing is None:
                ent = DoorShareNoteText(entry, link)
                entities[link_id] = ent
                to_add.append(ent)
            else:
                existing.update_link(link)

        for stale_id in list(entities):
            if stale_id not in active_by_id:
                entities.pop(stale_id, None)

        if to_add:
            async_add_entities(to_add)

    runtime.platform_sync_callbacks.append(_sync)
    _sync(runtime.registry.list_links())


class DoorShareNoteText(TextEntity):
    """Editable guest note displayed on the DoorShare guest page."""

    _attr_has_entity_name = True
    _attr_translation_key = "note"
    _attr_icon = "mdi:note-text-outline"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False
    _attr_native_max = 200

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        self._entry = entry
        self._link = link
        self._attr_unique_id = f"{link.id}_note"
        self._attr_device_info = build_link_device_info(link)

    def update_link(self, link: ShareLink) -> None:
        """Update link reference and push new state to HA."""
        self._link = link
        if self.hass is not None:
            self.async_write_ha_state()

    @property
    def native_value(self) -> str:
        """Return the current guest note."""
        return self._link.note

    async def async_set_value(self, value: str) -> None:
        """Update the link's guest note."""
        await self._entry.runtime_data.async_set_note(self._link.id, value)
