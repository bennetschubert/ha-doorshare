"""Unit tests for LinkRegistry, PINs, device cookies, and IpRateLimiter."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.doorshare.const import (
    LOCKOUT_MINUTES,
    MAX_PIN_ATTEMPTS,
)
from custom_components.doorshare.links import IpRateLimiter, LinkRegistry, ShareLink


def _update(reg: LinkRegistry, link: ShareLink, **overrides: Any) -> bool:
    return reg.update_link(
        link.id,
        doors=overrides.get("doors", list(link.doors)),
        label=overrides.get("label", link.label),
        note=overrides.get("note", link.note),
        valid_from=overrides.get("valid_from", link.valid_from),
        valid_until=overrides.get("valid_until", link.valid_until),
        pin_required=overrides.get("pin_required", link.pin_required),
        pin=overrides.get("pin"),
    )


class FakeClock:
    """Deterministic UTC clock for instant time-based tests."""

    def __init__(self, start: datetime | None = None) -> None:
        self.now = start or datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs: float) -> datetime:
        self.now += timedelta(**kwargs)
        return self.now


def test_create_link_defaults_and_validation() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="  ",
        doors=["button.building_entrance", "button.building_entrance"],
        valid_until=clock.now + timedelta(minutes=15),
    )
    assert link.label == "Guest"
    assert link.doors == ["button.building_entrance"]
    assert len(link.token) >= 32
    assert link.pin_state == "none"

    with pytest.raises(ValueError, match="At least one door"):
        reg.create_link(doors=[])

    with pytest.raises(ValueError, match="valid_until must be after valid_from"):
        reg.create_link(
            doors=["button.building_entrance"],
            valid_from=clock.now,
            valid_until=clock.now,
        )


def test_time_limited_and_scheduled_links() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    # Scheduled 1 hour from now, valid for 2 hours
    link = reg.create_link(
        label="Alex",
        doors=["button.building_entrance", "lock.flat_door"],
        valid_from=clock.now + timedelta(hours=1),
        valid_until=clock.now + timedelta(hours=3),
    )

    # Visible to owner in active list, but not yet usable by guest
    assert [item.id for item in reg.list_links()] == [link.id]
    assert reg.inspect(link.token).status == "not_yet_valid"

    # Advance into valid window
    clock.advance(hours=1)
    res = reg.inspect(link.token)
    assert res.ok and res.link is not None
    assert res.link.label == "Alex"

    # Advance past expiry -> immediately pruned from list_links()
    clock.advance(hours=2)
    assert reg.inspect(link.token).status == "invalid_or_expired"
    assert reg.list_links() == []


def test_permanent_link_and_door_scoping() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="Neighbour - Sarah",
        doors=["button.building_entrance"],
        valid_until=None,
    )

    # Still active a year later
    clock.advance(days=365)
    open_ok = reg.authorize_open(link.token, "button.building_entrance")
    assert open_ok.ok
    assert link.use_count == 1
    assert link.last_used_at == clock.now
    assert open_ok.device_cookie is None

    # Disallowed flat door is rejected without incrementing use_count
    denied = reg.authorize_open(link.token, "lock.flat_door")
    assert not denied.ok
    assert denied.status == "door_not_allowed"
    assert denied.http_status == 403
    assert link.use_count == 1


def test_self_service_pin_and_multi_device_cookies() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="Neighbour - Tom",
        doors=["button.building_entrance"],
        valid_until=None,
        pin_required=True,
    )
    assert link.pin_state == "pending"

    # Unclaimed link leaks NO metadata on inspect
    info = reg.inspect(link.token)
    assert not info.ok
    assert info.status == "pin_setup_required"
    assert info.http_status == 401
    assert info.link is None

    # Invalid PIN formats rejected
    for bad_pin in ("", "123", "1234567", "12ab"):
        bad = reg.set_pin(link.token, bad_pin)
        assert not bad.ok and bad.status == "invalid_pin_format"

    # Claim link with a valid 4-digit PIN
    claimed = reg.set_pin(link.token, "2580")
    assert claimed.ok
    assert claimed.device_cookie is not None
    assert link.pin_state == "set"
    assert link.pin_hash is not None and "2580" not in link.pin_hash
    phone1_cookie = claimed.device_cookie

    # Second set_pin attempt fails cleanly (no silent verify)
    dup = reg.set_pin(link.token, "9999")
    assert not dup.ok
    assert dup.status == "pin_already_set"
    assert dup.http_status == 409

    # Forwarded link without cookie is blocked AND leaks no metadata
    stranger = reg.inspect(link.token)
    assert not stranger.ok
    assert stranger.status == "pin_required"
    assert stranger.link is None

    # Phone 1 unlocks with 1 tap via device cookie and receives cookie to refresh
    open1 = reg.authorize_open(
        link.token, "button.building_entrance", device_cookie=phone1_cookie
    )
    assert open1.ok
    assert open1.device_cookie == phone1_cookie

    # Phone 2 verifies PIN and gets its own independent device cookie
    verified = reg.verify_pin(link.token, "2580")
    assert verified.ok
    assert verified.device_cookie is not None
    phone2_cookie = verified.device_cookie
    assert phone2_cookie != phone1_cookie

    # Both phones work
    assert reg.inspect(link.token, device_cookie=phone1_cookie).ok
    assert reg.inspect(link.token, device_cookie=phone2_cookie).ok

    # Reset PIN wipes hash and ALL trusted devices
    assert reg.reset_pin(link.id) is True
    assert link.pin_state == "pending"
    assert (
        reg.inspect(link.token, device_cookie=phone1_cookie).status
        == "pin_setup_required"
    )
    assert (
        reg.inspect(link.token, device_cookie=phone2_cookie).status
        == "pin_setup_required"
    )


def test_pin_brute_force_lockout_and_recovery() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="Neighbour - Sarah",
        doors=["button.building_entrance"],
        pin_required=True,
    )
    reg.set_pin(link.token, "1234")

    for _ in range(MAX_PIN_ATTEMPTS - 1):
        res = reg.verify_pin(link.token, "0000")
        assert not res.ok
        assert res.status == "invalid_pin"
        assert res.alert_owner is False

    # 5th failed attempt triggers lockout + owner alert
    locked = reg.verify_pin(link.token, "0000")
    assert not locked.ok
    assert locked.status == "locked_out"
    assert locked.http_status == 429
    assert locked.alert_owner is True

    # Even the correct PIN is rejected during lockout
    during = reg.verify_pin(link.token, "1234")
    assert not during.ok and during.status == "locked_out"
    assert reg.inspect(link.token).status == "locked_out"

    # After lockout expires, correct PIN works again
    clock.advance(minutes=LOCKOUT_MINUTES)
    recovered = reg.verify_pin(link.token, "1234")
    assert recovered.ok and recovered.device_cookie is not None


def test_revoke_removes_link_and_invalidates_cookie() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="Old Neighbour",
        doors=["button.building_entrance"],
        pin_required=True,
    )
    cookie = reg.set_pin(link.token, "4321").device_cookie

    assert reg.revoke_link(link.id) is True
    assert reg.revoke_link(link.id) is False
    assert reg.inspect(link.token, device_cookie=cookie).status == "invalid_or_expired"
    assert reg.list_links() == []


def test_dump_and_load_roundtrip() -> None:
    clock = FakeClock()
    reg1 = LinkRegistry(clock=clock)
    link = reg1.create_link(
        label="DHL",
        doors=["button.building_entrance"],
        valid_until=clock.now + timedelta(minutes=30),
        pin_required=True,
    )
    cookie = reg1.set_pin(link.token, "7890").device_cookie
    reg1.authorize_open(link.token, "button.building_entrance", device_cookie=cookie)

    snapshot = reg1.dump()

    reg2 = LinkRegistry(clock=clock)
    reg2.load(snapshot)
    res = reg2.inspect(link.token, device_cookie=cookie)
    assert res.ok and res.link is not None
    assert res.link.label == "DHL"
    assert res.link.use_count == 1
    assert res.link.pin_state == "set"


def test_ip_rate_limiter_sliding_window() -> None:
    clock = FakeClock()
    limiter = IpRateLimiter(max_failures=3, window_seconds=60, clock=clock)

    assert not limiter.is_limited("1.2.3.4")
    limiter.record_failure("1.2.3.4")
    limiter.record_failure("1.2.3.4")
    assert not limiter.is_limited("1.2.3.4")
    limiter.record_failure("1.2.3.4")
    assert limiter.is_limited("1.2.3.4")
    assert not limiter.is_limited("5.6.7.8")

    # Expires after window passes
    clock.advance(seconds=61)
    assert not limiter.is_limited("1.2.3.4")


def test_update_doors_pin_required_and_valid_until() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="Alex",
        doors=["button.building_entrance"],
        valid_until=clock.now + timedelta(hours=1),
        pin_required=False,
    )

    # Update doors
    assert (
        _update(reg, link, doors=["button.building_entrance", "lock.flat_door"]) is True
    )
    assert link.doors == ["button.building_entrance", "lock.flat_door"]

    # Enable PIN -> link becomes pending; set PIN; disable PIN -> clears hash & cookies
    assert _update(reg, link, doors=["lock.flat_door"], pin_required=True) is True
    assert link.doors == ["lock.flat_door"]
    assert link.pin_state == "pending"
    cookie = reg.set_pin(link.token, "1357").device_cookie
    assert link.pin_state == "set" and cookie is not None

    assert _update(reg, link, pin_required=False) is True
    assert link.pin_state == "none"
    assert link.pin_hash is None
    assert link.device_hashes == []

    # Extend valid_until
    new_end = clock.now + timedelta(hours=5)
    assert _update(reg, link, valid_until=new_end) is True
    assert link.valid_until == new_end

    with pytest.raises(ValueError, match="valid_until must be after valid_from"):
        _update(reg, link, valid_until=clock.now - timedelta(minutes=1))


def test_temporary_disable_and_reenable_preserves_pin_and_cookie() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    link = reg.create_link(
        label="Neighbour - Sarah",
        doors=["button.building_entrance"],
        pin_required=True,
    )
    cookie = reg.set_pin(link.token, "5678").device_cookie
    assert reg.inspect(link.token, device_cookie=cookie).ok

    # Disable temporarily -> blocked for guests, still listed for owner
    assert reg.set_enabled(link.id, False) is True
    assert reg.inspect(link.token, device_cookie=cookie).status == "invalid_or_expired"
    assert (
        reg.authorize_open(
            link.token, "button.building_entrance", device_cookie=cookie
        ).status
        == "invalid_or_expired"
    )
    assert [item.id for item in reg.list_links()] == [link.id]

    # Re-enable -> same PIN & device cookie still work immediately
    assert reg.set_enabled(link.id, True) is True
    assert reg.authorize_open(
        link.token, "button.building_entrance", device_cookie=cookie
    ).ok


def test_device_hashes_capped_at_max_trusted_devices() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)
    link = reg.create_link(
        label="Neighbour", doors=["button.building_entrance"], pin_required=True
    )
    first = reg.set_pin(link.token, "1234").device_cookie
    cookies = [first]
    for _ in range(12):
        cookies.append(reg.verify_pin(link.token, "1234").device_cookie)

    assert len(link.device_hashes) == 10
    assert reg.inspect(link.token, device_cookie=first).status == "pin_required"
    assert reg.inspect(link.token, device_cookie=cookies[-1]).ok is True


def test_create_link_with_preset_pin() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)

    with pytest.raises(ValueError, match="PIN must be 4 to 6 digits"):
        reg.create_link(doors=["button.building_entrance"], pin="12")

    # Setting a PIN automatically enables pin_required and sets pin_state="set"
    link = reg.create_link(
        label="Airbnb Guest",
        doors=["button.building_entrance"],
        pin="9876",
    )
    assert link.pin_required is True
    assert link.pin_state == "set"
    assert link.pin_hash is not None and "9876" not in link.pin_hash
    assert reg.inspect(link.token).status == "pin_required"

    verified = reg.verify_pin(link.token, "9876")
    assert verified.ok and verified.device_cookie is not None
    assert reg.authorize_open(
        link.token, "button.building_entrance", device_cookie=verified.device_cookie
    ).ok


def test_per_door_unlock_cooldown_blocks_rapid_spam_but_allows_other_door() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)
    link = reg.create_link(
        label="Sarah",
        doors=["button.building_entrance", "lock.flat_door"],
    )

    # First open succeeds
    assert reg.authorize_open(link.token, "button.building_entrance").ok is True

    # Immediate repeat on the same door is blocked by cooldown
    spam = reg.authorize_open(link.token, "button.building_entrance")
    assert spam.ok is False
    assert spam.status == "cooldown"
    assert spam.http_status == 429

    # Different door on the same link is still allowed immediately
    assert reg.authorize_open(link.token, "lock.flat_door").ok is True

    # After 3 seconds, the first door is allowed again
    clock.advance(seconds=3)
    assert reg.authorize_open(link.token, "button.building_entrance").ok is True


def test_update_link_valid_from_note_and_label() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)
    link = reg.create_link(
        label="Sarah",
        doors=["button.building_entrance"],
        valid_until=clock.now + timedelta(hours=4),
    )

    # Moving valid_from into the future makes the link scheduled (not_yet_valid)
    assert (
        _update(
            reg,
            link,
            label="  Alex  ",
            note="  Ring twice  ",
            valid_from=clock.now + timedelta(hours=1),
        )
        is True
    )
    assert reg.inspect(link.token).status == "not_yet_valid"
    assert link.note == "Ring twice"
    assert link.label == "Alex"

    # valid_from >= valid_until is rejected
    with pytest.raises(ValueError, match="valid_until must be after valid_from"):
        _update(reg, link, note="", valid_from=clock.now + timedelta(hours=5))

    # Blank label defaults to "Guest" and note is capped at 200 chars
    assert _update(reg, link, label="   ", note="x" * 250, valid_from=clock.now) is True
    assert link.label == "Guest"
    assert len(link.note) == 200

    # Atomic update_link updates all editable settings at once (including setting a PIN)
    assert (
        _update(
            reg,
            link,
            doors=["lock.flat_door"],
            label="Sarah",
            note="3rd floor left",
            valid_from=clock.now,
            valid_until=None,
            pin_required=False,
            pin="2468",
        )
        is True
    )
    assert link.doors == ["lock.flat_door"]
    assert link.label == "Sarah"
    assert link.note == "3rd floor left"
    assert link.valid_until is None
    assert link.pin_required is True
    assert link.pin_state == "set"
    assert reg.verify_pin(link.token, "2468").ok is True


def test_duplicate_active_labels_are_rejected_and_reusable_after_revoke() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)
    first = reg.create_link(label="Sarah", doors=["button.building_entrance"])

    # Case-insensitive duplicate rejected on create
    with pytest.raises(ValueError, match="already exists"):
        reg.create_link(label="  sarah ", doors=["button.building_entrance"])

    # Duplicate rejected on rename / update_link
    second = reg.create_link(label="Alex", doors=["button.building_entrance"])
    with pytest.raises(ValueError, match="already exists"):
        _update(reg, second, label="SARAH")

    # After revoking the first link, "Sarah" can be used again
    assert reg.revoke_link(first.id) is True
    assert _update(reg, second, label="Sarah") is True
    assert second.label == "Sarah"


def test_non_ascii_tokens_and_cookies_are_rejected_without_type_error() -> None:
    clock = FakeClock()
    reg = LinkRegistry(clock=clock)
    link = reg.create_link(
        label="Sarah",
        doors=["button.building_entrance"],
        pin="1234",
    )

    for bad_token in ("é", "🔑", "\ud800", f"{link.token}é"):
        assert reg.inspect(bad_token).status == "invalid_or_expired"
        assert reg.set_pin(bad_token, "1234").status == "invalid_or_expired"
        assert reg.verify_pin(bad_token, "1234").status == "invalid_or_expired"
        assert (
            reg.authorize_open(bad_token, "button.building_entrance").status
            == "invalid_or_expired"
        )
        assert reg.revoke_device_cookie(bad_token, "é").status == "logged_out"

    assert reg.inspect(link.token, device_cookie="é\ud800").status == "pin_required"
