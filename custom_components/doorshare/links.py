"""Pure-Python link registry, PIN hashing, device trust, and rate limiting.

This module intentionally has zero Home Assistant runtime imports so it can be
unit-tested directly with pytest in milliseconds.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
import hashlib
import hmac
import secrets
from typing import Any

from .const import (
    EXPIRED_RETENTION_DAYS,
    LOCKOUT_MINUTES,
    MAX_PIN_ATTEMPTS,
    MAX_TRACKED_IPS,
    MAX_TRUSTED_DEVICES,
    OPEN_COOLDOWN_SECONDS,
)

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32


def utcnow() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def _ensure_utc(dt: datetime) -> datetime:
    """Normalize a datetime to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _dt_to_iso(dt: datetime | None) -> str | None:
    return _ensure_utc(dt).isoformat() if dt is not None else None


def _iso_to_dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    return _ensure_utc(datetime.fromisoformat(value))


def hash_pin(pin: str) -> str:
    """Hash a PIN with a random 16-byte salt using scrypt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        pin.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"{salt.hex()}${digest.hex()}"


def verify_pin_hash(pin: str, stored_hash: str) -> bool:
    """Verify a PIN against a stored 'salt$digest' scrypt hash in constant time."""
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hex)
    except ValueError:
        return False

    actual = hashlib.scrypt(
        pin.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return hmac.compare_digest(actual, expected)


def _hash_pin(pin: str) -> str:
    return hash_pin(pin)


def _verify_pin_hash(pin: str, stored_hash: str) -> bool:
    return verify_pin_hash(pin, stored_hash)


def is_valid_pin_format(pin: str) -> bool:
    """Return True if pin is 4 to 6 ASCII digits."""
    return isinstance(pin, str) and 4 <= len(pin) <= 6 and pin.isascii() and pin.isdigit()


def _hash_device_cookie(raw_cookie: str) -> str:
    """Hash a high-entropy device cookie with SHA-256."""
    return hashlib.sha256(raw_cookie.encode("utf-8", "surrogatepass")).hexdigest()


@dataclass
class ShareLink:
    """A single shared door-access link."""

    id: str
    token: str
    label: str
    doors: list[str]
    created_at: datetime
    valid_from: datetime
    valid_until: datetime | None = None
    enabled: bool = True
    pin_required: bool = False
    pin_hash: str | None = None
    device_hashes: list[str] = field(default_factory=list)
    failed_pin_attempts: int = 0
    locked_until: datetime | None = None
    use_count: int = 0
    last_used_at: datetime | None = None
    note: str = ""

    @property
    def pin_state(self) -> str:
        """Return 'none', 'pending', or 'set'."""
        if not self.pin_required:
            return "none"
        return "set" if self.pin_hash is not None else "pending"

    def is_expired(self, now: datetime) -> bool:
        """Return True if the link has passed its valid_until timestamp."""
        return self.valid_until is not None and now >= self.valid_until

    def is_active(self, now: datetime) -> bool:
        """Return True if the link is usable right now."""
        if not self.enabled or self.is_expired(now):
            return False
        return now >= self.valid_from

    def is_locked_out(self, now: datetime) -> bool:
        """Return True if the link is currently locked out from failed PINs."""
        return self.locked_until is not None and now < self.locked_until

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dict for Home Assistant Store."""
        return {
            "id": self.id,
            "token": self.token,
            "label": self.label,
            "doors": list(self.doors),
            "created_at": _dt_to_iso(self.created_at),
            "valid_from": _dt_to_iso(self.valid_from),
            "valid_until": _dt_to_iso(self.valid_until),
            "enabled": self.enabled,
            "pin_required": self.pin_required,
            "pin_hash": self.pin_hash,
            "device_hashes": list(self.device_hashes),
            "failed_pin_attempts": self.failed_pin_attempts,
            "locked_until": _dt_to_iso(self.locked_until),
            "use_count": self.use_count,
            "last_used_at": _dt_to_iso(self.last_used_at),
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ShareLink:
        """Deserialize from a JSON-compatible dict."""
        created_at = _iso_to_dt(data["created_at"])
        valid_from = _iso_to_dt(data["valid_from"])
        if created_at is None or valid_from is None:
            raise ValueError("ShareLink requires created_at and valid_from")

        return cls(
            id=str(data["id"]),
            token=str(data["token"]),
            label=str(data.get("label") or "Guest"),
            doors=[str(d) for d in data["doors"]],
            created_at=created_at,
            valid_from=valid_from,
            valid_until=_iso_to_dt(data.get("valid_until")),
            enabled=bool(data.get("enabled", True)),
            pin_required=bool(data.get("pin_required", False)),
            pin_hash=data.get("pin_hash"),
            device_hashes=[str(h) for h in data.get("device_hashes", [])],
            failed_pin_attempts=int(data.get("failed_pin_attempts", 0)),
            locked_until=_iso_to_dt(data.get("locked_until")),
            use_count=int(data.get("use_count", 0)),
            last_used_at=_iso_to_dt(data.get("last_used_at")),
            note=str(data.get("note") or ""),
        )


@dataclass(frozen=True)
class ActionResult:
    """Outcome of a guest API check or action."""

    ok: bool
    status: str
    http_status: int
    link: ShareLink | None = None
    device_cookie: str | None = None
    alert_owner: bool = False
    deny_reason: str | None = None


class IpRateLimiter:
    """In-memory sliding-window rate limiter for unknown-token guessing."""

    def __init__(
        self,
        max_failures: int = 20,
        window_seconds: int = 300,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self._max_failures = max_failures
        self._window = timedelta(seconds=window_seconds)
        self._clock = clock
        self._failures: dict[str, deque[datetime]] = {}

    def _prune(self, client_ip: str, now: datetime) -> deque[datetime]:
        bucket = self._failures.get(client_ip)
        if bucket is None:
            return deque()
        cutoff = now - self._window
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if not bucket:
            self._failures.pop(client_ip, None)
            return deque()
        return bucket

    def is_limited(self, client_ip: str) -> bool:
        """Return True if client_ip has exceeded the failure budget."""
        now = _ensure_utc(self._clock())
        return len(self._prune(client_ip, now)) >= self._max_failures

    def record_failure(self, client_ip: str) -> None:
        """Record a failed attempt for client_ip (bounded memory)."""
        now = _ensure_utc(self._clock())
        bucket = self._prune(client_ip, now)
        bucket.append(now)
        if client_ip not in self._failures and len(self._failures) >= MAX_TRACKED_IPS:
            oldest_ip = next(iter(self._failures))
            del self._failures[oldest_ip]
        self._failures[client_ip] = bucket


class LinkRegistry:
    """Manages shared door-access links and guest authorization."""

    def __init__(
        self,
        links: list[ShareLink] | None = None,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self._clock = clock
        self._links: dict[str, ShareLink] = {}
        self._last_door_open: dict[tuple[str, str], datetime] = {}
        if links:
            for link in links:
                self._links[link.id] = link

    def _now(self) -> datetime:
        return _ensure_utc(self._clock())

    def _find_by_token(self, token: str) -> ShareLink | None:
        """Find a link by token using constant-time comparison."""
        if not token:
            return None
        token_bytes = token.encode("utf-8", "surrogatepass")
        match: ShareLink | None = None
        for link in self._links.values():
            if hmac.compare_digest(link.token.encode(), token_bytes):
                match = link
        return match

    @staticmethod
    def _is_trusted_device(link: ShareLink, device_cookie: str | None) -> bool:
        if not device_cookie or not link.device_hashes:
            return False
        cookie_hash = _hash_device_cookie(device_cookie).encode()
        trusted = False
        for stored_hash in link.device_hashes:
            if hmac.compare_digest(
                stored_hash.encode("utf-8", "surrogatepass"), cookie_hash
            ):
                trusted = True
        return trusted

    @staticmethod
    def _issue_device_cookie(link: ShareLink) -> str:
        raw_cookie = secrets.token_urlsafe(32)
        link.device_hashes.append(_hash_device_cookie(raw_cookie))
        if len(link.device_hashes) > MAX_TRUSTED_DEVICES:
            link.device_hashes = link.device_hashes[-MAX_TRUSTED_DEVICES:]
        return raw_cookie

    def _prune_expired(self, now: datetime) -> None:
        cutoff = now - timedelta(days=EXPIRED_RETENTION_DAYS)
        expired_ids = [
            link_id
            for link_id, link in self._links.items()
            if link.valid_until is not None and link.valid_until <= cutoff
        ]
        for link_id in expired_ids:
            del self._links[link_id]

    def _has_active_label(
        self, label: str, *, now: datetime, exclude_id: str | None = None
    ) -> bool:
        target = label.casefold()
        return any(
            item.id != exclude_id
            and not item.is_expired(now)
            and item.label.casefold() == target
            for item in self._links.values()
        )

    # --- Owner operations ---

    def create_link(
        self,
        *,
        label: str = "Guest",
        doors: list[str],
        valid_until: datetime | None = None,
        valid_from: datetime | None = None,
        pin_required: bool = False,
        pin: str | None = None,
        pin_hash: str | None = None,
        note: str = "",
    ) -> ShareLink:
        """Create and store a new ShareLink."""
        clean_doors = list(dict.fromkeys(d.strip() for d in doors if d.strip()))
        if not clean_doors:
            raise ValueError("At least one door entity must be selected")

        now = self._now()
        start = _ensure_utc(valid_from) if valid_from is not None else now
        end = _ensure_utc(valid_until) if valid_until is not None else None
        if end is not None and end <= start:
            raise ValueError("valid_until must be after valid_from")

        resolved_pin_hash: str | None = pin_hash
        if resolved_pin_hash is not None:
            pin_required = True
        else:
            clean_pin = pin.strip() if isinstance(pin, str) else ""
            if clean_pin:
                if not is_valid_pin_format(clean_pin):
                    raise ValueError("PIN must be 4 to 6 digits")
                pin_required = True
                resolved_pin_hash = hash_pin(clean_pin)

        clean_label = label.strip() or "Guest"
        if self._has_active_label(clean_label, now=now):
            raise ValueError("A link with this label already exists")
        clean_note = note.strip()[:200] if isinstance(note, str) else ""
        link = ShareLink(
            id=secrets.token_hex(8),
            token=secrets.token_urlsafe(24),
            label=clean_label,
            doors=clean_doors,
            created_at=now,
            valid_from=start,
            valid_until=end,
            pin_required=pin_required,
            pin_hash=resolved_pin_hash,
            note=clean_note,
        )
        self._links[link.id] = link
        return link

    def list_links(self) -> list[ShareLink]:
        """Prune old expired links and return active/scheduled links newest-first."""
        now = self._now()
        self._prune_expired(now)
        return sorted(
            (link for link in self._links.values() if not link.is_expired(now)),
            key=lambda item: item.created_at,
            reverse=True,
        )

    def revoke_link(self, link_id: str) -> bool:
        """Revoke and remove a link immediately (invalidates all device cookies)."""
        return self._links.pop(link_id, None) is not None

    def reset_pin(self, link_id: str) -> bool:
        """Reset a link's PIN so the recipient can set a new one on next open."""
        link = self._links.get(link_id)
        if link is None or not link.pin_required:
            return False
        link.pin_hash = None
        link.device_hashes.clear()
        link.failed_pin_attempts = 0
        link.locked_until = None
        return True

    def set_enabled(self, link_id: str, enabled: bool) -> bool:
        """Temporarily disable or re-enable a link without deleting it."""
        link = self._links.get(link_id)
        if link is None:
            return False
        link.enabled = enabled
        return True

    def set_door_allowed(self, link_id: str, door: str, allowed: bool) -> bool:
        """Add or remove a door entity on an active link."""
        link = self._links.get(link_id)
        if link is None:
            return False
        clean = door.strip()
        if not clean:
            return False
        if allowed:
            if clean not in link.doors:
                link.doors.append(clean)
        else:
            if clean in link.doors:
                link.doors.remove(clean)
        return True

    def set_pin_required(self, link_id: str, required: bool) -> bool:
        """Enable or disable PIN protection on an active link."""
        link = self._links.get(link_id)
        if link is None:
            return False
        link.pin_required = required
        if not required:
            link.pin_hash = None
            link.device_hashes.clear()
            link.failed_pin_attempts = 0
            link.locked_until = None
        return True

    def set_valid_from(self, link_id: str, valid_from: datetime) -> bool:
        """Update a link's start timestamp."""
        link = self._links.get(link_id)
        if link is None:
            return False
        start = _ensure_utc(valid_from)
        if link.valid_until is not None and start >= link.valid_until:
            raise ValueError("valid_from must be before valid_until")
        link.valid_from = start
        return True

    def set_valid_until(
        self, link_id: str, valid_until: datetime | None
    ) -> bool:
        """Update or clear a link's expiration timestamp."""
        link = self._links.get(link_id)
        if link is None:
            return False
        end = _ensure_utc(valid_until) if valid_until is not None else None
        if end is not None and end <= link.valid_from:
            raise ValueError("valid_until must be after valid_from")
        link.valid_until = end
        return True

    def set_note(self, link_id: str, note: str) -> bool:
        """Update the optional guest note shown on the guest page."""
        link = self._links.get(link_id)
        if link is None:
            return False
        link.note = note.strip()[:200] if isinstance(note, str) else ""
        return True

    def set_label(self, link_id: str, label: str) -> bool:
        """Update a link's human-readable label."""
        link = self._links.get(link_id)
        if link is None:
            return False
        clean_label = label.strip() or "Guest"
        if self._has_active_label(clean_label, now=self._now(), exclude_id=link.id):
            raise ValueError("A link with this label already exists")
        link.label = clean_label
        return True

    def update_link(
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
        pin_hash: str | None = None,
    ) -> bool:
        """Atomically update a link's editable configuration."""
        link = self._links.get(link_id)
        if link is None:
            return False
        clean_doors = list(dict.fromkeys(d.strip() for d in doors if d.strip()))
        if not clean_doors:
            raise ValueError("At least one door entity must be selected")
        clean_label = label.strip() or "Guest"
        if self._has_active_label(clean_label, now=self._now(), exclude_id=link.id):
            raise ValueError("A link with this label already exists")
        start = _ensure_utc(valid_from)
        end = _ensure_utc(valid_until) if valid_until is not None else None
        if end is not None and end <= start:
            raise ValueError("valid_until must be after valid_from")

        resolved_pin_hash: str | None = pin_hash
        if resolved_pin_hash is not None:
            pin_required = True
        else:
            clean_pin = pin.strip() if isinstance(pin, str) else ""
            if clean_pin:
                if not is_valid_pin_format(clean_pin):
                    raise ValueError("PIN must be 4 to 6 digits")
                pin_required = True
                resolved_pin_hash = hash_pin(clean_pin)

        link.doors = clean_doors
        link.label = clean_label
        link.note = note.strip()[:200] if isinstance(note, str) else ""
        link.valid_from = start
        link.valid_until = end
        link.pin_required = pin_required
        if resolved_pin_hash is not None:
            link.pin_hash = resolved_pin_hash
            link.device_hashes.clear()
            link.failed_pin_attempts = 0
            link.locked_until = None
        elif not pin_required:
            link.pin_hash = None
            link.device_hashes.clear()
            link.failed_pin_attempts = 0
            link.locked_until = None
        return True

    # --- Guest operations ---

    def inspect(
        self, token: str, device_cookie: str | None = None
    ) -> ActionResult:
        """Inspect link validity and authentication state without leaking metadata."""
        now = self._now()
        link = self._find_by_token(token)
        if link is None:
            return ActionResult(
                ok=False, status="invalid_or_expired", http_status=403
            )
        if not link.enabled:
            return ActionResult(
                ok=False,
                status="invalid_or_expired",
                http_status=403,
                link=link,
                deny_reason="disabled",
            )
        if link.is_expired(now):
            return ActionResult(
                ok=False,
                status="invalid_or_expired",
                http_status=403,
                link=link,
                deny_reason="expired",
            )
        if now < link.valid_from:
            return ActionResult(
                ok=False,
                status="not_yet_valid",
                http_status=403,
                link=link,
                deny_reason="not_yet_valid",
            )

        if link.is_locked_out(now):
            return ActionResult(ok=False, status="locked_out", http_status=429)

        if link.pin_required:
            if link.pin_hash is None:
                return ActionResult(
                    ok=False, status="pin_setup_required", http_status=401
                )
            if not self._is_trusted_device(link, device_cookie):
                return ActionResult(
                    ok=False, status="pin_required", http_status=401
                )

        return ActionResult(ok=True, status="ok", http_status=200, link=link)

    def prepare_set_pin(self, token: str, pin: str) -> ActionResult | None:
        """Validate a set_pin request on the event loop before hashing in executor."""
        now = self._now()
        link = self._find_by_token(token)
        if link is None or not link.is_active(now):
            return ActionResult(
                ok=False, status="invalid_or_expired", http_status=403
            )
        if not link.pin_required:
            return ActionResult(
                ok=False, status="pin_not_required", http_status=400
            )
        if link.pin_hash is not None:
            return ActionResult(
                ok=False, status="pin_already_set", http_status=409
            )
        if not is_valid_pin_format(pin):
            return ActionResult(
                ok=False, status="invalid_pin_format", http_status=400
            )
        return None

    def apply_set_pin_hash(self, token: str, pin_hash: str) -> ActionResult:
        """Apply a pre-hashed PIN on the event loop and issue a device cookie."""
        now = self._now()
        link = self._find_by_token(token)
        if link is None or not link.is_active(now):
            return ActionResult(
                ok=False, status="invalid_or_expired", http_status=403
            )
        if not link.pin_required:
            return ActionResult(
                ok=False, status="pin_not_required", http_status=400
            )
        if link.pin_hash is not None:
            return ActionResult(
                ok=False, status="pin_already_set", http_status=409
            )
        link.pin_hash = pin_hash
        raw_cookie = self._issue_device_cookie(link)
        return ActionResult(
            ok=True,
            status="ok",
            http_status=200,
            link=link,
            device_cookie=raw_cookie,
        )

    def set_pin(self, token: str, pin: str) -> ActionResult:
        """Claim an unclaimed PIN-protected link and issue a trusted device cookie."""
        err = self.prepare_set_pin(token, pin)
        if err is not None:
            return err
        return self.apply_set_pin_hash(token, hash_pin(pin))

    def _record_failed_pin(self, link: ShareLink, now: datetime) -> ActionResult:
        link.failed_pin_attempts += 1
        if link.failed_pin_attempts >= MAX_PIN_ATTEMPTS:
            link.failed_pin_attempts = 0
            link.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            return ActionResult(
                ok=False,
                status="locked_out",
                http_status=429,
                link=link,
                alert_owner=True,
            )
        return ActionResult(ok=False, status="invalid_pin", http_status=401)

    def prepare_verify_pin(
        self, token: str, pin: str
    ) -> tuple[ActionResult | None, str | None]:
        """Validate verify_pin on the event loop and return stored hash for executor."""
        now = self._now()
        link = self._find_by_token(token)
        if link is None or not link.is_active(now):
            return ActionResult(
                ok=False, status="invalid_or_expired", http_status=403
            ), None
        if not link.pin_required:
            return ActionResult(
                ok=False, status="pin_not_required", http_status=400
            ), None
        if link.pin_hash is None:
            return ActionResult(
                ok=False, status="pin_setup_required", http_status=401
            ), None
        if link.is_locked_out(now):
            return ActionResult(ok=False, status="locked_out", http_status=429), None
        if not is_valid_pin_format(pin):
            return self._record_failed_pin(link, now), None
        return None, link.pin_hash

    def finish_verify_pin(self, token: str, verified: bool) -> ActionResult:
        """Apply PIN verification outcome on the event loop."""
        now = self._now()
        link = self._find_by_token(token)
        if link is None or not link.is_active(now):
            return ActionResult(
                ok=False, status="invalid_or_expired", http_status=403
            )
        if not link.pin_required:
            return ActionResult(
                ok=False, status="pin_not_required", http_status=400
            )
        if link.pin_hash is None:
            return ActionResult(
                ok=False, status="pin_setup_required", http_status=401
            )
        if link.is_locked_out(now):
            return ActionResult(ok=False, status="locked_out", http_status=429)
        if verified:
            link.failed_pin_attempts = 0
            link.locked_until = None
            raw_cookie = self._issue_device_cookie(link)
            return ActionResult(
                ok=True,
                status="ok",
                http_status=200,
                link=link,
                device_cookie=raw_cookie,
            )
        return self._record_failed_pin(link, now)

    def verify_pin(self, token: str, pin: str) -> ActionResult:
        """Verify a PIN for a claimed link, enforcing brute-force lockout."""
        err, stored_hash = self.prepare_verify_pin(token, pin)
        if err is not None:
            return err
        if stored_hash is None:
            return ActionResult(
                ok=False, status="pin_setup_required", http_status=401
            )
        return self.finish_verify_pin(token, verify_pin_hash(pin, stored_hash))

    def revoke_device_cookie(
        self, token: str, device_cookie: str | None
    ) -> ActionResult:
        """Remove a single trusted device cookie from a link (logout)."""
        link = self._find_by_token(token)
        if link is not None and device_cookie and link.device_hashes:
            cookie_hash = _hash_device_cookie(device_cookie).encode()
            link.device_hashes = [
                h
                for h in link.device_hashes
                if not hmac.compare_digest(
                    h.encode("utf-8", "surrogatepass"), cookie_hash
                )
            ]
        return ActionResult(
            ok=True, status="logged_out", http_status=200, link=link
        )

    def authorize_open(
        self, token: str, door: str, device_cookie: str | None = None
    ) -> ActionResult:
        """Authorize opening a specific door and record usage."""
        check = self.inspect(token, device_cookie=device_cookie)
        if not check.ok or check.link is None:
            return check

        link = check.link
        if door not in link.doors:
            return ActionResult(
                ok=False, status="door_not_allowed", http_status=403
            )

        now = self._now()
        cooldown_key = (link.id, door)
        last_open = self._last_door_open.get(cooldown_key)
        if (
            last_open is not None
            and (now - last_open).total_seconds() < OPEN_COOLDOWN_SECONDS
        ):
            return ActionResult(ok=False, status="cooldown", http_status=429)

        if (
            cooldown_key not in self._last_door_open
            and len(self._last_door_open) >= MAX_TRACKED_IPS
        ):
            self._last_door_open.clear()
        self._last_door_open[cooldown_key] = now

        link.use_count += 1
        link.last_used_at = now
        return ActionResult(
            ok=True,
            status="ok",
            http_status=200,
            link=link,
            device_cookie=device_cookie if link.pin_required else None,
        )

    # --- Persistence ---

    def dump(self) -> list[dict[str, Any]]:
        """Serialize all links for Home Assistant Store."""
        return [link.to_dict() for link in self._links.values()]

    def load(self, data: list[dict[str, Any]]) -> None:
        """Replace registry contents from serialized Store data."""
        self._links = {}
        for item in data:
            link = ShareLink.from_dict(item)
            self._links[link.id] = link
