# Dashboard Card (`custom:doorshare-card`)

## Overview & Visual Editor

DoorShare automatically registers a native, responsive **Dashboard Card** (no manual Lovelace resource setup required). To add it, open any dashboard → **Edit Dashboard (✎)** → **+ Add Card** → search for **DoorShare**.

It is designed as a compact, native-feeling **keyring card** on your dashboard:

- **Keyring on the dashboard, details in a native modal**: Each active key is shown as a compact Tile row with its status icon, doors, use count, and an amber **`No PIN`** warning badge when unprotected. Tap **`+ Hand out key`** to open the creation dialog, or tap any key to open its **Key Details** modal (`<ha-dialog>`).
- **1-tap hand-off & QR code on demand**: Inside the Key Details modal, tap **Share…** (opens the native iOS/Android Share Sheet for WhatsApp, Signal, iMessage, AirDrop) or **Copy Link**, toggle the **QR code** when someone is standing next to you, jump straight to any door or DoorShare entity, or **Pause** / **Delete** the key.
- **Smart door defaults**: Without an explicit `doors` filter, the card defaults to `lock.*` entities and `cover.*` entities with `device_class` `door`, `garage`, or `gate` (you can still pick any `button`, `switch`, or `script` entity in the card editor or non-admin allowlist).
- **Fully configurable in the Visual Editor**:
  - **Shared options**: `title`, `doors` (optional entity filter), `Visible sections` (`New link form & active links`, `New link form only`, or `Active links only`).
  - **New Link Form**: `default_duration` (`15m`, `1h`, `today`, `weekend`, `permanent`, `custom`), `show_note`, `show_pin`, `default_pin_required`.
  - **Active Links**: `show_all_links` (ignore card door filter), `allow_toggle`, `allow_revoke`.

| **Dashboard Card (Keyring)** | **Key Details Modal** |
| :---: | :---: |
| <img src="screenshots/ha-card.png" alt="DoorShare Dashboard Card in Home Assistant" width="380" /> | <img src="screenshots/ha-card-modal.png" alt="DoorShare Key Details Modal in Home Assistant" width="380" /> |
| Compact Tile rows with status icons, `No PIN` warning, and 1-tap Share. | Tap any key for doors, validity, Share/QR, entity jump, and Pause/Delete. |

<p align="center">
  <img src="media/card-demo.gif" alt="DoorShare Dashboard Card demo: create a key, inspect details, and toggle QR code" width="560" />
</p>

## Card YAML Examples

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
| <img src="screenshots/ha-card-courier.png" alt="Compact Courier DoorShare Card" width="360" /> | <img src="screenshots/ha-card-housemate.png" alt="Housemate DoorShare Card" width="360" /> |
| `create_only`, 1 door — tap the card to open the streamlined create modal (no note/PIN clutter). | `Today` default, PIN pre-checked in the create modal, Delete hidden in key details. |

## Allowing Non-Admin Housemates (Optional)

By default, **only Home Assistant administrators** can create or manage DoorShare links. If you want housemates or family members without admin rights to share specific doors from a dashboard:

1. Open **Settings → Devices & Services → DoorShare → Configure (⚙️)**.
2. Enable **Allow non-admin Home Assistant users to manage links on dashboards**.
3. Under **Doors allowed for non-admin users**, select the exact door entities they are allowed to share *(fail-closed: if left empty, non-admin users cannot share any doors)*.

Both the explicit allowlist and Home Assistant's `control` entity permissions are enforced on every WebSocket command (all doors on a link must be allowed for the user).
