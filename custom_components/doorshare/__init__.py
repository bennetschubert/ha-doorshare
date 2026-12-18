"""The DoorShare integration."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
import logging
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from .const import (
    ALLOWED_DOOR_DOMAINS,
    CARD_JS_URL,
    CONF_BASE_URL,
    DOMAIN,
    EVENT_ACCESS_DENIED,
    EVENT_DOOR_OPENED,
    EVENT_PIN_LOCKED_OUT,
    GUEST_PAGE_PATH,
    STORAGE_KEY,
    STORAGE_VERSION,
    SUBENTRY_TYPE_LINK,
)
from .links import IpRateLimiter, LinkRegistry, ShareLink, hash_pin, is_valid_pin_format

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

    type DoorShareConfigEntry = ConfigEntry[DoorShareRuntimeData]

_LOGGER = logging.getLogger(__name__)

LOCK_FEATURE_OPEN = 1  # LockEntityFeature.OPEN bitmask
PLATFORMS = ["sensor", "switch"]

SERVICE_CREATE_LINK = "create_link"
SERVICE_LIST_LINKS = "list_links"
SERVICE_REVOKE_LINK = "revoke_link"
SERVICE_RESET_PIN = "reset_pin"


@dataclass
class DoorShareRuntimeData:
    """Runtime data attached to ConfigEntry.runtime_data."""

    registry: LinkRegistry
    rate_limiter: IpRateLimiter
    async_save: Callable[[], Awaitable[None]]
    async_sync_entities: Callable[[], Awaitable[None]]
    hass: HomeAssistant | None = None
    subentry_id_for_link: Callable[[str], str | None] = lambda _: None
    synced_subentry_ids: set[str] = field(default_factory=set)
    suppress_reload: bool = False
    platform_sync_callbacks: list[Callable[[list[ShareLink]], None]] = field(
        default_factory=list
    )

    async def _async_hash_pin_if_needed(self, pin: Any) -> str | None:
        clean_pin = pin.strip() if isinstance(pin, str) else ""
        if not clean_pin:
            return None
        if not is_valid_pin_format(clean_pin):
            raise ValueError("PIN must be 4 to 6 digits")
        if self.hass is not None:
            hashed: str = await self.hass.async_add_executor_job(hash_pin, clean_pin)
            return hashed
        return hash_pin(clean_pin)

    async def async_create_link(self, **kwargs: Any) -> ShareLink:
        """Create a link, persist it, and sync HA entities immediately."""
        pin_hash = await self._async_hash_pin_if_needed(kwargs.pop("pin", None))
        if pin_hash is not None:
            kwargs["pin_hash"] = pin_hash
        link = self.registry.create_link(**kwargs)
        await self.async_save()
        await self.async_sync_entities()
        return link

    async def async_revoke_link(self, link_id: str) -> bool:
        """Revoke a link, persist, and remove its HA entities/device."""
        if not self.registry.revoke_link(link_id):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_reset_pin(self, link_id: str) -> bool:
        """Reset a link's PIN, persist, and refresh its HA sensor."""
        if not self.registry.reset_pin(link_id):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_set_enabled(self, link_id: str, enabled: bool) -> bool:
        """Temporarily enable or disable a link, persist, and sync HA entities."""
        if not self.registry.set_enabled(link_id, enabled):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_set_door_allowed(
        self, link_id: str, door: str, allowed: bool
    ) -> bool:
        """Toggle a door on an active link, persist, and sync HA entities."""
        if not self.registry.set_door_allowed(link_id, door, allowed):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_set_pin_required(self, link_id: str, required: bool) -> bool:
        """Toggle PIN requirement on a link, persist, and sync HA entities."""
        if not self.registry.set_pin_required(link_id, required):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_set_valid_from(
        self, link_id: str, valid_from: datetime
    ) -> bool:
        """Update start timestamp on a link, persist, and sync HA entities."""
        if not self.registry.set_valid_from(link_id, valid_from):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_set_valid_until(
        self, link_id: str, valid_until: datetime | None
    ) -> bool:
        """Update expiration on a link, persist, and sync HA entities."""
        if not self.registry.set_valid_until(link_id, valid_until):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_set_note(self, link_id: str, note: str) -> bool:
        """Update guest note on a link, persist, and sync HA entities."""
        if not self.registry.set_note(link_id, note):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True

    async def async_update_link(
        self,
        link_id: str,
        *,
        doors: list[str],
        label: str,
        note: str,
        valid_from: datetime,
        valid_until: datetime | None,
        pin_required: bool,
        pin: str | None = None,
    ) -> bool:
        """Update a link's editable configuration, persist, and sync HA entities."""
        pin_hash = await self._async_hash_pin_if_needed(pin)
        if not self.registry.update_link(
            link_id,
            doors=doors,
            label=label,
            note=note,
            valid_from=valid_from,
            valid_until=valid_until,
            pin_required=pin_required,
            pin_hash=pin_hash,
        ):
            return False
        await self.async_save()
        await self.async_sync_entities()
        return True


