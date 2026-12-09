# Contributing to DoorShare

Thanks for helping improve DoorShare! The project is intentionally kept small, zero-build, and fast to iterate on.

## Quick Local Setup

### 1. Fast Unit Tests & Linting (< 1 second, no Home Assistant install needed)
Core link/PIN/cookie/rate-limit logic ([links.py](custom_components/doorshare/links.py)) and the guest API handler ([views.py](custom_components/doorshare/views.py)) have zero Home Assistant runtime imports and run directly with `pytest` and `ruff`.

Set up a local virtual environment once (with `uv` or standard `python3 -m venv`):

```bash
uv venv .venv && uv pip install --python .venv/bin/python pytest ruff
# or: python3 -m venv .venv && .venv/bin/pip install pytest ruff
```

Run the exact same checks as CI before pushing:

```bash
.venv/bin/ruff check . && .venv/bin/pytest -v
```

To auto-fix formatting/import-sorting issues:

```bash
.venv/bin/ruff check --fix .
```

### 2. Local Home Assistant Dev Container (~3s restarts)
A preconfigured local Home Assistant container with safe virtual door entities (`button.building_entrance`, `lock.flat_door`, `script.building_buzzer_script`) is included under `dev/`:

```bash
docker compose -f dev/docker-compose.yml up -d
```

- Open `http://localhost:8123` (complete the 1-time onboarding; state is saved in gitignored `dev/ha-config/.storage/`).
- Add **DoorShare** under **Settings → Devices & Services → Add Integration**.
- `./custom_components/doorshare` is bind-mounted directly into the container:
  - Changes to `www/guest.html` are live immediately on browser reload (no restart).
  - Changes to Python files take effect after `docker compose -f dev/docker-compose.yml restart homeassistant`.

### 3. Regenerating Documentation Screenshots
Screenshots in `assets/screenshots/` are generated automatically via Playwright ([dev/capture_screenshots.py](dev/capture_screenshots.py)) so they stay consistent whenever the guest UI changes:

```bash
uv pip install --python .venv/bin/python playwright
.venv/bin/playwright install chromium
.venv/bin/python dev/capture_screenshots.py
```

Guest page screenshots (`guest-doors-light.png`, `guest-doors-dark.png`, `guest-pin.png`) run completely offline against `www/guest.html` with mocked API responses. To also capture the Home Assistant UI screenshot from your running `dev/docker-compose.yml` container, add `HA_DEV_USER` and `HA_DEV_PASS` to your gitignored `.env` file before running the script.

## Repository Layout

```text
custom_components/doorshare/
├── manifest.json         # HA metadata & dependencies
├── const.py              # Constants & event names
├── __init__.py           # Setup/unload, Store, services, entity auto-cleanup
├── config_flow.py        # Setup & menu-driven OptionsFlow (with QR codes)
├── links.py              # Pure-Python LinkRegistry & IpRateLimiter (stdlib only)
├── views.py              # Public GET /doorshare & POST /api/doorshare views
├── sensor.py             # Dynamic Status, Last used & Uses sensors per link
├── switch.py             # Dynamic Enabled, Require PIN & per-door switches
├── datetime.py           # Dynamic Valid until datetime entity
├── services.yaml         # Service schemas for create_link / revoke_link / reset_pin
├── brand/                # HA local integration icons (256x256, 512x512)
├── translations/         # en.json, de.json (PRs for more languages welcome!)
└── www/guest.html        # Single self-contained mobile guest page
```

## Pull Request Checklist

- Keep `links.py` and `process_guest_api` free of Home Assistant runtime imports so Tier-1 `pytest` stays instant.
- Never expose raw link tokens or URLs in Home Assistant entity state attributes.
- Run `pytest -v` and `ruff check .` before opening a PR.
- CI automatically runs `pytest`, `ruff`, `hassfest`, and `hacs/action` on every PR.
