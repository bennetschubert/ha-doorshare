"""Shared DoorShare helpers (URL/QR generation, datetime parsing, HA entity actions)."""

from __future__ import annotations

from base64 import b64encode
from datetime import UTC, datetime, timedelta
import io
import logging
from typing import TYPE_CHECKING, Any

from .const import (
    ALLOWED_DOOR_DOMAINS,
    CONF_BASE_URL,
    DOMAIN,
    EVENT_ACCESS_DENIED,
    EVENT_DOOR_OPENED,
    EVENT_PIN_LOCKED_OUT,
    GUEST_PAGE_PATH,
)
from .links import ShareLink

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import DeviceInfo

LOCK_FEATURE_OPEN = 1  # LockEntityFeature.OPEN bitmask
_LOGGER = logging.getLogger(__name__)
_DOMAIN_SERVICES = {
    "button": "press",
    "cover": "open_cover",
    "script": "turn_on",
    "switch": "turn_on",
}


def validate_door_entities(doors: list[str]) -> list[str]:
    """Strip, deduplicate, and validate door entity IDs."""
    clean = list(dict.fromkeys(str(d).strip() for d in doors if str(d).strip()))
    if not clean:
        raise ValueError("Select at least one door")
    if any(
        d.split(".", 1)[0] not in ALLOWED_DOOR_DOMAINS
        or d.startswith("switch.doorshare_")
        for d in clean
    ):
        raise ValueError("Unsupported door entity")
    return clean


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
    fallback = f"http://localhost:{port}"
    _LOGGER.warning(
        "No external or internal Home Assistant URL available; falling back to %s. "
        "Configure a Public Base URL in DoorShare settings so guest links work remotely.",
        fallback,
    )
    return fallback


def build_link_url(hass: HomeAssistant, entry: ConfigEntry, link: ShareLink) -> str:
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


def build_link_device_info(link: ShareLink) -> DeviceInfo:
    """Return consistent DeviceInfo for all entities belonging to a link."""
    from homeassistant.helpers.device_registry import DeviceInfo as _DeviceInfo

    return _DeviceInfo(
        identifiers={(DOMAIN, link.id)},
        name=f"DoorShare: {link.label}",
        manufacturer="DoorShare",
        model="Permanent Link" if link.valid_until is None else "Temporary Link",
    )


def make_qr_data_uri(url: str, *, min_width: int = 0) -> str:
    """Return a rounded SVG data URI for the QR code."""
    import segno

    qr = segno.make(url)
    w, h = qr.symbol_size(scale=5, border=2)
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=5, border=2, xmldecl=False, light=None, dark="#000")
    inner_svg = buf.getvalue().decode("utf-8")
    canvas_w = max(min_width, w)
    offset_x = (canvas_w - w) // 2
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_w} {h}" '
        f'width="{canvas_w}" height="{h}">'
        f'<rect x="{offset_x}" y="0" width="{w}" height="{h}" rx="12" fill="#ffffff"/>'
        f'<g transform="translate({offset_x},0)">{inner_svg}</g>'
        f"</svg>"
    )
    return "data:image/svg+xml;base64," + b64encode(svg.encode("utf-8")).decode("ascii")


def parse_local_datetime(value: str | None) -> datetime | None:
    """Parse a local/ISO datetime string into UTC, raising ValueError if invalid."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    from homeassistant.util import dt as dt_util

    parsed = dt_util.parse_datetime(text)
    if parsed is None:
        raise ValueError(f"Invalid datetime format: {text}")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    result: datetime = parsed.astimezone(UTC)
    return result


def compute_preset_expiry(preset: str) -> datetime | None:
    """Compute a UTC expiry datetime for a duration preset."""
    from homeassistant.util import dt as dt_util

    now_local: datetime = dt_util.now()
    if preset == "15m":
        return (now_local + timedelta(minutes=15)).astimezone(UTC)
    if preset == "1h":
        return (now_local + timedelta(hours=1)).astimezone(UTC)
    if preset == "today":
        end = now_local.replace(hour=23, minute=59, second=59, microsecond=999999)
        return end.astimezone(UTC)
    if preset == "weekend":
        days_until_sunday = (6 - now_local.weekday()) % 7 or 7
        end = (now_local + timedelta(days=days_until_sunday)).replace(
            hour=23, minute=59, second=59, microsecond=999999
        )
        return end.astimezone(UTC)
    return None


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
    if domain not in _DOMAIN_SERVICES and domain != "lock":
        raise ValueError(f"Unsupported door entity domain: {entity_id}")

    state = hass.states.get(entity_id)
    if state is None or getattr(state, "state", None) == "unavailable":
        raise RuntimeError(f"Door entity is unavailable: {entity_id}")

    if domain in _DOMAIN_SERVICES:
        await hass.services.async_call(
            domain, _DOMAIN_SERVICES[domain], {"entity_id": entity_id}, blocking=True
        )
    else:
        supported = int(state.attributes.get("supported_features", 0))
        service = "open" if (supported & LOCK_FEATURE_OPEN) else "unlock"
        await hass.services.async_call(
            "lock", service, {"entity_id": entity_id}, blocking=True
        )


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
        message = (
            f"Blocked attempt on {deny_reason.replace('_', ' ')} link '{link.label}'."
        )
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

        await hass.services.async_call("logbook", "log", log_data, blocking=False)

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
