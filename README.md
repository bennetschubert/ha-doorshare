<p align="center">
  <img src="assets/logo.svg" alt="DoorShare Logo" width="88" />
</p>

<h1 align="center">DoorShare</h1>

<p align="center">
  Share temporary or permanent scoped access to your Home Assistant door locks via a link — no guest app or login required.
</p>

<p align="center">
  <a href="https://github.com/bennetschubert/ha-doorshare/actions/workflows/ci.yml"><img src="https://github.com/bennetschubert/ha-doorshare/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/bennetschubert/ha-doorshare/releases"><img src="https://img.shields.io/github/v/release/bennetschubert/ha-doorshare" alt="Release" /></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/Changelog-View-blue" alt="Changelog" /></a>
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bennetschubert/ha-doorshare" alt="License" /></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bennetschubert&repository=ha-doorshare&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open a repository inside the Home Assistant Community Store." /></a>
</p>

<p align="center">
  <img src="assets/demo.gif" alt="DoorShare Demo: Create link in Home Assistant, share via messenger, 1-tap guest unlock, and live HA device control" width="760" />
</p>

---

## Why DoorShare?

Let people into your building or home **without** handing out spare keys, installing apps, or creating Home Assistant accounts:

- **Delivery drivers & couriers**: Share a **15-minute** link scoped to the building buzzer only—expires automatically.
- **Friends & visiting family**: Grant building + flat door access for **today**, a **weekend**, or a custom date range.
- **Neighbours, cleaners & pet sitters**: Issue individual **permanent** links (optionally protected by a self-service PIN), pause them anytime with a single `Enabled` switch, or revoke one person's link without affecting anyone else.

## How It Works

1. **Create a link in Home Assistant** — pick which door(s) to share, how long it stays valid (`15m`, `1h`, `Today`, `Weekend`, `Permanent`, or `Custom`), and optionally require a PIN.
2. **Share the link or QR code** — send the generated URL or let someone scan the QR code in person.
3. **Your guest opens the link** — their browser loads a minimal mobile page showing *only* the doors you granted for that link (no app install, no HA account).
4. **Stay in control** — track usage in Home Assistant's Logbook, pause/edit a link from its native HA device page, or revoke it immediately.

## Features

- **Per-door scoping**: Works with any Home Assistant `lock`, `button`, `cover` (garage doors & gates), `switch`, or `script` entity (e.g., building buzzer only for deliveries/neighbours, building + flat door for friends).
- **Flexible lifetimes & clear feedback**: Quick presets (`15m`, `1h`, `Today`, `Weekend`, `Permanent`) or custom start/end date ranges. Guests see when a temporary link expires, and scheduled links opened early display a friendly *"Not Active Yet"* screen with the exact start time.
- **Optional guest note**: Attach short arrival instructions (e.g., *"Push firmly — 3rd floor left"*) right on the guest page next to the door buttons.
- **Self-service PIN + trusted devices**: Optional per-link 4–6 digit PIN chosen by the recipient on first open. Trusted devices get 1-tap unlocking via an `HttpOnly; SameSite=Strict` cookie (up to 10 devices per link), while forwarded links are blocked by the PIN.
- **Zero-friction guest page**: Frameless mobile web page with automatic dark/light mode and browser language detection (`en`, `de`, `fr`, `es`, `nl`, `it`).
- **Rich messenger link previews**: Built-in Open Graph metadata & preview card so links look clean and trustworthy in WhatsApp, iMessage, Signal, and Telegram—without leaking guest names or doors.
- **Native Home Assistant integration**: Manage links as native HA subentries (**+ Add share link**, **⚙️** to edit all settings & view QR/URL, **⋮ → Delete** to revoke), monitor active links via clean 4-entity HA devices (`Status`, `Last used`, `Uses`, `Enabled`), and trigger automations via native HA events.
- **Built-in Dashboard Card (`custom:doorshare-card`)**: Auto-registered Lovelace card with visual editor, door filtering, 1-tap OS Share Sheet / Copy Link / QR code, active links list with PIN-status warnings, and 6-language support.
- **Opt-in non-admin housemate access**: Safely delegate link sharing to non-admin household members on dashboards using an explicit fail-closed door allowlist + Home Assistant `control` permission checks.
- **Admin-only services**: `doorshare.create_link` (returns `{ id, url, valid_from, valid_until, ... }`), `doorshare.list_links` (secret-free lookup for automations), `doorshare.revoke_link`, and `doorshare.reset_pin` for automations, scripts, Apple Shortcuts, n8n, and Node-RED.

