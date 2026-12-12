"""WebSocket API for the DoorShare Lovelace dashboard card."""

from __future__ import annotations

from base64 import b64encode
from datetime import UTC, datetime, timedelta
import io
from typing import TYPE_CHECKING, Any

from .const import (
    ALLOWED_DOOR_DOMAINS,
    CONF_ALLOW_NON_ADMIN,
    CONF_NON_ADMIN_DOORS,
    DOMAIN,
)

if TYPE_CHECKING:
    from homeassistant.auth.models import User
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant


def _make_qr_data_uri(url: str) -> str:
    """Return a rounded SVG data URI for the QR code, or empty string if unavailable."""
    try:
        import segno
    except ImportError:
        return ""
    qr = segno.make(url)
    w, h = qr.symbol_size(scale=5, border=2)
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=5, border=2, xmldecl=False, light=None, dark="#000")
    inner_svg = buf.getvalue().decode("utf-8")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}">'
        f'<rect width="{w}" height="{h}" rx="12" fill="#ffffff"/>'
        f"{inner_svg}</svg>"
    )
    return "data:image/svg+xml;base64," + b64encode(svg.encode("utf-8")).decode("ascii")


def _parse_local_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    from homeassistant.util import dt as dt_util

    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    result: datetime = parsed.astimezone(UTC)
    return result


def _compute_preset_expiry(preset: str) -> datetime | None:
    from homeassistant.util import dt as dt_util

    now_local: datetime = dt_util.now()
    if preset == "15m":
        return (now_local + timedelta(minutes=15)).astimezone(UTC)
    if preset == "1h":
        return (now_local + timedelta(hours=1)).astimezone(UTC)
    if preset == "today":
        end = now_local.replace(hour=23, minute=59, second=59, microsecond=0)
        return end.astimezone(UTC)
    if preset == "weekend":
        days_until_sunday = (6 - now_local.weekday()) % 7 or 7
        end = (now_local + timedelta(days=days_until_sunday)).replace(
            hour=23, minute=59, second=59, microsecond=0
        )
        return end.astimezone(UTC)
    return None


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
        str(d).strip()
        for d in cfg.get(CONF_NON_ADMIN_DOORS, [])
        if str(d).strip()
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

    from . import build_link_url, serialize_link_summary

    def _get_entry() -> ConfigEntry | None:
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries or getattr(entries[0], "runtime_data", None) is None:
            return None
        return entries[0]

    @websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/list"})
    @websocket_api.async_response
    async def ws_list(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = _get_entry()
        if entry is None:
            connection.send_error(msg["id"], "not_configured", "DoorShare is not configured")
            return
        if not _user_can_manage(entry, connection.user):
            connection.send_error(msg["id"], "unauthorized", "Admin access required")
            return

        runtime = entry.runtime_data
        now = datetime.now(UTC)
        links = [
            serialize_link_summary(link, now=now)
            for link in runtime.registry.list_links()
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
            vol.Optional("duration", default="15m"): vol.In(
                ["15m", "1h", "today", "weekend", "permanent", "custom"]
            ),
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
        entry = _get_entry()
        if entry is None:
            connection.send_error(msg["id"], "not_configured", "DoorShare is not configured")
            return
        if not _user_can_manage(entry, connection.user):
            connection.send_error(msg["id"], "unauthorized", "Admin access required")
            return

        doors = [str(d).strip() for d in msg["doors"] if str(d).strip()]
        if not doors:
            connection.send_error(msg["id"], "invalid_format", "Select at least one door")
            return
        if any(
            d.split(".", 1)[0] not in ALLOWED_DOOR_DOMAINS
            or d.startswith("switch.doorshare_")
            for d in doors
        ):
            connection.send_error(msg["id"], "invalid_format", "Unsupported door entity")
            return

        allowed = _allowed_doors_for_user(entry, connection.user)
        if allowed is not None and any(d not in allowed for d in doors):
            connection.send_error(msg["id"], "unauthorized", "Door not allowed for non-admin users")
            return

        duration = str(msg.get("duration", "15m"))
        valid_from: datetime | None = None
        valid_until: datetime | None = None
        if duration == "custom":
            valid_from = _parse_local_datetime(str(msg.get("valid_from", "")).strip())
            valid_until = _parse_local_datetime(str(msg.get("valid_until", "")).strip())
            if valid_until is None:
                connection.send_error(
                    msg["id"], "invalid_format", "Select a valid expiration date/time"
                )
                return
        else:
            valid_until = _compute_preset_expiry(duration)

        runtime = entry.runtime_data
        try:
            link = await runtime.async_create_link(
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
                "qr_data_uri": _make_qr_data_uri(url),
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
        entry = _get_entry()
        if entry is None:
            connection.send_error(msg["id"], "not_configured", "DoorShare is not configured")
            return
        if not _user_can_manage(entry, connection.user):
            connection.send_error(msg["id"], "unauthorized", "Admin access required")
            return

        runtime = entry.runtime_data
        link = next(
            (item for item in runtime.registry.list_links() if item.id == msg["link_id"]),
            None,
        )
        if link is None:
            connection.send_error(msg["id"], "not_found", "Link not found")
            return
        if not _user_can_access_link(entry, connection.user, link.doors):
            connection.send_error(
                msg["id"], "unauthorized", "Not authorized for all doors on this link"
            )
            return

        url = build_link_url(hass, entry, link)
        connection.send_result(
            msg["id"],
            {
                "label": link.label,
                "url": url,
                "qr_data_uri": _make_qr_data_uri(url),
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
        entry = _get_entry()
        if entry is None:
            connection.send_error(msg["id"], "not_configured", "DoorShare is not configured")
            return
        if not _user_can_manage(entry, connection.user):
            connection.send_error(msg["id"], "unauthorized", "Admin access required")
            return

        link = next(
            (item for item in entry.runtime_data.registry.list_links() if item.id == msg["link_id"]),
            None,
        )
        if link is None:
            connection.send_error(msg["id"], "not_found", "Link not found")
            return
        if not _user_can_access_link(entry, connection.user, link.doors):
            connection.send_error(
                msg["id"], "unauthorized", "Not authorized for all doors on this link"
            )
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
        entry = _get_entry()
        if entry is None:
            connection.send_error(msg["id"], "not_configured", "DoorShare is not configured")
            return
        if not _user_can_manage(entry, connection.user):
            connection.send_error(msg["id"], "unauthorized", "Admin access required")
            return

        link = next(
            (item for item in entry.runtime_data.registry.list_links() if item.id == msg["link_id"]),
            None,
        )
        if link is None:
            connection.send_error(msg["id"], "not_found", "Link not found")
            return
        if not _user_can_access_link(entry, connection.user, link.doors):
            connection.send_error(
                msg["id"], "unauthorized", "Not authorized for all doors on this link"
            )
            return

        await entry.runtime_data.async_revoke_link(msg["link_id"])
        connection.send_result(msg["id"], {"ok": True})

    websocket_api.async_register_command(hass, ws_list)
    websocket_api.async_register_command(hass, ws_create)
    websocket_api.async_register_command(hass, ws_get_share)
    websocket_api.async_register_command(hass, ws_toggle)
    websocket_api.async_register_command(hass, ws_revoke)