def resolve_base_url(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Resolve the public base URL for generated guest links."""
    from homeassistant.helpers.network import NoURLAvailableError, get_url

    cfg = {**entry.data, **entry.options}
    configured = str(cfg.get(CONF_BASE_URL, "")).strip().rstrip("/")
    if configured:
        return configured

    try:
        return str(get_url(hass, prefer_external=True)).rstrip("/")
    except NoURLAvailableError:
        pass

    for candidate in (hass.config.external_url, hass.config.internal_url):
        if candidate:
            return str(candidate).rstrip("/")

    port = getattr(getattr(hass, "http", None), "server_port", 8123) or 8123
    return f"http://localhost:{port}"


def build_link_url(
    hass: HomeAssistant, entry: ConfigEntry, link: ShareLink
) -> str:
    """Build the full public URL (with fragment token) for a ShareLink."""
    return f"{resolve_base_url(hass, entry)}{GUEST_PAGE_PATH}#{link.token}"


def serialize_link_summary(
    link: ShareLink, now: datetime | None = None
) -> dict[str, Any]:
    """Return a secret-free dict summary of a ShareLink for automations."""
    current = now if now is not None else datetime.now(UTC)
    if not link.enabled:
        status = "disabled"
    elif current < link.valid_from:
        status = "scheduled"
    elif link.is_expired(current):
        status = "expired"
    else:
        status = "active"
    return {
        "id": link.id,
        "label": link.label,
        "doors": list(link.doors),
        "status": status,
        "enabled": link.enabled,
        "valid_from": link.valid_from.isoformat(),
        "valid_until": link.valid_until.isoformat() if link.valid_until else None,
        "pin_required": link.pin_required,
        "pin_state": link.pin_state,
        "use_count": link.use_count,
        "last_used_at": link.last_used_at.isoformat() if link.last_used_at else None,
        "note": link.note,
    }


def resolve_door_info(
    hass: HomeAssistant, entity_ids: list[str]
) -> list[dict[str, str]]:
    """Resolve entity IDs into guest-friendly {entity_id, name} dicts."""
    doors: list[dict[str, str]] = []
    for entity_id in entity_ids:
        state = hass.states.get(entity_id)
        name = (
            str(state.attributes.get("friendly_name") or entity_id)
            if state is not None
            else entity_id
        )
        doors.append({"entity_id": entity_id, "name": name})
    return doors


async def async_trigger_door(hass: HomeAssistant, entity_id: str) -> None:
    """Trigger a configured lock, button, cover, script, or switch entity."""
    domain = entity_id.split(".", 1)[0]
    if domain == "button":
        await hass.services.async_call(
            "button", "press", {"entity_id": entity_id}, blocking=True
        )
    elif domain == "cover":
        await hass.services.async_call(
            "cover", "open_cover", {"entity_id": entity_id}, blocking=True
        )
    elif domain == "script":
        await hass.services.async_call(
            "script", "turn_on", {"entity_id": entity_id}, blocking=True
        )
    elif domain == "switch":
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": entity_id}, blocking=True
        )
    elif domain == "lock":
        state = hass.states.get(entity_id)
        supported = (
            int(state.attributes.get("supported_features", 0))
            if state is not None
            else 0
        )
        service = "open" if (supported & LOCK_FEATURE_OPEN) else "unlock"
        await hass.services.async_call(
            "lock", service, {"entity_id": entity_id}, blocking=True
        )
    else:
        raise ValueError(f"Unsupported door entity domain: {entity_id}")


async def async_record_event(
    hass: HomeAssistant,
    link: ShareLink,
    door_entity_id: str | None = None,
    door_name: str | None = None,
    alert_message: str | None = None,
    deny_reason: str | None = None,
) -> None:
    """Write a Logbook entry on the link's entity and fire a native HA event."""
    if deny_reason is not None:
        message = f"Blocked attempt on {deny_reason.replace('_', ' ')} link '{link.label}'."
    elif alert_message is not None:
        message = alert_message
    else:
        message = f"{door_name} opened via '{link.label}' link."

    if hass.services.has_service("logbook", "log"):
        from homeassistant.helpers import entity_registry as er

        log_data: dict[str, Any] = {
            "name": f"DoorShare: {link.label}",
            "message": message,
            "domain": DOMAIN,
        }
        status_entity_id = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{link.id}_status"
        )
        if status_entity_id:
            log_data["entity_id"] = status_entity_id

        await hass.services.async_call(
            "logbook",
            "log",
            log_data,
            blocking=False,
        )

    if deny_reason is not None:
        hass.bus.async_fire(
            EVENT_ACCESS_DENIED,
            {"link_id": link.id, "label": link.label, "reason": deny_reason},
        )
    elif alert_message is not None:
        hass.bus.async_fire(
            EVENT_PIN_LOCKED_OUT,
            {"link_id": link.id, "label": link.label},
        )
    else:
        hass.bus.async_fire(
            EVENT_DOOR_OPENED,
            {
                "link_id": link.id,
                "label": link.label,
                "door_entity_id": door_entity_id,
                "door_name": door_name,
                "use_count": link.use_count,
            },
        )


