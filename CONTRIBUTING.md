# Contributing to DoorShare

Thanks for helping improve DoorShare! The project is intentionally kept small, zero-build, and fast to iterate on.

## Quick Local Setup

### 1. Fast Unit Tests & Linting (< 1 second, no Home Assistant install needed)
Core link/PIN/cookie/rate-limit logic ([links.py](custom_components/doorshare/links.py)) and the guest API handler ([views.py](custom_components/doorshare/views.py)) have zero Home Assistant runtime imports and run directly with `pytest` and `ruff`.

Set up a local virtual environment once (with `uv` or standard `python3 -m venv`):

```bash
uv venv .venv && uv pip install --python .venv/bin/python pytest ruff mypy
# or: python3 -m venv .venv && .venv/bin/pip install pytest ruff mypy
```

Run the exact same checks as CI before pushing:

```bash
.venv/bin/ruff check . && .venv/bin/mypy && .venv/bin/pytest -v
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
Screenshots in `docs/screenshots/` are generated automatically via Playwright ([dev/capture_screenshots.py](dev/capture_screenshots.py)) so they stay in sync with the UI:

```bash
uv pip install --python .venv/bin/python playwright
.venv/bin/playwright install chromium
```

Add your local dev Home Assistant credentials to the gitignored `.env` file:

```dotenv
HA_DEV_USER=your_dev_username
HA_DEV_PASSWORD=your_dev_password
```

With the local dev container running (`docker compose -f dev/docker-compose.yml up -d`), run:

```bash
.venv/bin/python dev/capture_screenshots.py
```

This regenerates the guest mobile screenshots (`guest-doors-light.png`, `guest-doors-dark.png`, `guest-pin.png`, `guest-pin-entry.png`, `messenger-preview.png`) and the Home Assistant UI screenshots (`ha-settings.png`, `ha-create-link.png`, `ha-manage-links.png`, `ha-qr-code.png`, `ha-device.png`, `ha-card.png`, `ha-card-modal.png`, `ha-card-courier.png`, `ha-card-housemate.png`), while verifying the dashboard card user stories (modals, QR toggle, HTTP copy fallback, and editor modes). Pass `--guest-only` to regenerate only the offline guest & messenger screenshots.

To regenerate the animated demos (`docs/media/demo.gif`/`.mp4` for the guest flow and `docs/media/card-demo.gif`/`.mp4` for the dashboard card, using Playwright + `ffmpeg`):

```bash
.venv/bin/python dev/generate_demo.py
.venv/bin/python dev/generate_card_demo.py
```

## Repository Layout

```text
custom_components/doorshare/
├── manifest.json         # HA metadata & dependencies
├── const.py              # Constants & event names
├── __init__.py           # Setup/unload, Store, services, entity auto-cleanup
├── config_flow.py        # Setup, settings OptionsFlow & link ConfigSubentryFlow
├── links.py              # Pure-Python LinkRegistry & IpRateLimiter (stdlib only)
├── views.py              # Public GET /doorshare & POST /api/doorshare views
├── websocket.py          # Authenticated WebSocket API for the dashboard card
├── sensor.py             # Dynamic Status, Last used & Uses sensors per link
├── switch.py             # Dynamic Enabled switch per link
├── diagnostics.py        # Secret-free HA diagnostics download
├── services.yaml         # Service schemas for create_link / revoke_link / reset_pin
├── brand/                # HA local integration icons (256x256, 512x512)
├── translations/         # en, de, fr, es, nl, it (PRs for more languages welcome!)
└── www/
    ├── guest.html        # Single self-contained mobile guest page
    ├── doorshare-card.js # Zero-build Lovelace dashboard card + visual editor
    └── preview.png       # Open Graph link preview card (1200x630)
```

## Adding a Translation

Translations are one of the easiest and most helpful ways to contribute — no Python setup required:

1. **Home Assistant UI**: Copy `custom_components/doorshare/translations/en.json` to `custom_components/doorshare/translations/<lang>.json` (using the ISO 639-1 code, e.g., `fr.json`, `es.json`, `nl.json`) and translate the string values (keep keys and `{placeholders}` unchanged).
2. **Mobile Guest Page**: In `custom_components/doorshare/www/guest.html`, add a matching `<lang>: { ... }` entry inside the `STRINGS` object. The page automatically detects the visitor's browser language from `STRINGS` and falls back to English for any missing keys.
3. Open a pull request — CI (`hassfest`) will automatically validate the JSON structure.

## Pull Request Checklist

- Keep `links.py` and `process_guest_api` free of Home Assistant runtime imports so Tier-1 `pytest` stays instant.
- Never expose raw link tokens or URLs in Home Assistant entity state attributes.
- Run `.venv/bin/ruff check . && .venv/bin/mypy && .venv/bin/pytest -v` before opening a PR (includes `doorshare-card.js` syntax, 6-language translation sync, and diagnostics secret-redaction checks).
- If your change updates the guest page, config flow, or dashboard card UI, refresh screenshots & verify the card user stories with `.venv/bin/python dev/capture_screenshots.py`.
- CI automatically runs `pytest`, `ruff`, `mypy`, `node --check`, `hassfest`, and `hacs/action` on every PR.

## Releasing (Maintainers)

1. Bump `"version"` in `custom_components/doorshare/manifest.json` and `pyproject.toml`.
2. Commit the bump and push a matching tag:
   ```bash
   git tag vX.Y.Z && git push origin main --tags
   ```
3. `.github/workflows/release.yml` verifies the tag matches `manifest.json` and automatically publishes the GitHub Release for HACS.
