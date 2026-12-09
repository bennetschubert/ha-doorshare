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
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bennetschubert/ha-doorshare" alt="License" /></a>
</p>

---

## Features

- **No guest app or HA account**: Guests open a clean, frameless mobile web page (auto-localized in English & German, with automatic dark/light mode).
- **Flexible link lifetimes**: Quick presets (`15m`, `1h`, `Today`, `Weekend`, `Permanent`) or custom start/end date ranges.
- **Per-door scoping**: Works with any Home Assistant `lock`, `button`, `switch`, or `script` entity (e.g., building buzzer only for deliveries/neighbours, building + flat door for friends).
- **Self-service PIN + sliding device cookie**: Optional per-link 4–6 digit PIN chosen by the recipient on first open. Trusted devices get 1-tap unlocking via an `HttpOnly; SameSite=Strict` cookie (up to 10 devices per link), while forwarded links are blocked by the PIN.
- **Native Home Assistant UI & Entities**:
  - Manage links and scan **QR codes** directly in **Settings → Devices & Services → DoorShare → Configure**.
  - Each active link automatically creates an HA device with **Sensors** (`Status`, `Last used`, `Uses`) and reversible **Configuration** controls (`Enabled`, per-door `Allow …`, `Require PIN`, `Valid until`) — auto-cleaned when expired or revoked.
- **Automation-ready**: Logs unlocks and blocked attempts to each link's **Logbook** and fires native HA events (`doorshare_door_opened`, `doorshare_pin_locked_out`, `doorshare_access_denied`).
- **Admin-only services**: `doorshare.create_link` (returns `{ id, url, ... }`), `doorshare.revoke_link`, and `doorshare.reset_pin` — ideal for 1-tap Apple/Android Shortcuts.

### Guest Experience

Guests tap their link in any mobile browser—no app install or Home Assistant login required. The page adapts automatically to light/dark mode and browser language (`en`/`de`). For PIN-protected links (e.g., permanent neighbour keys), recipients choose their own 4–6 digit PIN on first open and get 1-tap unlocking on that device afterwards.

<p align="center">
  <img src="assets/screenshots/guest-doors-light.png" alt="Guest Door Opener (Light Mode)" width="225" />
  &nbsp;&nbsp;
  <img src="assets/screenshots/guest-doors-dark.png" alt="Guest Door Opener (Dark Mode)" width="225" />
  &nbsp;&nbsp;
  <img src="assets/screenshots/guest-pin.png" alt="Self-Service PIN Setup" width="225" />
</p>

## Installation (HACS)

1. Open **HACS** in Home Assistant.
2. Click the menu (**⋮**) in the top-right corner → **Custom repositories**.
3. Add `https://github.com/bennetschubert/ha-doorshare` with category **Integration**.
4. Search for **DoorShare**, click **Download**, and **restart Home Assistant**.

## Setup

1. Go to **Settings → Devices & Services → Add Integration → DoorShare**.
2. Select the door entities you want to share (`lock`, `button`, `switch`, or `script`).
3. Leave **Public base URL** empty to auto-detect your Home Assistant external URL (e.g., Nabu Casa `https://<id>.ui.nabu.casa`), or set a custom base URL if desired.

<p align="center">
  <img src="assets/screenshots/ha-settings.png" alt="DoorShare integration settings in Home Assistant" width="660" />
</p>

### Supported Entity Actions
- `button.*` → `button.press`
- `switch.*` → `switch.turn_on`
- `lock.*` → `lock.open` (falls back to `lock.unlock` if unlatch isn't supported)
- `script.*` → `script.turn_on`

## Everyday Usage

### Creating & Sharing Links in Home Assistant
Open **Settings → Devices & Services → DoorShare → Configure**:
- **Create new link**: Pick door(s), duration (`15m`, `1h`, `Today`, `Weekend`, `Permanent`, or `Custom`), optional label, and optional self-service PIN.
- **Share immediately**: Scan the **QR code** in person or copy the generated URL.
- **Manage active links**: Re-show a link's QR/URL, reset a forgotten PIN, or revoke a link immediately.

<p align="center">
  <img src="assets/screenshots/ha-create-link.png" alt="Create new DoorShare link" width="420" />
  &nbsp;
  <img src="assets/screenshots/ha-qr-code.png" alt="Share link ready with QR code" width="420" />
</p>

<p align="center">
  <img src="assets/screenshots/ha-manage-links.png" alt="Manage active DoorShare links" width="660" />
</p>

### Managing Links as Native Home Assistant Devices
Every active link appears as a native device under **DoorShare** with live **Sensors** (`Status`, `Last used`, `Uses`), reversible **Configuration** controls (`Enabled` to temporarily pause a link, per-door `Allow …` switches, `Require PIN`, `Valid until`), and its own **Activity / Logbook** feed. Expired or revoked links clean up their entities automatically.

<p align="center">
  <img src="assets/screenshots/ha-device.png" alt="DoorShare link device page in Home Assistant" width="680" />
</p>

### 1-Tap Sharing with Apple Shortcuts (iOS)
Use the `doorshare.create_link` service (returns `{ id, url, label, doors, valid_until, pin_required }`):
1. **Home Assistant → Call Service**: `doorshare.create_link` with `{"label": "DHL", "duration_minutes": 15}`
2. **Get Dictionary Value**: key `url` from the service result
3. **Share** (opens the native iOS Share Sheet directly for WhatsApp/iMessage) or **Copy to Clipboard**

### Notification Automation Example
DoorShare intentionally does not hardcode notification routing—use standard Home Assistant automations on its native events:

```yaml
alias: "DoorShare: Notify on Door Opened"
trigger:
  - trigger: event
    event_type: doorshare_door_opened
action:
  - action: notify.mobile_app_your_phone
    data:
      title: "DoorShare"
      message: "{{ trigger.event.data.door_name }} opened by {{ trigger.event.data.label }}"
```

Available events:
- `doorshare_door_opened` (`link_id`, `label`, `door_entity_id`, `door_name`, `use_count`)
- `doorshare_pin_locked_out` (`link_id`, `label`)
- `doorshare_access_denied` (`link_id`, `label`, `reason`: `expired` | `disabled` | `not_yet_valid`)

## Security Notes

Because the guest page (`/doorshare#<token>`) and API (`/api/doorshare`) are served directly by Home Assistant without HA login (`requires_auth = False`):
- **Enable 2FA (MFA)** on your Home Assistant user accounts (guests will see your HA hostname).
- **URL fragment tokens**: Tokens are placed in `#<token>` and sent only inside the TLS-encrypted `POST` body, keeping them out of HTTP `GET` logs and `Referer` headers.
- **Cryptography & brute-force protection**: 192-bit random tokens, `scrypt` salted PIN hashes, SHA-256 device cookie hashes, constant-time comparisons, 5-attempt / 15-minute per-link PIN lockout, and secondary per-IP rate limiting.
- **Browser hardening**: `HttpOnly; SameSite=Strict` (+ `Secure` over HTTPS) cookies, `Sec-Fetch-Site` / `Origin` checks, strict CSP (`frame-ancestors 'none'`), and `Referrer-Policy: no-referrer`.

## Contributing

Contributions are very welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for the fast local development setup (`pytest` + single-container HA Docker harness).

## License

[MIT](LICENSE)