## Prerequisites

- **Remote HTTPS access to Home Assistant** *(required for guests outside your Wi-Fi)*: DoorShare serves the guest page directly from your Home Assistant instance, so it must be reachable over HTTPS—for example via **Home Assistant Cloud (Nabu Casa)**, a **Cloudflare Tunnel**, or your own **reverse proxy + domain** (Caddy, Nginx, Traefik, etc.).
- **At least one door entity in Home Assistant**: Any `lock`, `button`, `cover`, `switch`, or `script` entity controlling your building buzzer, smart lock, garage door, or gate.
- **Home Assistant 2025.3+** (and **HACS** for easy installation and updates).
- **2FA (MFA) enabled** on your Home Assistant user accounts *(strongly recommended whenever exposing HA remotely)*.

## Installation (HACS)

Click the button below to add DoorShare directly in HACS:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bennetschubert&repository=ha-doorshare&category=integration)

Or add it manually:

1. Open **HACS** in Home Assistant.
2. Click the menu (**⋮**) in the top-right corner → **Custom repositories**.
3. Add `https://github.com/bennetschubert/ha-doorshare` with category **Integration**.
4. Search for **DoorShare**, click **Download**, and **restart Home Assistant**.

## Setup

1. Go to **Settings → Devices & Services → Add Integration → DoorShare**.
2. Leave **Public base URL** empty to auto-detect your Home Assistant external URL (e.g., Nabu Casa `https://<id>.ui.nabu.casa`), or set a custom base URL if desired, and click **Submit**.
3. Click **+ Add share link** and pick the door entities (`lock`, `button`, `cover`, `switch`, or `script`) directly on each link.

<p align="center">
  <img src="assets/screenshots/ha-settings.png" alt="DoorShare integration settings in Home Assistant" width="660" />
</p>

