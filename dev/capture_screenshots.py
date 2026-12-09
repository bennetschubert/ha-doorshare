"""Capture deterministic documentation screenshots for DoorShare using Playwright.

Usage:
    .venv/bin/python dev/capture_screenshots.py
    .venv/bin/python dev/capture_screenshots.py --guest-only

Requires HA_DEV_USER and HA_DEV_PASS in .env (or environment) and the local
dev Home Assistant container running on http://localhost:8123 so Home Assistant
UI screenshots (device page + QR code dialog) are always captured alongside the
guest page screenshots.
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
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

            for filename, scheme, payload, status, selector in (
                ("guest-doors-light.png", "light", doors_payload, 200, "#doorList button"),
                ("guest-doors-dark.png", "dark", doors_payload, 200, "#doorList button"),
                ("guest-pin.png", "light", pin_payload, 401, "#pinForm"),
            ):
                ctx = browser.new_context(
                    viewport={"width": 390, "height": 740},
                    device_scale_factor=2,
                    color_scheme=scheme,
                    locale="en-US",
                )
                page = ctx.new_page()
                _mock_api(page, payload, status=status)
                page.goto(url, wait_until="networkidle")
                page.wait_for_selector(selector)
                page.screenshot(path=str(OUT_DIR / filename))
                ctx.close()

            browser.close()
    finally:
        server.shutdown()

    print("Saved guest screenshots to", OUT_DIR)


def _login_ha(page: Page, username: str, password: str) -> None:
    page.goto(
        f"{HA_URL}/config/integrations/integration/doorshare",
        wait_until="networkidle",
    )
    if "/auth/authorize" in page.url:
        page.fill('input[name="username"]', username)
        page.fill('input[name="password"]', password)
        page.keyboard.press("Enter")
        page.wait_for_url("**/config/integrations/**", timeout=15000)
        page.wait_for_load_state("networkidle")


def capture_ha_screenshots(username: str, password: str) -> None:
    """Capture Home Assistant Device page and QR code dialog screenshots."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1180, "height": 840},
            device_scale_factor=2,
            color_scheme="light",
            locale="en-US",
        )
        page = ctx.new_page()
        _login_ha(page, username, password)
        page.wait_for_timeout(1200)

        # 1. Open Configure -> Manage active links -> Show link (QR code dialog)
        configure_btn = page.get_by_role("button", name="Configure").or_(
            page.get_by_role("button", name="Konfigurieren")
        ).first
        configure_btn.click()
        page.wait_for_timeout(600)

        manage_item = page.get_by_text("Manage active links").or_(
            page.get_by_text("Aktive Links verwalten")
        ).first
        manage_item.click()
        page.wait_for_timeout(600)

        submit_btn = page.get_by_role("button", name="Submit").or_(
            page.get_by_role("button", name="Absenden")
        ).first
        submit_btn.click()
        page.get_by_text("Share link ready").or_(
            page.get_by_text("Link bereit zum Teilen")
        ).first.wait_for(timeout=10000)
        page.wait_for_timeout(600)

        page.screenshot(path=str(OUT_DIR / "ha-qr-code.png"))
        print("Saved", OUT_DIR / "ha-qr-code.png")

        # Navigate directly to the first DoorShare link device page
        href = page.locator('a[href*="/config/devices/device/"]').first.get_attribute(
            "href"
        )
        if not href:
            raise RuntimeError("No active DoorShare link device found in HA")
        page.goto(f"{HA_URL}{href}", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT_DIR / "ha-device.png"))
        print("Saved", OUT_DIR / "ha-device.png")

        browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture DoorShare docs screenshots.")
    parser.add_argument(
        "--guest-only",
        action="store_true",
        help="Capture only the offline guest page screenshots.",
    )
    args = parser.parse_args()

    capture_guest_screenshots()
    if args.guest_only:
        return

    dotenv = _load_dotenv()
    user = os.environ.get("HA_DEV_USER") or dotenv.get("HA_DEV_USER")
    pw = (
        os.environ.get("HA_DEV_PASSWORD")
        or dotenv.get("HA_DEV_PASSWORD")
        or os.environ.get("HA_DEV_PASS")
        or dotenv.get("HA_DEV_PASS")
    )
    if not user or not pw:
        print(
            "Error: HA_DEV_USER and HA_DEV_PASSWORD are required to capture Home Assistant UI screenshots.\n"
            "Add them to your gitignored .env file:\n\n"
            "  HA_DEV_USER=your_dev_username\n"
            "  HA_DEV_PASSWORD=your_dev_password\n\n"
            "Then re-run: .venv/bin/python dev/capture_screenshots.py\n"
            "(Or pass --guest-only to capture only the guest page screenshots.)",
            file=sys.stderr,
        )
        sys.exit(1)

    capture_ha_screenshots(user, pw)


if __name__ == "__main__":
    main()
