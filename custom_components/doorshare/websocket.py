"""WebSocket API for the DoorShare Lovelace dashboard card."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from .const import (
    CONF_ALLOW_NON_ADMIN,
    CONF_NON_ADMIN_DOORS,
    DOMAIN,
    DURATION_OPTIONS,
)
from .helpers import (
    build_link_url,
    compute_preset_expiry,
    make_qr_data_uri,
    parse_local_datetime,
    serialize_link_summary,
    validate_door_entities,
)

if TYPE_CHECKING:
    from homeassistant.auth.models import User
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

    from .links import ShareLink


def _user_can_manage(entry: ConfigEntry, user: User | None) -> bool:
    if user is None:
        return False
    if user.is_admin:
        return True
    cfg = {**entry.data, **entry.options}
    return bool(cfg.get(CONF_ALLOW_NON_ADMIN, False))


def _user_has_ha_control(user: Any, entity_id: str) -> bool:
    """Verify the HA user has control permission for entity_id."""
    if user is None:
        return False
    if getattr(user, "is_admin", False):
        return True
    perms = getattr(user, "permissions", None)
    if perms is None or not hasattr(perms, "check_entity"):
        return False
    return bool(perms.check_entity(entity_id, "control"))


def _allowed_doors_for_user(entry: ConfigEntry, user: Any) -> list[str] | None:
    """Return door allowlist for non-admins (None means all supported doors for admins)."""
    if user is not None and getattr(user, "is_admin", False):
        return None
    cfg = {**entry.data, **entry.options}
    doors = [
        str(d).strip() for d in cfg.get(CONF_NON_ADMIN_DOORS, []) if str(d).strip()
    ]
    return [d for d in doors if _user_has_ha_control(user, d)]


def _user_can_access_link(entry: ConfigEntry, user: Any, doors: list[str]) -> bool:
    """Return True if user is authorized to manage a link covering the given doors."""
    if user is None:
        return False
    if getattr(user, "is_admin", False):
        return True
    allowed = _allowed_doors_for_user(entry, user)
    if not allowed or not doors:
        return False
    allowed_set = set(allowed)
    return all(d in allowed_set for d in doors)


def register_websocket_commands(hass: HomeAssistant) -> None:
    """Register WebSocket commands used by the DoorShare Lovelace card."""
    from homeassistant.components import websocket_api
    import voluptuous as vol

    def _require_entry(
        connection: websocket_api.ActiveConnection, msg: dict[str, Any]
    ) -> ConfigEntry | None:
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries or getattr(entries[0], "runtime_data", None) is None:
            connection.send_error(
                msg["id"], "not_configured", "DoorShare is not configured"
            )
            return None
        entry = entries[0]
        if not _user_can_manage(entry, connection.user):
            connection.send_error(msg["id"], "unauthorized", "Admin access required")
            return None
        return entry

    def _require_link(
        entry: ConfigEntry,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> ShareLink | None:
        link: ShareLink | None = next(
            (
                item
                for item in entry.runtime_data.registry.list_links()
                if item.id == msg["link_id"]
            ),
            None,
        )
        if link is None:
            connection.send_error(msg["id"], "not_found", "Link not found")
            return None
        if not _user_can_access_link(entry, connection.user, link.doors):
            connection.send_error(
                msg["id"], "unauthorized", "Not authorized for all doors on this link"
            )
            return None
        return link

    @websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/list"})
    @websocket_api.async_response
    async def ws_list(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = _require_entry(connection, msg)
        if entry is None:
            return
        now = datetime.now(UTC)
        links = [
            serialize_link_summary(link, now=now)
            for link in entry.runtime_data.registry.list_links()
            if _user_can_access_link(entry, connection.user, link.doors)
        ]
        connection.send_result(
            msg["id"],
            {
                "links": links,
                "allowed_doors": _allowed_doors_for_user(entry, connection.user),
            },
        )

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/create",
            vol.Required("doors"): [str],
            vol.Optional("duration", default="15m"): vol.In(DURATION_OPTIONS),
            vol.Optional("valid_from", default=""): str,
            vol.Optional("valid_until", default=""): str,
            vol.Optional("label", default=""): str,
            vol.Optional("note", default=""): str,
            vol.Optional("pin_required", default=False): bool,
            vol.Optional("pin", default=""): str,
        }
    )
    @websocket_api.async_response
    async def ws_create(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = _require_entry(connection, msg)
        if entry is None:
            return

        try:
            doors = validate_door_entities(msg["doors"])
        except ValueError as err:
            connection.send_error(msg["id"], "invalid_format", str(err))
            return

        allowed = _allowed_doors_for_user(entry, connection.user)
        if allowed is not None and any(d not in allowed for d in doors):
            connection.send_error(
                msg["id"], "unauthorized", "Door not allowed for non-admin users"
            )
            return

        duration = str(msg.get("duration", "15m"))
        valid_from: datetime | None = None
        valid_until: datetime | None = None
        if duration == "custom":
            try:
                valid_from = parse_local_datetime(str(msg.get("valid_from", "")))
                valid_until = parse_local_datetime(str(msg.get("valid_until", "")))
            except ValueError:
                connection.send_error(
                    msg["id"], "invalid_format", "Select a valid expiration date/time"
                )
                return
            if valid_until is None:
                connection.send_error(
                    msg["id"], "invalid_format", "Select a valid expiration date/time"
                )
                return
        else:
            valid_until = compute_preset_expiry(duration)

        try:
            link = await entry.runtime_data.async_create_link(
                label=str(msg.get("label", "")).strip() or "Guest",
                doors=doors,
                valid_from=valid_from,
                valid_until=valid_until,
                pin_required=bool(msg.get("pin_required", False)),
                pin=str(msg.get("pin", "")).strip() or None,
                note=str(msg.get("note", "")).strip(),
            )
        except ValueError as err:
            connection.send_error(msg["id"], "invalid_format", str(err))
            return

        url = build_link_url(hass, entry, link)
        connection.send_result(
            msg["id"],
            {
                "link": serialize_link_summary(link),
                "url": url,
                "qr_data_uri": make_qr_data_uri(url),
            },
        )

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/get_share",
            vol.Required("link_id"): str,
        }
    )
    @websocket_api.async_response
    async def ws_get_share(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = _require_entry(connection, msg)
        if entry is None:
            return
        link = _require_link(entry, connection, msg)
        if link is None:
            return
        url = build_link_url(hass, entry, link)
        connection.send_result(
            msg["id"],
            {
                "label": link.label,
                "url": url,
                "qr_data_uri": make_qr_data_uri(url),
            },
        )

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/toggle",
            vol.Required("link_id"): str,
            vol.Required("enabled"): bool,
        }
    )
    @websocket_api.async_response
    async def ws_toggle(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = _require_entry(connection, msg)
        if entry is None:
            return
        if _require_link(entry, connection, msg) is None:
            return
        await entry.runtime_data.async_set_enabled(msg["link_id"], msg["enabled"])
        connection.send_result(msg["id"], {"ok": True})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/revoke",
            vol.Required("link_id"): str,
        }
    )
    @websocket_api.async_response
    async def ws_revoke(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = _require_entry(connection, msg)
        if entry is None:
            return
        if _require_link(entry, connection, msg) is None:
            return
        await entry.runtime_data.async_revoke_link(msg["link_id"])
        connection.send_result(msg["id"], {"ok": True})

    websocket_api.async_register_command(hass, ws_list)
    websocket_api.async_register_command(hass, ws_create)
    websocket_api.async_register_command(hass, ws_get_share)
    websocket_api.async_register_command(hass, ws_toggle)
    websocket_api.async_register_command(hass, ws_revoke)
