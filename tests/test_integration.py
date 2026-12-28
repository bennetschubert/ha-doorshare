"""Tests for diagnostics redaction, door triggering, and non-blocking executor use."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
import json
from pathlib import Path
import re
from typing import Any

import pytest

from custom_components.doorshare.const import (
    CONF_ALLOW_NON_ADMIN,
    CONF_BASE_URL,
    CONF_DOORS,
    CONF_NON_ADMIN_DOORS,
)
from custom_components.doorshare.diagnostics import build_diagnostics_data
from custom_components.doorshare.helpers import (
    LOCK_FEATURE_OPEN,
    async_trigger_door,
    serialize_link_summary,
)
from custom_components.doorshare.links import IpRateLimiter, LinkRegistry, ShareLink
from custom_components.doorshare.views import process_guest_api
from custom_components.doorshare.websocket import (
    _allowed_doors_for_user,
    _user_can_access_link,
    _user_can_manage,
)


@dataclass
class _FakeState:
    attributes: dict[str, Any] = field(default_factory=dict)
    state: str = "ok"


class _FakeStates:
    def __init__(self, states: dict[str, _FakeState]) -> None:
        self._states = states

    def get(self, entity_id: str) -> _FakeState | None:
        return self._states.get(entity_id)


class _FakeServices:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def async_call(
        self,
        domain: str,
        service: str,
        service_data: dict[str, Any],
        blocking: bool = False,
    ) -> None:
        self.calls.append((domain, service, service_data))


class _FakeHass:
    def __init__(self, states: dict[str, _FakeState]) -> None:
        self.states = _FakeStates(states)
        self.services = _FakeServices()


def test_diagnostics_never_exposes_secrets() -> None:
    now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)
    reg = LinkRegistry(clock=lambda: now)
    link = reg.create_link(
        label="Neighbour - Sarah",
        doors=["switch.building_entrance"],
        pin="4321",
    )
    cookie = reg.verify_pin(link.token, "4321").device_cookie
    assert cookie is not None

    diag = build_diagnostics_data(
        {
            CONF_DOORS: ["switch.building_entrance"],
            CONF_BASE_URL: "https://secret.ui.nabu.casa",
        },
        reg,
    )
    serialized = json.dumps(diag)

    assert diag["active_link_count"] == 1
    assert diag["custom_base_url_configured"] is True
    assert diag["active_links"][0]["trusted_device_count"] == 1
    assert link.token not in serialized
    assert cookie not in serialized
    assert link.pin_hash is not None and link.pin_hash not in serialized
    assert "secret.ui.nabu.casa" not in serialized


def test_async_trigger_door_dispatches_all_supported_domains() -> None:
    hass = _FakeHass(
        {
            "button.buzzer": _FakeState(state="unknown"),
            "cover.garage_door": _FakeState(state="closed"),
            "switch.esphome_unlock": _FakeState(state="off"),
            "script.open_gate": _FakeState(state="off"),
            "lock.with_open": _FakeState({"supported_features": LOCK_FEATURE_OPEN}),
            "lock.unlock_only": _FakeState({"supported_features": 0}),
            "lock.offline": _FakeState(state="unavailable"),
        }
    )

    asyncio.run(async_trigger_door(hass, "button.buzzer"))
    asyncio.run(async_trigger_door(hass, "cover.garage_door"))
    asyncio.run(async_trigger_door(hass, "switch.esphome_unlock"))
    asyncio.run(async_trigger_door(hass, "script.open_gate"))
    asyncio.run(async_trigger_door(hass, "lock.with_open"))
    asyncio.run(async_trigger_door(hass, "lock.unlock_only"))

    assert hass.services.calls == [
        ("button", "press", {"entity_id": "button.buzzer"}),
        ("cover", "open_cover", {"entity_id": "cover.garage_door"}),
        ("switch", "turn_on", {"entity_id": "switch.esphome_unlock"}),
        ("script", "turn_on", {"entity_id": "script.open_gate"}),
        ("lock", "open", {"entity_id": "lock.with_open"}),
        ("lock", "unlock", {"entity_id": "lock.unlock_only"}),
    ]

    with pytest.raises(ValueError, match="Unsupported door entity domain"):
        asyncio.run(async_trigger_door(hass, "light.hallway"))

    with pytest.raises(RuntimeError, match="Door entity is unavailable"):
        asyncio.run(async_trigger_door(hass, "lock.deleted"))

    with pytest.raises(RuntimeError, match="Door entity is unavailable"):
        asyncio.run(async_trigger_door(hass, "lock.offline"))


def test_pin_operations_use_non_blocking_executor() -> None:
    now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)
    reg = LinkRegistry(clock=lambda: now)
    lim = IpRateLimiter(clock=lambda: now)
    link = reg.create_link(
        label="Sarah", doors=["button.building_entrance"], pin_required=True
    )
    executor_calls: list[str] = []

    async def fake_executor(func: Any, *args: Any) -> Any:
        executor_calls.append(func.__name__)
        return func(*args)

    async def noop_open(item: ShareLink, door: str) -> None:
        pass

    async def noop_alert(item: ShareLink) -> None:
        pass

    async def noop_save() -> None:
        pass

    res1 = asyncio.run(
        process_guest_api(
            headers={
                "Sec-Fetch-Site": "same-origin",
                "Origin": "http://localhost:8123",
            },
            host="localhost:8123",
            client_ip="10.0.0.1",
            device_cookie=None,
            body={"action": "set_pin", "token": link.token, "pin": "2468"},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [{"entity_id": d, "name": d} for d in ids],
            on_open=noop_open,
            on_alert=noop_alert,
            on_save=noop_save,
            run_blocking=fake_executor,
        )
    )
    assert res1.status == 200

    res2 = asyncio.run(
        process_guest_api(
            headers={
                "Sec-Fetch-Site": "same-origin",
                "Origin": "http://localhost:8123",
            },
            host="localhost:8123",
            client_ip="10.0.0.1",
            device_cookie=None,
            body={"action": "verify_pin", "token": link.token, "pin": "2468"},
            registry=reg,
            rate_limiter=lim,
            resolve_doors=lambda ids: [{"entity_id": d, "name": d} for d in ids],
            on_open=noop_open,
            on_alert=noop_alert,
            on_save=noop_save,
            run_blocking=fake_executor,
        )
    )
    assert res2.status == 200
    assert executor_calls == ["hash_pin", "verify_pin_hash"]


def _flatten_keys(obj: dict[str, Any], prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in obj.items():
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(_flatten_keys(value, full))
        else:
            out[full] = str(value)
    return out


def test_translations_match_english_and_guest_page() -> None:
    root = Path(__file__).resolve().parent.parent / "custom_components" / "doorshare"
    trans_dir = root / "translations"
    en_flat = _flatten_keys(json.loads((trans_dir / "en.json").read_text("utf-8")))
    guest_html = (root / "www" / "guest.html").read_text("utf-8")
    card_js = (root / "www" / "doorshare-card.js").read_text("utf-8")
    placeholder_re = re.compile(r"\{(\w+)\}")

    lang_files = sorted(trans_dir.glob("*.json"))
    assert len(lang_files) >= 6

    for path in lang_files:
        lang = path.stem
        flat = _flatten_keys(json.loads(path.read_text("utf-8")))
        assert set(flat.keys()) == set(en_flat.keys()), f"Key mismatch in {path.name}"
        for key, en_val in en_flat.items():
            assert set(placeholder_re.findall(flat[key])) == set(
                placeholder_re.findall(en_val)
            ), f"Placeholder mismatch in {path.name}:{key}"
        assert f"\n        {lang}: {{" in guest_html, f"Missing {lang} in guest.html"
        assert f"\n  {lang}: {{" in card_js, f"Missing {lang} in doorshare-card.js"


def test_serialize_link_summary_is_secret_free_and_accurate() -> None:
    now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)
    reg = LinkRegistry(clock=lambda: now)
    link = reg.create_link(
        label="Airbnb - Alex",
        doors=["cover.garage_door"],
        pin="5678",
        note="Park on the left",
    )
    cookie = reg.verify_pin(link.token, "5678").device_cookie
    assert cookie is not None

    summary = serialize_link_summary(link, now=now)
    serialized = json.dumps(summary)
    assert summary["id"] == link.id
    assert summary["label"] == "Airbnb - Alex"
    assert summary["status"] == "active"
    assert summary["pin_state"] == "set"
    assert summary["note"] == "Park on the left"
    assert summary["valid_from"] == now.isoformat()
    assert link.token not in serialized
    assert cookie not in serialized
    assert link.pin_hash is not None and link.pin_hash not in serialized


@dataclass
class _FakePerms:
    allowed_control: set[str]

    def check_entity(self, entity_id: str, key: str) -> bool:
        return key == "control" and entity_id in self.allowed_control


@dataclass
class _FakeUser:
    is_admin: bool
    permissions: _FakePerms


@dataclass
class _FakeEntry:
    data: dict[str, Any]
    options: dict[str, Any] = field(default_factory=dict)


def test_non_admin_authorization_is_fail_closed_and_enforces_ha_permissions() -> None:
    admin = _FakeUser(is_admin=True, permissions=_FakePerms(set()))
    housemate = _FakeUser(
        is_admin=False,
        permissions=_FakePerms({"switch.building", "cover.garage"}),
    )

    # Disabled by default -> non-admin denied
    entry_disabled: Any = _FakeEntry(data={CONF_ALLOW_NON_ADMIN: False})
    assert _user_can_manage(entry_disabled, housemate) is False
    assert _user_can_manage(entry_disabled, admin) is True

    # Enabled with empty allowlist -> fail-closed (no doors allowed for non-admin)
    entry_empty: Any = _FakeEntry(
        data={CONF_ALLOW_NON_ADMIN: True, CONF_NON_ADMIN_DOORS: []}
    )
    assert _allowed_doors_for_user(entry_empty, housemate) == []
    assert _user_can_access_link(entry_empty, housemate, ["switch.building"]) is False

    # Allowlist has switch.building + lock.flat, but housemate only has HA control on switch.building
    entry_scoped: Any = _FakeEntry(
        data={
            CONF_ALLOW_NON_ADMIN: True,
            CONF_NON_ADMIN_DOORS: ["switch.building", "lock.flat"],
        }
    )
    assert _allowed_doors_for_user(entry_scoped, housemate) == ["switch.building"]
    assert _user_can_access_link(entry_scoped, housemate, ["switch.building"]) is True
    assert _user_can_access_link(entry_scoped, housemate, ["lock.flat"]) is False
    assert _user_can_access_link(entry_scoped, housemate, ["cover.garage"]) is False
    assert (
        _user_can_access_link(entry_scoped, housemate, ["switch.building", "lock.flat"])
        is False
    )

    # Admin retains full access
    assert _allowed_doors_for_user(entry_scoped, admin) is None
    assert (
        _user_can_access_link(entry_scoped, admin, ["lock.flat", "cover.garage"])
        is True
    )


def test_runtime_data_hashes_pins_in_executor() -> None:
    """Verify DoorShareRuntimeData offloads PIN hashing to hass executor."""
    from custom_components.doorshare import DoorShareRuntimeData
    from custom_components.doorshare.links import hash_pin, verify_pin_hash

    reg = LinkRegistry()
    executor_calls: list[str] = []

    class _FakeHassForRuntime:
        async def async_add_executor_job(self, func: Any, *args: Any) -> Any:
            executor_calls.append(func.__name__)
            return func(*args)

    async def noop() -> None:
        return None

    fake_hass: Any = _FakeHassForRuntime()
    runtime = DoorShareRuntimeData(
        registry=reg,
        rate_limiter=IpRateLimiter(),
        async_save=noop,
        async_sync_entities=noop,
        hass=fake_hass,
    )

    link = asyncio.run(
        runtime.async_create_link(
            label="Cleaner",
            doors=["lock.front_door"],
            pin_required=True,
            pin="1234",
        )
    )
    assert executor_calls == ["hash_pin"]
    assert link.pin_hash is not None
    assert verify_pin_hash("1234", link.pin_hash)

    updated = asyncio.run(
        runtime.async_update_link(
            link.id,
            doors=["lock.front_door"],
            label="Cleaner",
            note="",
            valid_from=link.valid_from,
            valid_until=link.valid_until,
            pin_required=True,
            pin="5678",
        )
    )
    assert updated is True
    assert executor_calls == ["hash_pin", "hash_pin"]
    assert link.pin_hash is not None
    assert verify_pin_hash("5678", link.pin_hash)
    assert hash_pin is not None


def test_parse_local_datetime_and_localhost_base_url_warning(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verify invalid non-empty datetimes raise ValueError and localhost fallback logs."""
    import sys
    import types

    from custom_components.doorshare.helpers import (
        parse_local_datetime,
        resolve_base_url,
    )

    class _NoUrlError(Exception):
        pass

    dt_mod: Any = types.ModuleType("homeassistant.util.dt")
    dt_mod.parse_datetime = lambda s: (
        datetime.fromisoformat(s) if s == "2026-12-28T15:00:00" else None
    )
    dt_mod.get_default_time_zone = lambda: UTC

    net_mod: Any = types.ModuleType("homeassistant.helpers.network")
    net_mod.NoURLAvailableError = _NoUrlError
    net_mod.get_url = lambda *a, **kw: (_ for _ in ()).throw(_NoUrlError())

    monkeypatch.setitem(sys.modules, "homeassistant", types.ModuleType("homeassistant"))
    monkeypatch.setitem(
        sys.modules, "homeassistant.util", types.ModuleType("homeassistant.util")
    )
    monkeypatch.setitem(sys.modules, "homeassistant.util.dt", dt_mod)
    monkeypatch.setitem(
        sys.modules, "homeassistant.helpers", types.ModuleType("homeassistant.helpers")
    )
    monkeypatch.setitem(sys.modules, "homeassistant.helpers.network", net_mod)

    assert parse_local_datetime(None) is None
    assert parse_local_datetime("   ") is None
    assert parse_local_datetime("2026-12-28T15:00:00") == datetime(
        2026, 12, 28, 15, 0, tzinfo=UTC
    )
    with pytest.raises(ValueError, match="Invalid datetime format"):
        parse_local_datetime("not-a-date")

    fake_hass: Any = types.SimpleNamespace(
        config=types.SimpleNamespace(external_url=None, internal_url=None),
        http=types.SimpleNamespace(server_port=8123),
    )
    entry: Any = _FakeEntry(data={})
    with caplog.at_level("WARNING"):
        url = resolve_base_url(fake_hass, entry)
    assert url == "http://localhost:8123"
    assert "falling back to http://localhost:8123" in caplog.text