def _register_services(hass: HomeAssistant) -> None:
    """Register doorshare.create_link, revoke_link, and reset_pin services."""
    from homeassistant.core import ServiceCall, SupportsResponse
    from homeassistant.exceptions import HomeAssistantError, Unauthorized
    from homeassistant.util import dt as dt_util
    import voluptuous as vol

    async def _require_admin(call: ServiceCall) -> None:
        """Allow system/automations (no user_id) and admin users only."""
        user_id = call.context.user_id
        if user_id is None:
            return
        user = await hass.auth.async_get_user(user_id)
        if user is None or not user.is_admin:
            raise Unauthorized(
                context=call.context,
                permission="admin",
            )

    def _get_entry() -> ConfigEntry:
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries or getattr(entries[0], "runtime_data", None) is None:
            raise HomeAssistantError("DoorShare integration is not configured")
        return entries[0]

    def _parse_dt(value: str | None) -> datetime | None:
        if not value:
            return None
        parsed = dt_util.parse_datetime(value)
        if parsed is None:
            raise HomeAssistantError(f"Invalid datetime format: {value}")
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
        result: datetime = parsed.astimezone(UTC)
        return result

    async def handle_create_link(call: ServiceCall) -> dict[str, Any]:
        await _require_admin(call)
        entry = _get_entry()
        runtime: DoorShareRuntimeData = entry.runtime_data

        requested_doors = [
            str(d).strip() for d in call.data.get("doors", []) if str(d).strip()
        ]
        if not requested_doors:
            raise HomeAssistantError("At least one door entity must be specified")
        invalid_doors = [
            d
            for d in requested_doors
            if d.split(".", 1)[0] not in ALLOWED_DOOR_DOMAINS
            or d.startswith("switch.doorshare_")
        ]
        if invalid_doors:
            raise HomeAssistantError(
                f"Unsupported door entity domain: {', '.join(invalid_doors)}"
            )
        doors = requested_doors

        permanent = bool(call.data.get("permanent", False))
        valid_from = _parse_dt(call.data.get("valid_from"))
        valid_until: datetime | None = None
        if not permanent:
            if call.data.get("valid_until"):
                valid_until = _parse_dt(call.data["valid_until"])
            else:
                minutes = int(call.data.get("duration_minutes", 15))
                start = valid_from or datetime.now(UTC)
                valid_until = start + timedelta(minutes=minutes)

        pin_required = (
            bool(call.data["pin_required"])
            if "pin_required" in call.data
            else permanent
        )

        try:
            link = await runtime.async_create_link(
                label=str(call.data.get("label", "Guest")),
                doors=doors,
                valid_from=valid_from,
                valid_until=valid_until,
                pin_required=pin_required,
                pin=call.data.get("pin"),
                note=str(call.data.get("note", "")),
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

        return {
            "id": link.id,
            "url": build_link_url(hass, entry, link),
            "label": link.label,
            "doors": list(link.doors),
            "valid_from": link.valid_from.isoformat(),
            "valid_until": (
                link.valid_until.isoformat() if link.valid_until else None
            ),
            "pin_required": link.pin_required,
            "note": link.note,
        }

    async def handle_list_links(call: ServiceCall) -> dict[str, Any]:
        await _require_admin(call)
        entry = _get_entry()
        runtime: DoorShareRuntimeData = entry.runtime_data
        label_filter = str(call.data.get("label", "")).strip().lower()
        now = datetime.now(UTC)
        links = runtime.registry.list_links()
        if label_filter:
            links = [
                item for item in links if label_filter in item.label.lower()
            ]
        return {"links": [serialize_link_summary(item, now=now) for item in links]}

    async def handle_revoke_link(call: ServiceCall) -> None:
        await _require_admin(call)
        entry = _get_entry()
        runtime: DoorShareRuntimeData = entry.runtime_data
        if not await runtime.async_revoke_link(str(call.data["link_id"])):
            raise HomeAssistantError("Link not found")

    async def handle_reset_pin(call: ServiceCall) -> None:
        await _require_admin(call)
        entry = _get_entry()
        runtime: DoorShareRuntimeData = entry.runtime_data
        if not await runtime.async_reset_pin(str(call.data["link_id"])):
            raise HomeAssistantError("PIN-protected link not found")

    hass.services.async_register(
        DOMAIN,
        SERVICE_CREATE_LINK,
        handle_create_link,
        schema=vol.Schema(
            {
                vol.Required("doors"): [str],
                vol.Optional("label", default="Guest"): str,
                vol.Optional("duration_minutes"): vol.All(
                    vol.Coerce(int), vol.Range(min=1)
                ),
                vol.Optional("valid_from"): str,
                vol.Optional("valid_until"): str,
                vol.Optional("permanent", default=False): bool,
                vol.Optional("pin_required"): bool,
                vol.Optional("pin"): str,
                vol.Optional("note", default=""): str,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LIST_LINKS,
        handle_list_links,
        schema=vol.Schema({vol.Optional("label", default=""): str}),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_REVOKE_LINK,
        handle_revoke_link,
        schema=vol.Schema({vol.Required("link_id"): str}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESET_PIN,
        handle_reset_pin,
        schema=vol.Schema({vol.Required("link_id"): str}),
    )


async def async_setup_entry(
    hass: HomeAssistant, entry: DoorShareConfigEntry
) -> bool:
    """Set up DoorShare from a config entry."""
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.config_entries import ConfigSubentry
    from homeassistant.helpers import (
        device_registry as dr,
    )
    from homeassistant.helpers import (
        entity_registry as er,
    )
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.storage import Store

    from .views import register_views
    from .websocket import register_websocket_commands

    store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    stored = await store.async_load()

    registry = LinkRegistry()
    if isinstance(stored, dict) and isinstance(stored.get("links"), list):
        registry.load(stored["links"])

    async def _async_save() -> None:
        await store.async_save({"links": registry.dump()})

    def _subentry_id_for_link(link_id: str) -> str | None:
        for subentry in entry.subentries.values():
            if (
                subentry.subentry_type == SUBENTRY_TYPE_LINK
                and subentry.unique_id == link_id
            ):
                return str(subentry.subentry_id)
        return None

    def _sync_subentries(active_links: list[ShareLink]) -> None:
        active_by_id = {link.id: link for link in active_links}
        existing_by_link_id = {
            sub.unique_id: sub
            for sub in entry.subentries.values()
            if sub.subentry_type == SUBENTRY_TYPE_LINK and sub.unique_id
        }

        runtime.suppress_reload = True
        try:
            for link_id, link in active_by_id.items():
                if link_id not in existing_by_link_id:
                    hass.config_entries.async_add_subentry(
                        entry,
                        ConfigSubentry(
                            data=MappingProxyType({"link_id": link.id}),
                            subentry_type=SUBENTRY_TYPE_LINK,
                            title=link.label,
                            unique_id=link.id,
                        ),
                    )
                runtime.synced_subentry_ids.add(link_id)

            for link_id, sub in list(existing_by_link_id.items()):
                if link_id not in active_by_id:
                    runtime.synced_subentry_ids.discard(link_id)
                    hass.config_entries.async_remove_subentry(
                        entry, sub.subentry_id
                    )
        finally:
            runtime.suppress_reload = False

    async def _async_sync_entities(*_: Any) -> None:
        active = registry.list_links()
        active_by_id = {link.id: link for link in active}
        active_ids = set(active_by_id)

        _sync_subentries(active)

        # Let platforms add new entities & refresh existing ones
        for cb in list(runtime.platform_sync_callbacks):
            cb(active)

        # Auto-cleanup expired/revoked and legacy config entities
        ent_reg = er.async_get(hass)
        for ent in list(er.async_entries_for_config_entry(ent_reg, entry.entry_id)):
            link_id = ent.unique_id.split("_", 1)[0]
            obsolete_entity = ent.domain in ("button", "datetime", "text") or (
                ent.domain == "switch" and not ent.unique_id.endswith("_enabled")
            )
            if link_id not in active_ids or obsolete_entity:
                ent_reg.async_remove(ent.entity_id)

        dev_reg = dr.async_get(hass)
        for dev in list(dr.async_entries_for_config_entry(dev_reg, entry.entry_id)):
            dev_link_ids = {
                ident[1] for ident in dev.identifiers if ident[0] == DOMAIN
            }
            if dev_link_ids and not (dev_link_ids & active_ids):
                dev_reg.async_remove_device(dev.id)

    runtime = DoorShareRuntimeData(
        registry=registry,
        rate_limiter=IpRateLimiter(),
        async_save=_async_save,
        async_sync_entities=_async_sync_entities,
        hass=hass,
        subentry_id_for_link=_subentry_id_for_link,
    )
    entry.runtime_data = runtime

    domain_state = hass.data.setdefault(DOMAIN, {})
    if not domain_state.get("registered"):
        register_views(hass)
        register_websocket_commands(hass)
        _register_services(hass)
        card_path = Path(__file__).parent / "www" / "doorshare-card.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_JS_URL, str(card_path), cache_headers=False)]
        )
        add_extra_js_url(hass, CARD_JS_URL)
        domain_state["registered"] = True

    _sync_subentries(registry.list_links())
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_sync_entities()

    entry.async_on_unload(
        async_track_time_interval(
            hass, _async_sync_entities, timedelta(minutes=1)
        )
    )
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: DoorShareConfigEntry
) -> None:
    """Handle options or subentry updates (including revoking deleted subentries)."""
    runtime = getattr(entry, "runtime_data", None)
    if runtime is not None:
        if runtime.suppress_reload:
            return
        current_ids = {
            sub.unique_id
            for sub in entry.subentries.values()
            if sub.subentry_type == SUBENTRY_TYPE_LINK and sub.unique_id
        }
        removed_ids = runtime.synced_subentry_ids - current_ids
        if removed_ids:
            for link_id in removed_ids:
                runtime.registry.revoke_link(link_id)
            await runtime.async_save()
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: DoorShareConfigEntry
) -> bool:
    """Unload a DoorShare config entry."""
    return bool(await hass.config_entries.async_unload_platforms(entry, PLATFORMS))
