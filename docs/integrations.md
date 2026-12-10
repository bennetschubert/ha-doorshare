# External Integrations & Automation Recipes

DoorShare's admin-only services (`doorshare.create_link`, `doorshare.list_links`, `doorshare.revoke_link`, `doorshare.reset_pin`) work natively through Home Assistant's built-in REST API and automations — no extra add-on or custom API key needed.

## 1. Home Assistant REST API (`curl`, n8n, Node-RED, Python)

Create a **Long-Lived Access Token** for an **admin** user in Home Assistant (*Profile → Security → Long-Lived Access Tokens*), then call any DoorShare service with `?return_response`:

### Create a Link
```bash
curl -sS -X POST \
  -H "Authorization: Bearer $HA_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "label": "Airbnb - Alex",
    "doors": ["switch.building_entrance", "lock.flat_door"],
    "valid_from": "2026-12-12T15:00:00+01:00",
    "valid_until": "2026-12-14T11:00:00+01:00",
    "pin_required": true,
    "note": "Push firmly when it buzzes — 3rd floor left"
  }' \
  "https://your-ha.example.com/api/services/doorshare/create_link?return_response"
```

Response (`service_response`):
```json
{
  "service_response": {
    "id": "a1b2c3d4e5f60718",
    "url": "https://your-ha.example.com/doorshare#...",
    "label": "Airbnb - Alex",
    "doors": ["switch.building_entrance", "lock.flat_door"],
    "valid_from": "2026-12-12T14:00:00+00:00",
    "valid_until": "2026-12-14T10:00:00+00:00",
    "pin_required": true,
    "note": "Push firmly when it buzzes — 3rd floor left"
  }
}
```

### List Active / Scheduled Links (Secret-Free)
Useful for n8n / Node-RED / calendar sync workflows to look up a `link_id` by `label` before revoking:

```bash
curl -sS -X POST \
  -H "Authorization: Bearer $HA_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"label": "Airbnb"}' \
  "https://your-ha.example.com/api/services/doorshare/list_links?return_response"
```

*(Tokens, PIN hashes, and device cookies are never returned by `list_links`.)*

### Revoke a Link
```bash
curl -sS -X POST \
  -H "Authorization: Bearer $HA_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"link_id": "a1b2c3d4e5f60718"}' \
  "https://your-ha.example.com/api/services/doorshare/revoke_link"
```

---

## 2. Apple Shortcuts (1-Tap Share from iPhone / Action Button)

Create a 15-minute delivery link and open the iOS Share Sheet (or copy it straight to clipboard) in one tap:

1. Open the **Shortcuts** app on iOS → **+** (New Shortcut).
2. Add **Get Contents of URL**:
   - **URL**: `https://your-ha.example.com/api/services/doorshare/create_link?return_response`
   - **Method**: `POST`
   - **Headers**:
     - `Authorization`: `Bearer <YOUR_LONG_LIVED_TOKEN>`
     - `Content-Type`: `application/json`
   - **Request Body** (`JSON`):
     - `doors`: `["switch.building_entrance"]` *(array of door entity IDs)*
     - `label`: `Delivery` *(or use **Ask Each Time**)*
     - `duration_minutes`: `15`
3. Add **Get Dictionary Value**: Key `service_response.url` from **Contents of URL**.
4. Add **Copy to Clipboard** (and/or **Share**) with that value.

Pin the shortcut to your Home Screen, Lock Screen, or iPhone Action Button.

---

## 3. Home Assistant Dashboard 1-Tap Button

Add a script that creates a 15-minute link and pushes it to your phone, then trigger it from any dashboard button card:

```yaml
script:
  doorshare_quick_delivery_link:
    alias: "Create 15-min Delivery Link"
    sequence:
      - action: doorshare.create_link
        data:
          label: "Delivery"
          doors:
            - switch.building_entrance
          duration_minutes: 15
          note: "Please leave the parcel by the stairs"
        response_variable: new_link
      - action: notify.mobile_app_your_phone
        data:
          title: "Delivery Link Ready (15 min)"
          message: "{{ new_link.url }}"
```

Dashboard card:
```yaml
type: button
name: 15-min Delivery Link
icon: mdi:door-open
tap_action:
  action: perform-action
  perform_action: script.doorshare_quick_delivery_link
```

---

## 4. n8n / Node-RED (Short-Term Rental / Booking Sync)

1. Trigger on your booking webhook or calendar event (Airbnb, Booking.com, Google Calendar).
2. Send an **HTTP Request** (`POST`) to `/api/services/doorshare/create_link?return_response` with `valid_from` = check-in time, `valid_until` = check-out time, `pin_required: true`, and `note` = check-in instructions.
3. Email or WhatsApp `service_response.url` to your guest — if they tap the link before check-in, DoorShare automatically shows a friendly *"Not Active Yet"* screen with their exact check-in time.
4. On cancellation, call `/api/services/doorshare/list_links?return_response` with `{"label": "<booking_ref>"}` and pass the returned `id` to `/api/services/doorshare/revoke_link`.
