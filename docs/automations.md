# Automations, Blueprints & Services

Because DoorShare exposes native Home Assistant **events**, **services**, and **entities**, you can automate it however you like without hardcoded notification settings.

## 1. Ready-to-Import Blueprints (1-Click)

- **Activity & Security Notifications** — get notified when a door is opened, a PIN locks out after 5 failed tries, or someone attempts an expired/disabled link (with optional label filtering):

  [![Import Activity & Security Notifications Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbennetschubert%2Fha-doorshare%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdoorshare%2Fnotify_on_activity.yaml)

- **Calendar Event → Auto-Create Guest Link** — watch any HA Calendar (`calendar.guests`, `calendar.cleaner`, `calendar.airbnb`), create a scoped link matching the event's exact start & end times, and push the URL to your phone:

  [![Import Calendar Guest Link Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbennetschubert%2Fha-doorshare%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdoorshare%2Fcalendar_guest_link.yaml)

- **Doorbell While Away → Instant 15-Min Link** — when your doorbell rings while nobody is home, generate a temporary building-door link and push it to your phone ready to forward:

  [![Import Doorbell Instant Link Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbennetschubert%2Fha-doorshare%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdoorshare%2Fdoorbell_instant_link.yaml)

## 2. Native Events

- `doorshare_door_opened` (`link_id`, `label`, `door_entity_id`, `door_name`, `use_count`)
- `doorshare_pin_locked_out` (`link_id`, `label`)
- `doorshare_access_denied` (`link_id`, `label`, `reason`: `expired` | `disabled` | `not_yet_valid`)

## 3. Dynamic Link Creation & External Tools (`doorshare.create_link`, `doorshare.list_links`)

The admin-only `doorshare.create_link` service returns `{ id, url, label, doors, valid_from, valid_until, pin_required, note }`, and `doorshare.list_links` returns secret-free metadata for active/scheduled links (ideal for calendar/booking sync). See **[External Integrations & Automation Recipes](integrations.md)** for copy-paste recipes covering:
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

## 4. Auto-Pause Links (e.g., Vacation Mode)

Every active link has a native **`Enabled`** switch (`switch.doorshare_<label>_enabled`). You can pause and resume links automatically from any standard Home Assistant automation—for example, disabling a cleaner's or pet sitter's link whenever your *Vacation Mode* helper turns off, without losing their PIN or trusted devices.
