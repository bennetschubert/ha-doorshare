# Changelog

All notable changes to **DoorShare** are documented in this file.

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
