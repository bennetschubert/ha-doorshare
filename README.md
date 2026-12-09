<p align="center">
  <img src="assets/logo.svg" alt="DoorShare Logo" width="90" />
</p>

# DoorShare (for Home Assistant)

A simple way to share temporary or permanent, scoped access to door locks managed by Home Assistant (e.g., building entrance and/or flat door) with friends, family, neighbours, or delivery drivers via a link.

## Core Goal

Make both **creating/sharing** a link and **using** it as simple and frictionless as possible—no app installs or Home Assistant accounts required for guests, and **only one piece to build and maintain**.

## Use Cases

- **Delivery driver**: Short-lived access (e.g., 15 minutes) to the building entrance buzzer only, with push notification.
- **Friends / Family**: Time-boxed access (e.g., today or a weekend) to the building entrance and optionally the flat smart lock.
- **Neighbours**: Permanent (until manually revoked), individual links scoped strictly to the **building entrance only**—bookmarkable to their phone's Home Screen, with optional silent logging (no push notification spam).

## Architecture Overview

A **single HACS-ready Home Assistant Custom Integration** (`custom_components/doorshare/`, Python)—no Docker Add-on, no VPS, no reverse proxy, no CORS, no frontend build pipelines:

- **Public Guest Page (`GET /doorshare#<token>`, `requires_auth = False`)**: Served directly by Home Assistant (accessible remotely via your existing Nabu Casa `*.ui.nabu.casa` URL). Using a URL fragment (`#...`) ensures the token is never sent in `GET` requests or logged in proxy/server access logs. Self-contained mobile HTML/CSS/JS with a big Tap-to-Unlock button.
- **Public Guest API (`POST /api/doorshare`, `requires_auth = False`)**: Same-origin JSON endpoint (`action: "info"` / `"open"` / `"set_pin"` / `"verify_pin"`). Reads the token from the TLS-encrypted POST body, verifies `Sec-Fetch-Site` / `Origin`, and enforces expiration, revocation, door permissions, PINs/device cookies, and rate limits.
- **Storage & Actions**: Uses HA's built-in `Store` (included in HA backups) and modern typed `ConfigEntry.runtime_data`, triggers configured `lock`/`button`/`script` entities directly in-process, logs to HA's built-in **Logbook** (linked to each link's device), and fires native HA events (`doorshare_door_opened`, `doorshare_pin_locked_out`) for custom automations/notifications.
- **Owner UI & Native HA Integration**:
  - **Options Flow** (*Settings → Devices & Services → DoorShare → Configure*) with English + German translations for creating links, re-copying URLs, managing links, and changing settings.
  - **HA Services** (`doorshare.create_link` with `SupportsResponse.ONLY` returning `{ id, url, ... }`, `doorshare.revoke_link`, `doorshare.reset_pin`) — ideal for 1-tap iOS/Android Shortcuts with the native Share Sheet or HA automations.
  - **Dynamic Link Entities (Auto-Cleanup)**: Every active link automatically gets an HA device with **Sensors** (`Status`, `Last used`, `Uses` — never exposing raw tokens/URLs) and reversible **Configuration** controls (`Enabled` switch to temporarily pause/resume access, per-door `Allow …` switches, `Require PIN` switch, `Valid until` datetime picker). Destructive actions (`Revoke`, `Reset PIN`) stay safely inside **Configure → Manage active links** and HA services. Expired or revoked links automatically remove their entities and device from HA's registry.

```mermaid
flowchart LR
    Owner["Owner (HA Integration Configure)"] -->|"Native HA OptionsFlow"| Integration["HA Custom Integration (Python + HA Store)"]
    Guest["Guest (Mobile Browser)"] -->|"GET /doorshare#<token>"| NabuCasa["Nabu Casa (*.ui.nabu.casa)"]
    NabuCasa --> Integration
    Guest -->|"POST /api/doorshare (info / open / pin)"| NabuCasa
    Integration -->|"lock / button / script"| Locks["Building Buzzer & Flat Smart Lock"]
    Integration -->|"Logbook + HA Events"| Owner
```

## Decisions Made

### Access Controls & Door Support
- **Time-limited or permanent links**:
  - Default `valid_from = now` with **1-tap duration chips** (`15m`, `1h`, `Today`, `Weekend`, `Permanent`).
  - Optional *"Custom"* toggle for explicit start/end dates.
  - Permanent links (`valid_until = null`) stay valid until manually revoked—each neighbour gets their own unique token so a lost phone or move-out can be revoked individually.
- **Per-lock selection**:
  - Integration config lets you pick any `lock`, `button`, `switch`, or `script` entity (auto-detecting HA's external/Nabu Casa base URL by default, with optional override):
    - `button.*` → `button.press`
    - `switch.*` → `switch.turn_on`
    - `lock.*` → `lock.open` (falls back to `lock.unlock` if unlatch isn't supported)
    - `script.*` → `script.turn_on` (escape hatch for custom buzzer/door logic)
  - Door labels shown on the guest page default to each entity's Home Assistant `friendly_name`.
- **Optional per-link PIN (self-service)**:
  - Off by default for short-lived links (e.g., delivery drivers) so they stay zero-friction.
  - Can be enabled per link (ideal for permanent neighbour links).
  - **Self-service on first use**: The link starts unclaimed (`PIN not set`). On first open, the neighbour chooses their own 4–6 digit PIN—so they'll actually remember it, and you never have to communicate a PIN separately. Your HA card shows whether the PIN has been claimed (`PIN set` vs `Pending setup`) and offers a **Reset PIN** button (`doorshare/reset_pin`) if they ever forget it.
  - Stored only as a **salted hash** (`hashlib.scrypt`, stdlib—no extra dependencies); never included in the URL.
  - **Brute-force protection**: After 5 failed PIN attempts on a link, temporarily lock the link (15 min) and send the owner an alert notification.
  - **Sliding device cookie (multi-device)**: Once the neighbour sets or enters their PIN, HA sets a long-lived (1-year, refreshed on every use) `HttpOnly; SameSite=Strict` device cookie (`Secure` enabled automatically over HTTPS / `X-Forwarded-Proto`, so local HTTP dev works seamlessly). Supports multiple trusted devices per link (stored as hashed cookie tokens); **Revoke** or **Reset PIN** immediately invalidates all trusted devices for that link.
- **Manual revocation & cleanup**: Any active link can be revoked immediately, removing it and its HA entities right away. Expired links are automatically pruned.
- **Events & Audit Trail**:
  - Logs every unlock to HA's built-in **Logbook** (attached to the link's device) and updates its `Last used` and `Uses` sensors live.
  - Fires native HA events (`doorshare_door_opened`, `doorshare_pin_locked_out`, and `doorshare_access_denied` for expired/disabled link attempts) so you can wire up any notification or automation directly in Home Assistant.

### Recipient (Guest) Experience
- **No app, no login**: Opening the link loads a single zero-build mobile HTML page served directly by HA.
- **Home Screen friendly**: Clean title, icon, and mobile viewport meta tags so neighbours can "Add to Home Screen" as a 1-tap digital key.
- **Instant status check**: Queries `POST /api/doorshare` (`action: "info"`) on load to show the allowed door(s), or immediately display if the link is expired/revoked.
- **Simple Tap-to-Unlock button**: Clean, large mobile button per allowed door (safe from chat link-previews since previews only `GET` and never trigger JS `POST`s).

### Owner (Sharing) Experience
- **Native Integration Configuration**: Managed directly inside *Settings → Devices & Services → DoorShare → Configure* (no custom dashboard card or extra JS).
- **Quick creation**: Pick door(s) → pick duration (`15m`, `1h`, `Today`, `Weekend`, `Permanent`, or `Custom`) → copy generated URL.
- **Management**: Inspect active links, re-copy URLs or scan their **QR code** directly in the dialog (ideal for sharing with neighbours in person), reset PINs, or revoke links immediately.

### Environment & Tech Stack
- **Home Assistant**: HAOS with Nabu Casa (also works on HA Container / Core with any external URL).
- **Everything in one repo**: Python HA Custom Integration (`custom_components/doorshare/`), installable via HACS.

## Security Notes

Because the guest routes use `requires_auth = False` over your `*.ui.nabu.casa` URL:
- **Enable 2FA (MFA)** and `ip_ban_enabled` on your Home Assistant instance (guests will see your `*.ui.nabu.casa` base hostname).
- **Token in URL fragment (`#<token>`)**: Never sent on `GET` requests, keeping tokens out of server/proxy access logs and `Referer` headers; sent only in the TLS-encrypted `POST` body.
- **High-entropy tokens**: Generated with `secrets.token_urlsafe(24)` (192 bits).
- **CSRF defense**: `HttpOnly; SameSite=Strict` device cookies paired with `Sec-Fetch-Site: same-origin` / `Origin` checks on `POST /api/doorshare`.
- **Rate limiting**: Primary per-link lockout for failed PIN attempts (immune to shared mobile CGNAT IPs/proxies), plus secondary per-IP rate limiting for unknown-token guessing.
- **No info leaks**: Invalid, expired, or revoked tokens—and PIN-protected links before PIN/cookie verification—never expose door names, guest labels, or HA entity IDs.
- **Constant-time comparisons**: Uses `hmac.compare_digest` for token, PIN, and device-cookie checks.
- **Admin-only owner UI**: Managed strictly through Home Assistant's built-in admin-only Integration Configuration (`OptionsFlow`).

## Development Plan & Fast Iteration Workflow

### Fast Iteration Setup
1. **Tier 1 — Pure Python Unit Tests (`pytest`, < 1s)**
   - Core logic (tokens, expiration, revocation, door permissions, rate limiting) lives in `links.py` (`LinkRegistry`) with zero HA runtime coupling.
2. **Tier 2 — Local HA Container (`dev/docker-compose.yml`, ~5–10s)**
   - Single local Home Assistant container with `./custom_components/doorshare` bind-mounted directly and **virtual door entities** in `dev/ha-config/configuration.yaml` (so real doors are never triggered during dev).
   - Guest page is tested directly at `http://localhost:8123/doorshare#<token>`—identical to production.
   - Zero build step for `guest.html` (edit → hard-refresh).
3. **Tier 3 — Production Deploy (Real HAOS)**
   - Install/update via HACS custom repository once everything passes locally.

### Repository Structure (HACS-Ready)

```text
ha-doorshare/
├── README.md
├── .gitignore                          # Ignores .env, .venv, dev/ha-config/.storage, *.db
├── hacs.json                           # Enables 1-click install/updates via HACS
├── pyproject.toml                      # pytest & linter config
│
├── assets/
│   └── logo.svg                        # DoorShare SVG logo
├── custom_components/
│   └── doorshare/                      # Home Assistant Custom Integration (deployed to HAOS)
│       ├── manifest.json               # HA metadata & dependency (http)
│       ├── const.py                    # Domain name, storage keys, defaults
│       ├── __init__.py                 # Setup/unload, Store, HTTP views, services, auto-cleanup sync
│       ├── config_flow.py              # Native HA setup & menu-driven OptionsFlow (create/manage/settings)
│       ├── services.yaml               # HA service schemas (create_link, revoke_link, reset_pin)
│       ├── sensor.py                   # Dynamic Status, Last used & Uses sensors per active link
│       ├── switch.py                   # Dynamic per-door & Require PIN config switches per active link
│       ├── datetime.py                 # Dynamic Valid until config datetime per active link
│       ├── brand/
│       │   ├── icon.png                # HA integration icon (256x256)
│       │   └── icon@2x.png             # HA integration icon (512x512)
│       ├── translations/
│       │   ├── en.json                 # English UI labels
│       │   └── de.json                 # German UI labels
│       ├── links.py                    # Pure Python LinkRegistry: tokens, expiry, revocation & rate-limit logic
│       ├── views.py                    # Public guest page (GET) & API (POST) with requires_auth=False
│       └── www/
│           └── guest.html              # Self-contained mobile guest page (inline CSS + JS)
│
├── dev/                                # Local HA dev container (never deployed to prod)
│   ├── docker-compose.yml              # Single local HA Container
│   └── ha-config/
│       └── configuration.yaml          # Virtual door entities (mock lock/button/script) & debug logs
│
└── tests/                              # Fast unit & view tests (pytest)
    ├── test_links.py                   # Token expiry, revocation, permissions, rate limiting
    └── test_views.py                   # Guest API info & open JSON contract & error handling
```

### Build Phases

1. **Phase 1 — Dev Harness**: Create repo structure, `dev/docker-compose.yml`, virtual door entities, `.gitignore`, `hacs.json`, and `pyproject.toml`.
2. **Phase 2 — Core Link Engine**: Implement `links.py` (`LinkRegistry`: tokens, time windows, revocation, PINs/cookies, per-door checks, rate limiting) + `pytest` unit tests.
3. **Phase 3 — HA Integration Backend**: Implement `config_flow.py`, `Store` persistence, `views.py` (`GET /doorshare`, `POST /api/doorshare`), door triggering + `logbook.log` + push notifications, and `websocket.py`.
4. **Phase 4 — Guest Page (`www/guest.html`)**: Build the mobile-first single HTML page and test end-to-end against the local HA container.
5. **Phase 5 — Native HA UI, Services & Entities**: Menu-driven `OptionsFlow` (with QR codes & EN/DE translations), HA services (`create_link`, `revoke_link`, `reset_pin`), and dynamic auto-cleaned Link devices (`Status`, `Last used`, `Uses`, per-door switches, `Require PIN`, `Valid until`).