### Supported Entity Actions
- `button.*` → `button.press`
- `cover.*` → `cover.open_cover`
- `switch.*` → `switch.turn_on`
- `lock.*` → `lock.open` (falls back to `lock.unlock` if unlatch isn't supported)
- `script.*` → `script.turn_on`

## Walkthrough

### 1. Create & Share a Link in Home Assistant
Open **Settings → Devices & Services → DoorShare** and click **+ Add share link**. Pick the door(s), duration, optional guest label, optional guest note, and optional PIN. DoorShare immediately generates a unique link and a scannable **QR code**.

| **Create a New Link** | **Share Link or Scan QR Code** | **Rich Messenger Preview** |
| :---: | :---: | :---: |
| <img src="assets/screenshots/ha-create-link.png" alt="Create new DoorShare link" width="320" /> | <img src="assets/screenshots/ha-qr-code.png" alt="Share link ready with QR code" width="320" /> | <img src="assets/screenshots/messenger-preview.png" alt="DoorShare rich link preview in messenger" width="230" /> |
| Choose allowed doors, duration, optional label, note, and optional PIN. | Copy the generated link or scan the QR code in person. | Links render a branded, privacy-safe preview in WhatsApp, iMessage, Signal, and Telegram. |

### 2. What Your Guest Sees When Opening the Link
Opening that link in any mobile browser goes straight to a clean, frameless door opener scoped strictly to the doors you selected—no app, no login, and **no PIN required by default**. It adapts automatically to light/dark mode and browser language (`en`, `de`, `fr`, `es`, `nl`, `it`).

If you want extra protection (for example on permanent neighbour links), you can **optionally** protect a link with a 4–6 digit PIN: either pre-set a PIN when creating the link, or enable **Require PIN** and leave the PIN empty so the recipient chooses their own on first open. Trusted devices get 1-tap access afterwards, while anyone else opening a forwarded link is blocked by the PIN.

| **Open Doors (Dark Mode)** | **Automatic Light Mode** | **Optional: Set PIN (First Open)** | **Optional: Enter PIN (New Device)** |
| :---: | :---: | :---: | :---: |
| <img src="assets/screenshots/guest-doors-dark.png" alt="Guest Door Opener (Dark Mode)" width="190" /> | <img src="assets/screenshots/guest-doors-light.png" alt="Guest Door Opener (Light Mode)" width="190" /> | <img src="assets/screenshots/guest-pin.png" alt="Optional Self-Service PIN Setup" width="190" /> | <img src="assets/screenshots/guest-pin-entry.png" alt="Optional PIN Entry on New Device" width="190" /> |
| Default experience: 1-tap door buttons with no login or PIN required. | Automatically follows the guest's OS light/dark theme and browser language (`en`/`de`/`fr`/`es`/`nl`/`it`). | Optional per-link PIN: on first open, the recipient sets their own 4–6 digit PIN. | Forwarded links or new devices must enter the PIN before any doors are shown. |

### 3. Manage, Pause, or Revoke Links Anytime
- **Native subentries on the DoorShare page**: Every active link appears as its own **Share link** subentry row right under DoorShare — click **⚙️** to edit doors, label, note, validity window, or PIN settings (then view its QR/URL), or **⋮ → Delete** to permanently revoke it (expired links automatically clean up their subentry and entities).
- **Clean 4-entity Link Device page**: Every active link gets a native HA device with live **Sensors** (`Status` — with read-only `valid_from`, `valid_until`, `pin_state`, `doors`, and `link_id` attributes for automations — plus `Last used` and `Uses`), an **`Enabled`** switch (pause/resume anytime or from automations), and its own **Activity / Logbook** feed.

| **Native Link Device Page** | **DoorShare Integration & Link Subentries** |
| :---: | :---: |
| <img src="assets/screenshots/ha-device.png" alt="DoorShare link device page in Home Assistant" width="420" /> | <img src="assets/screenshots/ha-manage-links.png" alt="DoorShare integration page with native link subentries" width="420" /> |
| Live sensors (`Status`, `Last used`, `Uses`), Activity logbook, and the `Enabled` switch to pause/resume anytime. | Click **+ Add share link** to create a link, **⚙️** to edit settings & show QR/URL, or **⋮ → Delete** to revoke. |

## Dashboard Card (`custom:doorshare-card`)

DoorShare automatically registers a native, responsive **Dashboard Card** (no manual Lovelace resource setup required). To add it, open any dashboard → **Edit Dashboard (✎)** → **+ Add Card** → search for **DoorShare**.

It is designed as a compact, native-feeling **keyring card** on your dashboard:

- **Keyring on the dashboard, details in a native modal**: Each active key is shown as a compact Tile row with its status icon, doors, use count, and an amber **`No PIN`** warning badge when unprotected. Tap **`+ Hand out key`** to open the creation dialog, or tap any key to open its **Key Details** modal (`<ha-dialog>`).
- **1-tap hand-off & QR code on demand**: Inside the Key Details modal, tap **Share…** (opens the native iOS/Android Share Sheet for WhatsApp, Signal, iMessage, AirDrop) or **Copy Link**, toggle the **QR code** when someone is standing next to you, jump straight to any door or DoorShare entity, or **Pause** / **Delete** the key.
- **Scope each card to what matters**: Filter a card to just your 1–2 most used doors instead of cluttering the dashboard with every entity in Home Assistant.
- **Fully configurable in the Visual Editor**:
  - **Shared options**: `title`, `doors` (optional entity filter), `Visible sections` (`New link form & active links`, `New link form only`, or `Active links only`).
  - **New Link Form**: `default_duration` (`15m`, `1h`, `today`, `weekend`, `permanent`, `custom`), `show_note`, `show_pin`, `default_pin_required`.
  - **Active Links**: `show_all_links` (ignore card door filter), `allow_toggle`, `allow_revoke`.

| **Dashboard Card (Keyring)** | **Key Details Modal** |
| :---: | :---: |
| <img src="assets/screenshots/ha-card.png" alt="DoorShare Dashboard Card in Home Assistant" width="380" /> | <img src="assets/screenshots/ha-card-modal.png" alt="DoorShare Key Details Modal in Home Assistant" width="380" /> |
| Compact Tile rows with status icons, `No PIN` warning, and 1-tap Share. | Tap any key for doors, validity, Share/QR, entity jump, and Pause/Delete. |

<p align="center">
  <img src="assets/card-demo.gif" alt="DoorShare Dashboard Card demo: create a key, inspect details, and toggle QR code" width="540" />
</p>

### Card YAML Examples

**1. Compact Courier / Quick-Share Card (Building Entrance only, PIN hidden)**
```yaml
type: custom:doorshare-card
title: Quick Building Access
doors:
  - button.building_entrance
display: create_only
default_duration: 15m
show_note: false
show_pin: false
```

**2. Housemate / Shared Tablet Card (Requires PIN by default, cannot delete links)**
```yaml
type: custom:doorshare-card
title: Guest Keys
doors:
  - button.building_entrance
  - lock.flat_door
display: both
default_duration: today
default_pin_required: true
allow_revoke: false
```

| **1. Quick Building Access (Courier)** | **2. Guest Keys (Housemate / Tablet)** |
| :---: | :---: |
| <img src="assets/screenshots/ha-card-courier.png" alt="Compact Courier DoorShare Card" width="360" /> | <img src="assets/screenshots/ha-card-housemate.png" alt="Housemate DoorShare Card" width="360" /> |
| `create_only`, 1 door — tap the card to open the streamlined create modal (no note/PIN clutter). | `Today` default, PIN pre-checked in the create modal, Delete hidden in key details. |

### Allowing Non-Admin Housemates (Optional)

By default, **only Home Assistant administrators** can create or manage DoorShare links. If you want housemates or family members without admin rights to share specific doors from a dashboard:

1. Open **Settings → Devices & Services → DoorShare → Configure (⚙️)**.
2. Enable **Allow non-admin Home Assistant users to manage links on dashboards**.
3. Under **Doors allowed for non-admin users**, select the exact door entities they are allowed to share *(fail-closed: if left empty, non-admin users cannot share any doors)*.

## Automations & Blueprints

Because DoorShare exposes native Home Assistant **events**, **services**, and **entities**, you can automate it however you like without hardcoded notification settings.

### 1. Ready-to-Import Blueprints (1-Click)

- **Activity & Security Notifications** — get notified when a door is opened, a PIN locks out after 5 failed tries, or someone attempts an expired/disabled link (with optional label filtering):

  [![Import Activity & Security Notifications Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbennetschubert%2Fha-doorshare%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdoorshare%2Fnotify_on_activity.yaml)

- **Calendar Event → Auto-Create Guest Link** — watch any HA Calendar (`calendar.guests`, `calendar.cleaner`, `calendar.airbnb`), create a scoped link matching the event's exact start & end times, and push the URL to your phone:

  [![Import Calendar Guest Link Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbennetschubert%2Fha-doorshare%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdoorshare%2Fcalendar_guest_link.yaml)

- **Doorbell While Away → Instant 15-Min Link** — when your doorbell rings while nobody is home, generate a temporary building-door link and push it to your phone ready to forward:

  [![Import Doorbell Instant Link Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbennetschubert%2Fha-doorshare%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdoorshare%2Fdoorbell_instant_link.yaml)

Or build your own automations using DoorShare's 3 native events:
- `doorshare_door_opened` (`link_id`, `label`, `door_entity_id`, `door_name`, `use_count`)
- `doorshare_pin_locked_out` (`link_id`, `label`)
- `doorshare_access_denied` (`link_id`, `label`, `reason`: `expired` | `disabled` | `not_yet_valid`)

### 2. Dynamic Link Creation & External Tools (`doorshare.create_link`, `doorshare.list_links`)
The admin-only `doorshare.create_link` service returns `{ id, url, label, doors, valid_from, valid_until, pin_required, note }`, and `doorshare.list_links` returns secret-free metadata for active/scheduled links (ideal for calendar/booking sync). See **[docs/integrations.md](docs/integrations.md)** for copy-paste recipes covering:
- **Home Assistant REST API** (`curl`, **n8n**, **Node-RED**)
- **Apple Shortcuts / iOS Action Button** (1-tap delivery link → Share Sheet / Clipboard)
- **Home Assistant Dashboard Button** (1-tap tile → link sent to your phone)

```yaml
action: doorshare.create_link
data:
  label: "Delivery"
  doors:
    - switch.building_entrance
  duration_minutes: 15
response_variable: new_link
```

### 3. Auto-Pause Links (e.g., Vacation Mode)
Every active link has a native **`Enabled`** switch (`switch.doorshare_<label>_enabled`). You can pause and resume links automatically from any standard Home Assistant automation—for example, disabling a cleaner's or pet sitter's link whenever your *Vacation Mode* helper turns off, without losing their PIN or trusted devices.

## Security Notes

Because the guest page (`/doorshare#<token>`) and API (`/api/doorshare`) are served directly by Home Assistant without HA login (`requires_auth = False`):
- **Enable 2FA (MFA)** on your Home Assistant user accounts (guests will see your HA hostname).
- **URL fragment tokens**: Tokens are placed in `#<token>` and sent only inside the TLS-encrypted `POST` body, keeping them out of HTTP `GET` logs and `Referer` headers.
- **Cryptography & brute-force protection**: 192-bit random tokens, `scrypt` salted PIN hashes, SHA-256 device cookie hashes, constant-time comparisons, 5-attempt / 15-minute per-link PIN lockout, and secondary per-IP rate limiting.
- **Browser hardening**: `HttpOnly; SameSite=Strict` (+ `Secure` over HTTPS) cookies, `Sec-Fetch-Site` / `Origin` checks, strict CSP (`frame-ancestors 'none'`), and `Referrer-Policy: no-referrer`.

See [SECURITY.md](SECURITY.md) for the full security model and private vulnerability reporting instructions.

## Troubleshooting

- **Guest link shows "Connection Error" or doesn't load on mobile data**: Verify your Home Assistant instance is reachable remotely over HTTPS (Nabu Casa, Cloudflare Tunnel, or reverse proxy) and that **Public base URL** (if set manually in *Configure → Integration settings*) matches that URL.
- **Guest sees "Link Unavailable"**: The link is either expired, disabled via its `Enabled` switch, or revoked. Check the link's **Activity / Logbook** or Home Assistant's global Logbook for `Blocked attempt on …`.
- **Recipient forgot their PIN**: On the **DoorShare** integration page, click **⚙️** on the link's subentry row and enable **Reset PIN** (they can choose a new PIN on next open).
- **Reporting a bug**: Go to **Settings → Devices & Services → DoorShare → ⋮ → Download diagnostics** to attach a secret-free diagnostics snapshot (tokens, PIN hashes, and cookies are never included).

## Removal

1. Go to **Settings → Devices & Services → DoorShare → ⋮ → Delete** (this removes the integration and all link devices/entities).
2. In **HACS**, remove **DoorShare** and restart Home Assistant.

## Contributing

Contributions — including new translations, bug reports, blueprints, and code — are very welcome!

- **Questions, ideas & automations**: Start a thread in [GitHub Discussions](https://github.com/bennetschubert/ha-doorshare/discussions).
- **Development & translations**: See [CONTRIBUTING.md](CONTRIBUTING.md) for the fast local dev setup (`pytest`, `ruff`, `mypy`, Playwright screenshots, the single-container HA Docker harness) and the step-by-step translation guide.

## License

[MIT](LICENSE)
