# Changelog

All notable changes to **DoorShare** are documented in this file.

## [v0.7.6](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.6) — 2026-12-28

### Fixed
- **QR Code Dependency**: Declared `segno>=1.6.6` in `manifest.json` `requirements` and removed the silent `ImportError` fallback so QR codes always render reliably on every Home Assistant installation.
- **Non-ASCII Guest Tokens**: Updated constant-time token and cookie digest comparisons to compare UTF-8 bytes so non-ASCII tokens return `403 invalid_or_expired` and count toward IP rate limiting instead of raising `TypeError`.

## [v0.7.5](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.5) — 2026-12-18

### Changed
- **Strict Executor Enforcement**: Removed synchronous fallbacks in `DoorShareRuntimeData` and `process_guest_api` so `hass` and `run_blocking` are always required for PIN hashing and verification.

## [v0.7.4](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.4) — 2026-12-18

### Fixed
- **Executor-Offloaded PIN Hashing & Thread-Safe Registry**: Offloaded only pure `scrypt` `hash_pin` and `verify_pin_hash` calls to Home Assistant's executor across link creation, updates, subentry config flows, WebSocket commands, services, and guest PIN endpoints—keeping all `LinkRegistry` / `ShareLink` state mutations strictly on the event loop.
- **Privacy in Diagnostics**: Removed guest `label` values from `diagnostics.py` output so personal guest names are never included in diagnostics snapshots.

## [v0.7.3](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.3) — 2026-12-13

### Fixed
- **Selected Door Chips in Custom Dark Themes**: Switched `.chip.selected` to a `color-mix()` tinted `--primary-color` surface + text so selected doors remain readable even when a theme omits `--text-primary-color`.
- **Copy Link over Plain `http://`**: Fixed the `execCommand("copy")` fallback inside top-layer `<ha-dialog>` modals (appending the temporary textarea inside the modal instead of `inert` `document.body`, plus a selectable fallback URL input if clipboard access is blocked).
- **Streamlined Create Modal**: Removed the redundant bottom **Close** button in favor of `<ha-dialog>`'s native `✕` button, with a full-width **Create Key** button.

## [v0.7.2](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.2) — 2026-12-13

### Changed
- **Smarter Default Door Selection (`custom:doorshare-card`)**:
  - When no explicit `doors` filter is configured, the card now defaults to actual `lock.*` entities and `cover.*` entities with `device_class` `door`, `garage`, or `gate` instead of listing every `switch`, `button`, or `script` in Home Assistant (`button`/`switch`/`script` entities still work when selected in the card editor or non-admin allowlist).
  - Pre-populates `doors` in `getStubConfig(hass)` with matching locks/doors when adding a new card and sorts `lock.*` entities first alphabetically.

## [v0.7.1](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.1) — 2026-12-13

