"""Capture deterministic documentation screenshots for DoorShare using Playwright.

Usage:
    .venv/bin/python dev/capture_screenshots.py

Guest page screenshots (light, dark, PIN setup) are captured directly from
custom_components/doorshare/www/guest.html with mocked API responses so they
work identically on any machine without needing HA credentials.

If HA_DEV_USER and HA_DEV_PASS are set (e.g. in .env) and the local dev
Home Assistant container is running on http://localhost:8123, this script also
captures the Home Assistant Device page and Configure QR code dialog.
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
from typing import Any

from playwright.sync_api import Page, Route, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
GUEST_HTML = ROOT / "custom_components" / "doorshare" / "www" / "guest.html"
OUT_DIR = ROOT / "assets" / "screenshots"
HA_URL = os.environ.get("HA_DEV_URL", "http://localhost:8123").rstrip("/")


def _load_dotenv() -> dict[str, str]:
    env: dict[str, str] = {}
    dotenv = ROOT / ".env"
    if not dotenv.exists():
        return env
    for raw in dotenv.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip("'\"")
    return env


def _start_guest_server() -> tuple[ThreadingHTTPServer, str]:
    html_bytes = GUEST_HTML.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_bytes)

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}/doorshare#demo-token"


def _mock_api(page: Page, payload: dict[str, Any], status: int = 200) -> None:
    def _handle(route: Route) -> None:
        route.fulfill(
            status=status,
            content_type="application/json",
            body=json.dumps(payload),
        )

    page.route("**/api/doorshare", _handle)


def capture_guest_screenshots() -> None:
    """Capture mobile Retina screenshots of the DoorShare guest page."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    server, url = _start_guest_server()
    doors_payload = {
        "ok": True,
        "status": "ok",
        "label": "Sarah",
        "pin_required": True,
        "doors": [
            {"entity_id": "switch.building_entrance", "name": "Building Entrance"},
            {"entity_id": "lock.flat_door", "name": "Flat Door"},
        ],
    }
    pin_payload = {"ok": False, "status": "pin_setup_required"}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            # 1. Guest Doors — Light mode
            ctx = browser.new_context(
                viewport={"width": 390, "height": 740},
                device_scale_factor=2,
                color_scheme="light",
                locale="en-US",
            )
            page = ctx.new_page()
            _mock_api(page, doors_payload, status=200)
            page.goto(url, wait_until="networkidle")
            page.wait_for_selector("#doorList button")
            page.screenshot(path=str(OUT_DIR / "guest-doors-light.png"))
            ctx.close()

            # 2. Guest Doors — Dark mode
            ctx = browser.new_context(
                viewport={"width": 390, "height": 740},
                device_scale_factor=2,
                color_scheme="dark",
                locale="en-US",
            )
            page = ctx.new_page()
            _mock_api(page, doors_payload, status=200)
            page.goto(url, wait_until="networkidle")
            page.wait_for_selector("#doorList button")
            page.screenshot(path=str(OUT_DIR / "guest-doors-dark.png"))
            ctx.close()

            # 3. Guest Self-Service PIN Setup — Light mode
            ctx = browser.new_context(
                viewport={"width": 390, "height": 740},
                device_scale_factor=2,
                color_scheme="light",
                locale="en-US",
            )
            page = ctx.new_page()
            _mock_api(page, pin_payload, status=401)
            page.goto(url, wait_until="networkidle")
            page.wait_for_selector("#pinForm")
            page.screenshot(path=str(OUT_DIR / "guest-pin.png"))
            ctx.close()

            browser.close()
    finally:
        server.shutdown()

    print("Saved guest screenshots to", OUT_DIR)


def capture_ha_screenshots(username: str, password: str) -> None:
    """Capture Home Assistant Device page screenshot from the local dev instance."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1100, "height": 820},
            device_scale_factor=2,
            color_scheme="light",
            locale="en-US",
        )
        page = ctx.new_page()
        page.goto(f"{HA_URL}/config/integrations/integration/doorshare", wait_until="networkidle")

        # Handle HA login screen if redirected
        if "/auth/authorize" in page.url:
            page.fill('input[name="username"]', username)
            page.fill('input[name="password"]', password)
            page.click('button[type="submit"], mwc-button, ha-button')
            page.wait_for_url("**/config/integrations/**", timeout=15000)

        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT_DIR / "ha-integration.png"))
        browser.close()
    print("Saved HA integration screenshot to", OUT_DIR / "ha-integration.png")


def main() -> None:
    capture_guest_screenshots()
    dotenv = _load_dotenv()
    user = os.environ.get("HA_DEV_USER") or dotenv.get("HA_DEV_USER")
    pw = os.environ.get("HA_DEV_PASS") or dotenv.get("HA_DEV_PASS")
    if user and pw:
        capture_ha_screenshots(user, pw)
    else:
        print(
            "Skipping HA UI screenshot (set HA_DEV_USER and HA_DEV_PASS in .env to include it)."
        )


if __name__ == "__main__":
    main()
