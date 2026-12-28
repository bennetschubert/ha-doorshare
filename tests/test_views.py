"""Unit tests for public guest API handler, CSRF checks, and rate limiting."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

from custom_components.doorshare.const import MAX_PIN_ATTEMPTS
from custom_components.doorshare.links import IpRateLimiter, LinkRegistry, ShareLink
from custom_components.doorshare.views import (
    ApiResponse,
    is_https_request,
    is_same_origin,
    process_guest_api,
)


def _run(coro: Any) -> Any:
    return asyncio.run(coro)


def _make_deps() -> tuple[
    LinkRegistry, IpRateLimiter, list[tuple[str, str]], list[str], list[int]
]:
    now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)
    registry = LinkRegistry(clock=lambda: now)
    limiter = IpRateLimiter(max_failures=3, window_seconds=60, clock=lambda: now)
    opened: list[tuple[str, str]] = []
    alerts: list[str] = []
    saves: list[int] = []
    return registry, limiter, opened, alerts, saves


async def _call(
    *,
    registry: LinkRegistry,
    limiter: IpRateLimiter,
    opened: list[tuple[str, str]],
    alerts: list[str],
    saves: list[int],
    body: Any,
    headers: dict[str, str] | None = None,
    host: str = "localhost:8123",
    client_ip: str = "10.0.0.5",
    device_cookie: str | None = None,
) -> ApiResponse:
    async def on_open(link: ShareLink, door: str) -> None:
        opened.append((link.label, door))

    async def on_alert(link: ShareLink) -> None:
        alerts.append(link.label)

    async def on_save() -> None:
        saves.append(1)

    async def run_blocking(fn, *args):  # type: ignore[no-untyped-def]
        return fn(*args)

    return await process_guest_api(
        headers=headers
        if headers is not None
        else {
            "Sec-Fetch-Site": "same-origin",
            "Origin": f"http://{host}",
        },
        host=host,
        client_ip=client_ip,
        device_cookie=device_cookie,
        body=body,
        registry=registry,
        rate_limiter=limiter,
        resolve_doors=lambda ids: [
            {"entity_id": d, "name": d.split(".")[-1].replace("_", " ").title()}
            for d in ids
        ],
        on_open=on_open,
        on_alert=on_alert,
        on_save=on_save,
        run_blocking=run_blocking,
    )


def test_same_origin_and_https_helpers() -> None:
    assert is_same_origin(
        {"Sec-Fetch-Site": "same-origin", "Origin": "https://abc.ui.nabu.casa"},
        "abc.ui.nabu.casa",
    )
    assert not is_same_origin(
        {"Sec-Fetch-Site": "cross-site", "Origin": "https://evil.example"},
        "abc.ui.nabu.casa",
    )
    assert not is_same_origin(
        {"Origin": "https://evil.example"},
        "abc.ui.nabu.casa",
    )
    assert not is_same_origin({}, "abc.ui.nabu.casa")

    assert is_https_request({}, "https")
    assert is_https_request({"X-Forwarded-Proto": "https, http"}, "http")
    assert not is_https_request({}, "http")


def test_cross_site_request_rejected() -> None:
    reg, lim, opened, alerts, saves = _make_deps()
    link = reg.create_link(label="DHL", doors=["button.building_entrance"])

    res = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            headers={"Sec-Fetch-Site": "cross-site", "Origin": "https://evil.com"},
            body={"action": "open", "token": link.token, "door": "button.building_entrance"},
        )
    )
    assert res.status == 403
    assert res.payload == {"ok": False, "status": "forbidden"}
    assert opened == []


def test_info_and_open_without_pin() -> None:
    reg, lim, opened, alerts, saves = _make_deps()
    link = reg.create_link(
        label="DHL",
        doors=["button.building_entrance"],
        valid_until=datetime(2026, 12, 9, 12, 30, 0, tzinfo=UTC),
    )

    info = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "info", "token": link.token},
        )
    )
    assert info.status == 200
    assert info.payload["ok"] is True
    assert info.payload["label"] == "DHL"
    assert info.payload["doors"] == [
        {"entity_id": "button.building_entrance", "name": "Building Entrance"}
    ]

    opened_res = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={
                "action": "open",
                "token": link.token,
                "door": "button.building_entrance",
            },
        )
    )
    assert opened_res.status == 200
    assert opened == [("DHL", "button.building_entrance")]
    assert len(saves) == 1


def test_pin_flow_hides_metadata_and_alerts_on_lockout() -> None:
    reg, _, opened, alerts, saves = _make_deps()
    lim = IpRateLimiter(max_failures=20, window_seconds=300)
    link = reg.create_link(
        label="Neighbour - Sarah",
        doors=["button.building_entrance"],
        pin_required=True,
    )

    # Info before PIN setup leaks no doors/label
    info = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "info", "token": link.token},
        )
    )
    assert info.status == 401
    assert info.payload == {"ok": False, "status": "pin_setup_required"}

    # Claim PIN -> sets cookie & returns doors immediately
    claimed = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "set_pin", "token": link.token, "pin": "4242"},
        )
    )
    assert claimed.status == 200
    assert claimed.set_cookie is not None
    assert claimed.payload["doors"][0]["entity_id"] == "button.building_entrance"

    # Trigger lockout with wrong PINs from another device
    for _ in range(MAX_PIN_ATTEMPTS):
        last = _run(
            _call(
                registry=reg,
                limiter=lim,
                opened=opened,
                alerts=alerts,
                saves=saves,
                body={"action": "verify_pin", "token": link.token, "pin": "0000"},
            )
        )
    assert last.status == 429
    assert last.payload == {"ok": False, "status": "locked_out"}
    assert alerts == ["Neighbour - Sarah"]


def test_ip_rate_limiting_blocks_unknown_token_guessing() -> None:
    reg, lim, opened, alerts, saves = _make_deps()

    for _ in range(3):
        res = _run(
            _call(
                registry=reg,
                limiter=lim,
                opened=opened,
                alerts=alerts,
                saves=saves,
                body={"action": "info", "token": "wrong-token"},
            )
        )
        assert res.status == 403

    # 4th attempt is rate-limited
    blocked = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "info", "token": "wrong-token"},
        )
    )
    assert blocked.status == 429
    assert blocked.payload == {"ok": False, "status": "rate_limited"}


def test_expired_and_disabled_links_trigger_on_denied_without_leaking() -> None:
    now = [datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)]
    reg = LinkRegistry(clock=lambda: now[0])
    lim = IpRateLimiter(max_failures=10, window_seconds=60, clock=lambda: now[0])
    denied_events: list[tuple[str, str]] = []

    link = reg.create_link(
        label="DHL",
        doors=["button.building_entrance"],
        valid_until=now[0] + timedelta(minutes=15),
    )

    async def noop_open(item: ShareLink, door: str) -> None:
        pass

    async def noop_alert(item: ShareLink) -> None:
        pass

    async def noop_save() -> None:
        pass

    async def on_denied(item: ShareLink, reason: str) -> None:
        denied_events.append((item.label, reason))

    # Disable and attempt -> logged as "disabled", zero metadata leaked
    reg.set_enabled(link.id, False)
    res1 = _run(
        process_guest_api(
            headers={"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8123"},
            host="localhost:8123",
            client_ip="10.0.0.5",
            device_cookie=None,
            body={"action": "info", "token": link.token},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [],
            on_open=noop_open,
            on_alert=noop_alert,
            on_denied=on_denied,
            on_save=noop_save,
            run_blocking=lambda fn, *args: asyncio.sleep(0, result=fn(*args)),
        )
    )
    assert res1.status == 403
    assert res1.payload == {"ok": False, "status": "invalid_or_expired"}
    assert denied_events == [("DHL", "disabled")]

    # Re-enable, advance past expiry, and attempt -> logged as "expired"
    reg.set_enabled(link.id, True)
    now[0] += timedelta(minutes=20)
    assert reg.list_links() == []  # hidden from active links immediately
    res2 = _run(
        process_guest_api(
            headers={"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8123"},
            host="localhost:8123",
            client_ip="10.0.0.5",
            device_cookie=None,
            body={"action": "info", "token": link.token},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [],
            on_open=noop_open,
            on_alert=noop_alert,
            on_denied=on_denied,
            on_save=noop_save,
            run_blocking=lambda fn, *args: asyncio.sleep(0, result=fn(*args)),
        )
    )
    assert res2.status == 403
    assert res2.payload == {"ok": False, "status": "invalid_or_expired"}
    assert denied_events == [("DHL", "disabled"), ("DHL", "expired")]


def test_logout_revokes_only_current_device_cookie() -> None:
    reg, lim, opened, alerts, saves = _make_deps()
    link = reg.create_link(
        label="Neighbour - Tom",
        doors=["button.building_entrance"],
        pin_required=True,
    )
    c1 = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "set_pin", "token": link.token, "pin": "1111"},
        )
    ).set_cookie
    c2 = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "verify_pin", "token": link.token, "pin": "1111"},
        )
    ).set_cookie

    # Logout device 1 -> clears cookie & invalidates c1, while c2 stays trusted
    out = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            device_cookie=c1,
            body={"action": "logout", "token": link.token},
        )
    )
    assert out.status == 200
    assert out.clear_cookie is True
    assert reg.inspect(link.token, device_cookie=c1).status == "pin_required"
    assert reg.inspect(link.token, device_cookie=c2).ok is True


def test_removed_configured_door_cannot_be_opened_by_existing_link() -> None:
    reg, lim, opened, alerts, saves = _make_deps()
    link = reg.create_link(
        label="Alex",
        doors=["button.building_entrance", "lock.flat_door"],
    )

    async def on_open(item: ShareLink, door: str) -> None:
        opened.append((item.label, door))

    async def noop_alert(item: ShareLink) -> None:
        pass

    async def noop_save() -> None:
        pass

    # lock.flat_door was removed from integration settings
    res = _run(
        process_guest_api(
            headers={"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8123"},
            host="localhost:8123",
            client_ip="10.0.0.5",
            device_cookie=None,
            body={"action": "open", "token": link.token, "door": "lock.flat_door"},
            registry=reg,
            rate_limiter=lim,
            configured_doors={"button.building_entrance"},
            resolve_doors=lambda ids: [{"entity_id": d, "name": d} for d in ids],
            on_open=on_open,
            on_alert=noop_alert,
            on_save=noop_save,
            run_blocking=lambda fn, *args: asyncio.sleep(0, result=fn(*args)),
        )
    )
    assert res.status == 403
    assert res.payload == {"ok": False, "status": "door_not_allowed"}
    assert opened == []


def test_scheduled_link_returns_valid_from_and_active_returns_expiry_and_note() -> None:
    now = [datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)]
    reg = LinkRegistry(clock=lambda: now[0])
    lim = IpRateLimiter(max_failures=10, window_seconds=60, clock=lambda: now[0])
    denied: list[tuple[str, str]] = []
    start = now[0] + timedelta(hours=2)
    end = now[0] + timedelta(hours=6)

    link = reg.create_link(
        label="Sarah",
        doors=["button.building_entrance"],
        valid_from=start,
        valid_until=end,
        note="  Push firmly — 3rd floor left  ",
    )

    async def on_denied(item: ShareLink, reason: str) -> None:
        denied.append((item.label, reason))

    async def noop_open(item: ShareLink, door: str) -> None:
        pass

    async def noop_alert(item: ShareLink) -> None:
        pass

    async def noop_save() -> None:
        pass

    # Before valid_from: friendly not_yet_valid with start timestamp, no doors/label/note leaked
    early = _run(
        process_guest_api(
            headers={"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8123"},
            host="localhost:8123",
            client_ip="10.0.0.9",
            device_cookie=None,
            body={"action": "info", "token": link.token},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [{"entity_id": d, "name": d} for d in ids],
            on_open=noop_open,
            on_alert=noop_alert,
            on_denied=on_denied,
            on_save=noop_save,
            run_blocking=lambda fn, *args: asyncio.sleep(0, result=fn(*args)),
        )
    )
    assert early.status == 403
    assert early.payload == {
        "ok": False,
        "status": "not_yet_valid",
        "valid_from": start.isoformat(),
    }
    assert denied == [("Sarah", "not_yet_valid")]

    # Once active: returns valid_until and trimmed note
    now[0] = start + timedelta(minutes=1)
    active = _run(
        process_guest_api(
            headers={"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8123"},
            host="localhost:8123",
            client_ip="10.0.0.9",
            device_cookie=None,
            body={"action": "info", "token": link.token},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [{"entity_id": d, "name": d} for d in ids],
            on_open=noop_open,
            on_alert=noop_alert,
            on_denied=on_denied,
            on_save=noop_save,
            run_blocking=lambda fn, *args: asyncio.sleep(0, result=fn(*args)),
        )
    )
    assert active.status == 200
    assert active.payload["valid_until"] == end.isoformat()
    assert active.payload["note"] == "Push firmly — 3rd floor left"

    # Persistence round-trip preserves note
    reloaded = LinkRegistry(clock=lambda: now[0])
    reloaded.load(reg.dump())
    assert reloaded.list_links()[0].note == "Push firmly — 3rd floor left"


def test_ip_rate_limiter_counts_wrong_pins_and_disallowed_doors() -> None:
    reg, lim, opened, alerts, saves = _make_deps()
    link = reg.create_link(
        label="Neighbour",
        doors=["button.building_entrance"],
        pin="4242",
    )

    # 2 wrong PINs + 1 disallowed door = 3 failures (max_failures=3 in _make_deps)
    for _ in range(2):
        res = _run(
            _call(
                registry=reg,
                limiter=lim,
                opened=opened,
                alerts=alerts,
                saves=saves,
                body={"action": "verify_pin", "token": link.token, "pin": "0000"},
            )
        )
        assert res.status == 401

    no_pin_link = reg.create_link(
        label="Courier",
        doors=["button.building_entrance"],
    )
    bad_door = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "open", "token": no_pin_link.token, "door": "lock.flat_door"},
        )
    )
    assert bad_door.status == 403
    assert bad_door.payload == {"ok": False, "status": "door_not_allowed"}

    # Next request from the same IP is rate-limited
    blocked = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "info", "token": link.token},
        )
    )
    assert blocked.status == 429
    assert blocked.payload == {"ok": False, "status": "rate_limited"}


def test_executor_only_runs_pin_hash_and_verify() -> None:
    """Ensure only pure scrypt functions run in the executor, never registry state."""
    from custom_components.doorshare.links import hash_pin, verify_pin_hash

    reg = LinkRegistry()
    link = reg.create_link(
        label="Guest", doors=["button.building_entrance"], pin_required=True
    )
    lim = IpRateLimiter()
    executor_fns: list[object] = []

    async def fake_run_blocking(fn, *args):  # type: ignore[no-untyped-def]
        executor_fns.append(fn)
        return fn(*args)

    async def noop_open(link: ShareLink, door: str) -> None:
        return None

    async def noop_alert(link: ShareLink) -> None:
        return None

    async def noop_save() -> None:
        return None

    headers = {"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8123"}

    res_set = _run(
        process_guest_api(
            headers=headers,
            host="localhost:8123",
            client_ip="1.2.3.4",
            device_cookie=None,
            body={"action": "set_pin", "token": link.token, "pin": "2468"},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [{"id": d, "name": d} for d in ids],
            on_open=noop_open,
            on_alert=noop_alert,
            on_save=noop_save,
            run_blocking=fake_run_blocking,
        )
    )
    assert res_set.status == 200
    assert executor_fns == [hash_pin]

    res_verify = _run(
        process_guest_api(
            headers=headers,
            host="localhost:8123",
            client_ip="1.2.3.4",
            device_cookie=None,
            body={"action": "verify_pin", "token": link.token, "pin": "2468"},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [{"id": d, "name": d} for d in ids],
            on_open=noop_open,
            on_alert=noop_alert,
            on_save=noop_save,
            run_blocking=fake_run_blocking,
        )
    )
    assert res_verify.status == 200
    assert executor_fns == [hash_pin, verify_pin_hash]


def test_non_ascii_token_returns_403_and_counts_toward_rate_limit() -> None:
    reg, lim, opened, alerts, saves = _make_deps()
    reg.create_link(label="Sarah", doors=["button.building_entrance"])

    for _ in range(3):
        res = _run(
            _call(
                registry=reg,
                limiter=lim,
                opened=opened,
                alerts=alerts,
                saves=saves,
                body={"action": "info", "token": "é"},
            )
        )
        assert res.status == 403
        assert res.payload == {"ok": False, "status": "invalid_or_expired"}

    blocked = _run(
        _call(
            registry=reg,
            limiter=lim,
            opened=opened,
            alerts=alerts,
            saves=saves,
            body={"action": "info", "token": "é"},
        )
    )
    assert blocked.status == 429
    assert blocked.payload == {"ok": False, "status": "rate_limited"}
