"""DateTime platform: editable 'Valid from' and 'Valid until' per active link."""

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
    """Set up 'Valid from' and 'Valid until' datetime entities for active links."""
    runtime = entry.runtime_data
    entities: dict[str, tuple[DoorShareValidFromDateTime, DoorShareValidUntilDateTime]] = {}

    def _sync(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}
        to_add: list[DateTimeEntity] = []

        for link_id, link in active_by_id.items():
            existing = entities.get(link_id)
            if existing is None:
                pair = (
                    DoorShareValidFromDateTime(entry, link),
                    DoorShareValidUntilDateTime(entry, link),
                )
                entities[link_id] = pair
                to_add.extend(pair)
            else:
                for ent in existing:
                    ent.update_link(link)

        for stale_id in list(entities):
            if stale_id not in active_by_id:
                entities.pop(stale_id, None)

        if to_add:
            async_add_entities(to_add)

    runtime.platform_sync_callbacks.append(_sync)
    _sync(runtime.registry.list_links())


class _DoorShareDateTimeBase(DateTimeEntity):
    """Shared base for editable DoorShare link timestamp entities."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink, suffix: str) -> None:
        self._entry = entry
        self._link = link
        self._attr_unique_id = f"{link.id}_{suffix}"
        self._attr_device_info = build_link_device_info(link)

    def update_link(self, link: ShareLink) -> None:
        """Update link reference and push new state to HA."""
        self._link = link
        if self.hass is not None:
            self.async_write_ha_state()


class DoorShareValidFromDateTime(_DoorShareDateTimeBase):
    """Editable start timestamp for a DoorShare link."""

    _attr_translation_key = "valid_from"
    _attr_icon = "mdi:calendar-start"

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        super().__init__(entry, link, "valid_from")

    @property
    def native_value(self) -> datetime | None:
        """Return start UTC datetime."""
        return self._link.valid_from

    async def async_set_value(self, value: datetime) -> None:
        """Update the link's start timestamp."""
        try:
            await self._entry.runtime_data.async_set_valid_from(
                self._link.id, value
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err


class DoorShareValidUntilDateTime(_DoorShareDateTimeBase):
    """Editable expiration timestamp for a DoorShare link (None = permanent)."""

    _attr_translation_key = "valid_until"
    _attr_icon = "mdi:calendar-end"

    def __init__(self, entry: DoorShareConfigEntry, link: ShareLink) -> None:
        super().__init__(entry, link, "valid_until")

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
