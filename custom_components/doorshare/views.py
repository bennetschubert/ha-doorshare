"""Public guest HTTP views (requires_auth = False) and testable request handler."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from html import escape as html_escape
import json
import logging
from pathlib import Path
import secrets
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

from .const import (
    COOKIE_MAX_AGE_SECONDS,
    COOKIE_NAME,
    GUEST_API_PATH,
    GUEST_PAGE_PATH,
    GUEST_PREVIEW_PATH,
    MAX_API_BODY_BYTES,
)
from .links import (
    ActionResult,
    IpRateLimiter,
    LinkRegistry,
    ShareLink,
    hash_pin,
    verify_pin_hash,
)

if TYPE_CHECKING:
    from aiohttp import web
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ApiResponse:
    """Framework-independent HTTP response returned by process_guest_api."""

    status: int
    payload: dict[str, Any]
    set_cookie: str | None = None
    clear_cookie: bool = False


def is_same_origin(headers: Mapping[str, str], host: str) -> bool:
    """Verify Sec-Fetch-Site and/or Origin headers match the request Host."""
    lower = {k.lower(): v for k, v in headers.items()}

    sec_fetch_site = lower.get("sec-fetch-site", "").strip().lower()
    origin = lower.get("origin", "").strip()
    if not sec_fetch_site and not origin:
        return False

    if sec_fetch_site and sec_fetch_site not in ("same-origin", "none"):
        return False

    if origin:
        parsed = urlparse(origin)
        if not parsed.netloc or parsed.netloc.lower() != host.lower():
            return False

    return True


def is_https_request(headers: Mapping[str, str], scheme: str) -> bool:
    """Detect whether the client connected over HTTPS (direct or via proxy)."""
    if scheme.lower() == "https":
        return True
    lower = {k.lower(): v for k, v in headers.items()}
    forwarded = lower.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return forwarded == "https"


async def process_guest_api(
    *,
    headers: Mapping[str, str],
    host: str,
    client_ip: str,
    device_cookie: str | None,
    body: Any,
    registry: LinkRegistry,
    rate_limiter: IpRateLimiter,
    configured_doors: set[str] | None = None,
    resolve_doors: Callable[[list[str]], list[dict[str, str]]],
    on_open: Callable[[ShareLink, str], Awaitable[None]],
    on_alert: Callable[[ShareLink], Awaitable[None]],
    on_denied: Callable[[ShareLink, str], Awaitable[None]] | None = None,
    on_save: Callable[[], Awaitable[None]],
    run_blocking: Callable[..., Awaitable[Any]],
) -> ApiResponse:
    """Process a POST /api/doorshare request."""
    if not is_same_origin(headers, host):
        return ApiResponse(status=403, payload={"ok": False, "status": "forbidden"})

    if rate_limiter.is_limited(client_ip):
        return ApiResponse(status=429, payload={"ok": False, "status": "rate_limited"})

    if not isinstance(body, dict):
        return ApiResponse(
            status=400, payload={"ok": False, "status": "invalid_request"}
        )

    action = body.get("action")
    token = body.get("token")
    if not isinstance(action, str) or not isinstance(token, str) or not token:
        rate_limiter.record_failure(client_ip)
        return ApiResponse(
            status=400, payload={"ok": False, "status": "invalid_request"}
        )

    if action == "info":
        result = registry.inspect(token, device_cookie=device_cookie)
    elif action == "set_pin":
        pin = body.get("pin", "")
        pin_str = pin if isinstance(pin, str) else ""
        prep_err = registry.prepare_set_pin(token, pin_str)
        if prep_err is not None:
            result = prep_err
        else:
            pin_hash = await run_blocking(hash_pin, pin_str)
            result = registry.apply_set_pin_hash(token, pin_hash)
        if result.ok:
            await on_save()
    elif action == "verify_pin":
        pin = body.get("pin", "")
        pin_str = pin if isinstance(pin, str) else ""
        prep_err, stored_hash = registry.prepare_verify_pin(token, pin_str)
        if prep_err is not None:
            result = prep_err
        elif stored_hash is None:
            result = ActionResult(
                ok=False, status="pin_setup_required", http_status=401
            )
        else:
            verified = await run_blocking(verify_pin_hash, pin_str, stored_hash)
            result = registry.finish_verify_pin(token, verified)
        if result.alert_owner and result.link is not None:
            await on_alert(result.link)
        if result.ok or result.status in ("invalid_pin", "locked_out"):
            await on_save()
    elif action == "open":
        door = body.get("door")
        if not isinstance(door, str) or not door:
            return ApiResponse(
                status=400, payload={"ok": False, "status": "invalid_request"}
            )
        if configured_doors is not None and door not in configured_doors:
            rate_limiter.record_failure(client_ip)
            return ApiResponse(
                status=403, payload={"ok": False, "status": "door_not_allowed"}
            )
        result = registry.authorize_open(token, door, device_cookie=device_cookie)
        if result.ok and result.link is not None:
            try:
                await on_open(result.link, door)
            except Exception as err:
                registry.rollback_open(result.link, door)
                _LOGGER.warning(
                    "Failed to open door %s via link '%s': %s",
                    door,
                    result.link.id,
                    err,
                )
                return ApiResponse(
                    status=502,
                    payload={"ok": False, "status": "door_failed"},
                )
            await on_save()
    elif action == "logout":
        result = registry.revoke_device_cookie(token, device_cookie)
        if result.link is not None:
            await on_save()
        return ApiResponse(
            status=200,
            payload={"ok": True, "status": "logged_out"},
            clear_cookie=True,
        )
    else:
        return ApiResponse(
            status=400, payload={"ok": False, "status": "invalid_action"}
        )

    if result.status in ("invalid_or_expired", "invalid_pin", "door_not_allowed"):
        rate_limiter.record_failure(client_ip)
    if (
        result.status in ("invalid_or_expired", "not_yet_valid")
        and on_denied is not None
        and result.link is not None
        and result.deny_reason is not None
    ):
        await on_denied(result.link, result.deny_reason)

    payload: dict[str, Any] = {"ok": result.ok, "status": result.status}
    if result.status == "not_yet_valid" and result.link is not None:
        payload["valid_from"] = result.link.valid_from.isoformat()
    elif result.ok and result.link is not None:
        visible_doors = (
            [d for d in result.link.doors if d in configured_doors]
            if configured_doors is not None
            else result.link.doors
        )
        payload["doors"] = resolve_doors(visible_doors)
        payload["label"] = result.link.label
        payload["pin_required"] = result.link.pin_required
        payload["valid_until"] = (
            result.link.valid_until.isoformat()
            if result.link.valid_until is not None
            else None
        )
        if result.link.note:
            payload["note"] = result.link.note

    return ApiResponse(
        status=result.http_status,
        payload=payload,
        set_cookie=result.device_cookie,
    )


def register_views(hass: HomeAssistant) -> None:
    """Register the public guest page and JSON API views in Home Assistant."""
    from aiohttp import web
    from homeassistant.components.http import HomeAssistantView

    from .const import DOMAIN
    from .helpers import async_record_event, async_trigger_door, resolve_door_info

    guest_html_path = Path(__file__).parent / "www" / "guest.html"
    preview_png_path = Path(__file__).parent / "www" / "preview.png"
    page_base_headers = {
        "Cache-Control": "no-store",
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Cross-Origin-Resource-Policy": "same-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    }

    class GuestPageView(HomeAssistantView):
        """Serve the self-contained mobile guest unlock page."""

        url = GUEST_PAGE_PATH
        name = "doorshare:guest_page"
        requires_auth = False

        async def get(self, request: web.Request) -> web.Response:
            html = await hass.async_add_executor_job(guest_html_path.read_text, "utf-8")
            scheme = (
                "https" if is_https_request(request.headers, request.scheme) else "http"
            )
            og_image_url = html_escape(
                f"{scheme}://{request.host}{GUEST_PREVIEW_PATH}", quote=True
            )
            nonce = secrets.token_urlsafe(16)
            html = html.replace("__OG_IMAGE_URL__", og_image_url).replace(
                "__CSP_NONCE__", nonce
            )
            headers = {
                **page_base_headers,
                "Content-Security-Policy": (
                    "default-src 'none'; "
                    f"style-src 'nonce-{nonce}'; "
                    f"script-src 'nonce-{nonce}'; "
                    "img-src 'self' data:; "
                    "connect-src 'self'; "
                    "frame-ancestors 'none'"
                ),
            }
            return web.Response(
                text=html,
                content_type="text/html",
                headers=headers,
            )

    class PreviewImageView(HomeAssistantView):
        """Serve the Open Graph preview image for messenger link previews."""

        url = GUEST_PREVIEW_PATH
        name = "doorshare:preview_image"
        requires_auth = False

        async def get(self, request: web.Request) -> web.Response:
            data = await hass.async_add_executor_job(preview_png_path.read_bytes)
            return web.Response(
                body=data,
                content_type="image/png",
                headers={
                    "Cache-Control": "public, max-age=86400",
                    "X-Content-Type-Options": "nosniff",
                },
            )

    class GuestApiView(HomeAssistantView):
        """Handle same-origin JSON API calls from the guest page."""

        url = GUEST_API_PATH
        name = "doorshare:guest_api"
        requires_auth = False

        async def post(self, request: web.Request) -> web.Response:
            entries = hass.config_entries.async_entries(DOMAIN)
            if not entries or getattr(entries[0], "runtime_data", None) is None:
                return web.json_response(
                    {"ok": False, "status": "not_configured"}, status=503
                )
            entry = entries[0]
            runtime = entry.runtime_data
            api_headers = {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Cross-Origin-Resource-Policy": "same-origin",
            }
            if request.content_type != "application/json":
                return web.json_response(
                    {"ok": False, "status": "unsupported_media_type"},
                    status=415,
                    headers=api_headers,
                )

            raw_body = await request.content.read(MAX_API_BODY_BYTES + 1)
            if len(raw_body) > MAX_API_BODY_BYTES:
                return web.json_response(
                    {"ok": False, "status": "payload_too_large"},
                    status=413,
                    headers=api_headers,
                )

            try:
                body = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                body = None

            async def _on_open(link: ShareLink, door_entity_id: str) -> None:
                await async_trigger_door(hass, door_entity_id)
                door_info = resolve_door_info(hass, [door_entity_id])
                door_name = door_info[0]["name"] if door_info else door_entity_id
                await async_record_event(
                    hass,
                    link,
                    door_entity_id=door_entity_id,
                    door_name=door_name,
                )

            async def _on_alert(link: ShareLink) -> None:
                await async_record_event(
                    hass,
                    link,
                    alert_message=(
                        f"5 failed PIN attempts on '{link.label}' link — "
                        "temporarily locked for 15 minutes."
                    ),
                )

            async def _on_denied(link: ShareLink, reason: str) -> None:
                await async_record_event(hass, link, deny_reason=reason)

            async def _on_save() -> None:
                await runtime.async_save()
                await runtime.async_sync_entities()

            api_res = await process_guest_api(
                headers=request.headers,
                host=request.host,
                client_ip=request.remote or "unknown",
                device_cookie=request.cookies.get(COOKIE_NAME),
                body=body,
                registry=runtime.registry,
                rate_limiter=runtime.rate_limiter,
                resolve_doors=lambda ids: resolve_door_info(hass, ids),
                on_open=_on_open,
                on_alert=_on_alert,
                on_denied=_on_denied,
                on_save=_on_save,
                run_blocking=hass.async_add_executor_job,
            )

            response = web.json_response(
                api_res.payload,
                status=api_res.status,
                headers=api_headers,
            )
            if api_res.clear_cookie:
                response.del_cookie(COOKIE_NAME, path=GUEST_API_PATH)
            elif api_res.set_cookie is not None:
                response.set_cookie(
                    COOKIE_NAME,
                    api_res.set_cookie,
                    max_age=COOKIE_MAX_AGE_SECONDS,
                    path=GUEST_API_PATH,
                    httponly=True,
                    samesite="Strict",
                    secure=is_https_request(request.headers, request.scheme),
                )
            return response

    hass.http.register_view(GuestPageView())
    hass.http.register_view(PreviewImageView())
    hass.http.register_view(GuestApiView())