![DoorShare Dashboard Card demo](https://raw.githubusercontent.com/bennetschubert/ha-doorshare/v0.7.1/assets/card-demo.gif)

### Changed
- **Compact Tile/Keyring Dashboard Card (`custom:doorshare-card`)**:
  - Redesigned the dashboard card as a compact Tile-style keyring with native `<ha-icon>`, `<ha-icon-button>`, `<ha-switch>`, `<ha-button>`, and `<ha-dialog>` modals (`+ Hand out key` creation dialog & tap-to-open **Key Details** modal).
  - Key Details modal now groups the workflow cleanly: status/PIN badges and subtle `Entity` link at the top, clickable door entity chips and validity/usage metadata in the middle, primary **Share…** / **Copy Link** action + expandable **QR code** toggle, and **Delete** / **Pause** controls in the footer.
  - Improved small-card responsiveness (`@container` compact header button, proper `#cardRoot` scroll height) and theme/accessibility support (`color-mix()`, `color-scheme: light dark`, `:focus-visible`, ARIA labels/alerts).
- **Translated Backend Errors**: All WebSocket/registry error messages shown by the dashboard card are now localized in all 6 languages (`en`, `de`, `fr`, `es`, `nl`, `it`).

## [v0.7.0](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.7.0) — 2026-12-12

### Added
- **Built-in Lovelace Dashboard Card (`custom:doorshare-card`)**:
  - Auto-registered (no manual Lovelace resource setup required) with a native visual card editor.
  - Configurable **door filter**, **card mode** (`New link form & active links`, `New link form only`, `Active links only`), **default duration** (including `Custom date / time…`), **guest note** & **PIN** visibility/defaults, and **active links** controls (`show_all_links`, `allow_toggle`, `allow_revoke`).
  - **1-tap sharing**: Native OS Share Sheet (`navigator.share()`), Copy Link, and centered QR code right on the card.
  - **Active links list**: Highlights unprotected links with a **`No PIN`** warning badge and lets you **Share**, **Pause/Enable**, or **Delete** links directly.
  - Full 6-language support (`en`, `de`, `fr`, `es`, `nl`, `it`) and responsive Sections-layout scaling (`getGridOptions()`).
- **Opt-in Non-Admin Housemate Access**:
  - Added **Allow non-admin Home Assistant users to manage links on dashboards** *(default: OFF)* and **Doors allowed for non-admin users** *(fail-closed allowlist)* under Integration Settings.
  - Enforces both the explicit door allowlist and Home Assistant's `control` entity permissions across all card WebSocket commands (`all` doors on a link must be allowed).
- **Unique Active Link Labels**: Prevents creating or renaming an active link to a duplicate label (case-insensitive); reusable once expired or revoked.
- **Credits**: Thanks to **Enrico Raak** (`Kreon87`) for the [Home Assistant Community feedback](https://community.home-assistant.io/t/doorshare-share-temporary-or-permanent-scoped-door-access-via-a-link-no-guest-app-or-ha-login/1038686) that inspired the dashboard card and non-admin housemate access.

## [v0.6.0](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.6.0) — 2026-12-10

### Changed
- **Native Home Assistant Config Subentries**: Manage links directly on the DoorShare integration page (`+ Add share link`, 1-click **⚙️** 2-step edit + centered QR/URL + PIN reset, `⋮ → Delete` to revoke).
- **Per-Link Door Picker**: Select doors directly on each link instead of maintaining a global integration-wide door list; simplified each link device to 4 clean entities (`Status`, `Last used`, `Uses`, `Enabled`) with `valid_from`, `valid_until`, `pin_state`, `doors`, and `link_id` exposed as read-only attributes on `Status`.

## [v0.5.1](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.5.1) — 2026-12-09

- Translated all service actions and fields (`create_link`, `list_links`, `revoke_link`, `reset_pin`) in all 6 languages.

## [v0.5.0](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.5.0) — 2026-12-09

- Added `doorshare.list_links` service and `valid_from` in `doorshare.create_link` responses.
- Added **Calendar Event → Guest Link** and **Doorbell Ring → Instant Link** 1-click Blueprints.
- Added external integration recipes in [docs/integrations.md](docs/integrations.md) (HA REST API, Apple Shortcuts, Dashboard Button, n8n/Node-RED).

## [v0.4.2](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.4.2) — 2026-12-09

- Hardened security with per-door 3-second unlock cooldown, per-request CSP nonces (no `'unsafe-inline'`), 4 KB JSON payload cap, and broader IP rate limiting.

## [v0.4.1](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.4.1) — 2026-12-09

- Gated automated GitHub Releases on passing CI (`ruff`, `mypy`, `pytest`, `hassfest`, `hacs/action`).

## [v0.4.0](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.4.0) — 2026-12-09

- Added `cover.*` support (garage doors & driveway gates), friendly *"Not Active Yet"* screen for scheduled links, expiration time display on the guest page, and optional guest arrival notes.

## [v0.3.2](https://github.com/bennetschubert/ha-doorshare/releases/tag/v0.3.2) — 2026-12-09

- Added French (`fr`), Spanish (`es`), Dutch (`nl`), and Italian (`it`) translations across HA UI and guest page, plus automated demo GIF/MP4.
