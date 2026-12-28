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
from base64 import b64encode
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
PREVIEW_PNG = ROOT / "custom_components" / "doorshare" / "www" / "preview.png"
OUT_DIR = ROOT / "docs" / "screenshots"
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
        "note": "Push firmly when it buzzes — 3rd floor left",
        "valid_until": "2026-12-13T22:59:00+00:00",
        "doors": [
            {"entity_id": "switch.building_entrance", "name": "Building Entrance"},
            {"entity_id": "lock.flat_door", "name": "Flat Door"},
        ],
    }
    pin_setup_payload = {"ok": False, "status": "pin_setup_required"}
    pin_entry_payload = {"ok": False, "status": "pin_required"}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            for filename, scheme, payload, status, selector in (
                ("guest-pin.png", "dark", pin_setup_payload, 401, "#pinForm"),
                ("guest-pin-entry.png", "dark", pin_entry_payload, 401, "#pinForm"),
                (
                    "guest-doors-dark.png",
                    "dark",
                    doors_payload,
                    200,
                    "#doorList button",
                ),
                (
                    "guest-doors-light.png",
                    "light",
                    doors_payload,
                    200,
                    "#doorList button",
                ),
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


def capture_messenger_preview() -> None:
    """Render a realistic dark-mode messenger link preview using the real preview.png."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    preview_b64 = b64encode(PREVIEW_PNG.read_bytes()).decode("ascii")
    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 20px;
    background: #0b141a;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex;
    justify-content: flex-end;
    align-items: center;
  }}
  .bubble {{
    width: 340px;
    background: #005c4b;
    border-radius: 14px 4px 14px 14px;
    padding: 6px;
    color: #e9edef;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
  }}
  .card {{
    background: rgba(0, 0, 0, 0.22);
    border-radius: 10px;
    overflow: hidden;
    margin-bottom: 8px;
  }}
  .card img {{
    width: 100%;
    display: block;
  }}
  .meta {{
    padding: 9px 11px 10px;
  }}
  .title {{
    font-size: 14px;
    font-weight: 600;
    color: #e9edef;
    margin: 0 0 3px;
  }}
  .desc {{
    font-size: 12.5px;
    color: #aebac1;
    margin: 0 0 4px;
    line-height: 1.35;
  }}
  .host {{
    font-size: 11.5px;
    color: #8696a0;
  }}
  .msg {{
    padding: 2px 6px 4px;
    font-size: 14px;
    line-height: 1.4;
  }}
  .url {{
    color: #53bdeb;
    text-decoration: underline;
    word-break: break-all;
  }}
  .time {{
    text-align: right;
    font-size: 11px;
    color: rgba(233, 237, 239, 0.65);
    margin-top: 2px;
  }}
</style>
</head>
<body>
  <div class="bubble">
    <div class="card">
      <img src="data:image/png;base64,{preview_b64}" alt="DoorShare preview">
      <div class="meta">
        <div class="title">DoorShare — Open Door</div>
        <div class="desc">Tap to open the shared door. No app or login required.</div>
        <div class="host">your-home.ui.nabu.casa</div>
      </div>
    </div>
    <div class="msg">
      Here's your key for the building door:<br>
      <span class="url">https://your-home.ui.nabu.casa/doorshare#k9X4…</span>
      <div class="time">18:19 ✓✓</div>
    </div>
  </div>
</body>
</html>"""

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 380, "height": 370},
            device_scale_factor=2,
        )
        page = ctx.new_page()
        page.set_content(html, wait_until="load")
        page.screenshot(path=str(OUT_DIR / "messenger-preview.png"))
        browser.close()

    print("Saved", OUT_DIR / "messenger-preview.png")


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


def _close_dialog(page: Page) -> None:
    close_btn = page.get_by_role("button", name="Close").or_(
        page.get_by_role("button", name="Schließen")
    )
    if close_btn.count() > 0:
        close_btn.first.click()
    else:
        page.keyboard.press("Escape")
    page.wait_for_timeout(500)


def capture_ha_screenshots(username: str, password: str) -> None:
    """Capture Home Assistant subentry UI, QR code, and device screenshots."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1180, "height": 840},
            device_scale_factor=2,
            color_scheme="dark",
            locale="en-US",
        )
        page = ctx.new_page()
        _login_ha(page, username, password)
        page.wait_for_timeout(1500)

        # 1. Integration settings (parent Configure icon button)
        config_btns = page.get_by_role("button", name="Configure").or_(
            page.get_by_role("button", name="Konfigurieren")
        )
        config_btns.first.click()
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT_DIR / "ha-settings.png"))
        print("Saved", OUT_DIR / "ha-settings.png")
        _close_dialog(page)

        # 2. "+ Add share link" subentry flow form
        add_btn = page.get_by_role("button", name="Add share link").or_(
            page.get_by_role("button", name="Freigabelink hinzufügen")
        )
        add_btn.first.click()
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT_DIR / "ha-create-link.png"))
        print("Saved", OUT_DIR / "ha-create-link.png")

        # If no link subentry exists yet, create one cleanly via doorshare/create
        has_link = page.locator('a[href*="/config/devices/device/"]').count() > 0
        if not has_link:
            _close_dialog(page)
            page.evaluate("""async () => {
                const ha = document.querySelector("home-assistant");
                await ha.hass.callWS({
                    type: "doorshare/create",
                    label: "Sarah",
                    doors: ["button.building_entrance", "lock.flat_door"],
                    duration: "1h",
                    pin_required: true,
                    note: "Push firmly when it buzzes — 3rd floor left",
                });
            }""")
            page.wait_for_timeout(1500)
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(1000)
        else:
            _close_dialog(page)

        reconf_btn = (
            page.get_by_role("button", name="Show QR / manage link")
            .or_(page.get_by_role("button", name="QR-Code / Link verwalten"))
            .or_(config_btns.nth(1))
        )
        reconf_btn.first.click()
        page.wait_for_timeout(700)
        page.get_by_role("button", name="Submit").or_(
            page.get_by_role("button", name="Absenden")
        ).first.click()
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT_DIR / "ha-qr-code.png"))
        print("Saved", OUT_DIR / "ha-qr-code.png")
        _close_dialog(page)

        # 3. Integration overview with native link subentry & "+ Add share link"
        page.screenshot(path=str(OUT_DIR / "ha-manage-links.png"))
        print("Saved", OUT_DIR / "ha-manage-links.png")

        # 4. Navigate directly to the first DoorShare link device page
        href = page.locator('a[href*="/config/devices/device/"]').first.get_attribute(
            "href"
        )
        if not href:
            raise RuntimeError("No active DoorShare link device found in HA")
        page.goto(f"{HA_URL}{href}", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT_DIR / "ha-device.png"))
        print("Saved", OUT_DIR / "ha-device.png")

        # 5. Dashboard card screenshot (mounted cleanly with real HA theme & hass)
        page.goto(f"{HA_URL}/lovelace/0", wait_until="networkidle")
        page.wait_for_timeout(1200)
        page.evaluate("""async () => {
            const ha = document.querySelector("home-assistant");
            const wrap = document.createElement("div");
            wrap.id = "doorshare-shot-wrap";
            wrap.style.cssText =
                "position:fixed;inset:0;z-index:9999;background:#111111;" +
                "display:flex;align-items:center;justify-content:center;padding:24px;";
            const card = document.createElement("doorshare-card");
            card.style.cssText = "width:460px;max-width:100%;height:auto;";
            card.setConfig({
                title: "DoorShare",
                doors: ["button.building_entrance", "lock.flat_door"],
                display: "both",
                show_all_links: true,
            });
            card.hass = ha.hass;
            wrap.appendChild(card);
            document.body.appendChild(wrap);
            await new Promise(r => setTimeout(r, 700));
        }""")
        card_box = page.locator("#doorshare-shot-wrap doorshare-card")
        assert page.locator("doorshare-card #openCreateBtn").is_visible(), (
            "Create button missing"
        )
        assert page.locator("doorshare-card [data-open-key]").count() >= 1, (
            "Expected at least one key tile"
        )
        card_box.screenshot(path=str(OUT_DIR / "ha-card.png"))
        print("Saved", OUT_DIR / "ha-card.png")

        # 5a-modal. Story: Open Key Details modal, expand QR, verify close + reopen & HTTP copy
        page.locator("doorshare-card [data-open-key]").first.click()
        qr_btn = page.locator("doorshare-card #toggleQrBtn")
        qr_btn.wait_for(state="visible", timeout=5000)
        qr_btn.click()
        page.locator("doorshare-card .qr-reveal img").wait_for(
            state="visible", timeout=5000
        )
        page.screenshot(path=str(OUT_DIR / "ha-card-modal.png"))
        print("Saved", OUT_DIR / "ha-card-modal.png")

        # Close and verify modal opens cleanly a second time via Share button
        page.keyboard.press("Escape")
        page.locator("doorshare-card #modal").wait_for(state="detached", timeout=5000)
        page.locator("doorshare-card [data-share]").first.click()
        page.locator("doorshare-card #dialogBody").wait_for(
            state="visible", timeout=5000
        )
        copy_btn = page.locator("doorshare-card #copyLinkBtn")
        if copy_btn.count() > 0:
            copy_btn.click()
            page.wait_for_timeout(200)
            copied_ok = (
                "Copied" in (copy_btn.text_content() or "")
                or page.locator("doorshare-card #fallbackUrlInput").count() > 0
            )
            assert copied_ok, (
                "HTTP copy fallback did not confirm copy or show URL input"
            )
        page.keyboard.press("Escape")
        page.locator("doorshare-card #modal").wait_for(state="detached", timeout=5000)

        # 5b. Story: Compact Courier / Quick-Share Card (create_only, no PIN/note/close btn)
        page.evaluate("""async () => {
            const card = document.querySelector("#doorshare-shot-wrap doorshare-card");
            card.setConfig({
                title: "Quick Building Access",
                doors: ["button.building_entrance"],
                display: "create_only",
                default_duration: "15m",
                show_note: false,
                show_pin: false,
            });
            await new Promise(r => setTimeout(r, 300));
        }""")
        assert page.locator("doorshare-card .key-tile").count() == 0, (
            "create_only must hide key list"
        )
        card_box.screenshot(path=str(OUT_DIR / "ha-card-courier.png"))
        print("Saved", OUT_DIR / "ha-card-courier.png")
        page.locator("doorshare-card #cardHeader").click()
        page.locator("doorshare-card #createSubmitBtn").wait_for(
            state="visible", timeout=5000
        )
        assert page.locator("doorshare-card #closeModalBtn").count() == 0, (
            "Redundant close button should be removed"
        )
        assert page.locator("doorshare-card #pinRequired").count() == 0, (
            "PIN toggle should be hidden"
        )
        page.keyboard.press("Escape")
        page.locator("doorshare-card #modal").wait_for(state="detached", timeout=5000)

        # 5c. Story: Housemate / Shared Tablet Card (allow_revoke=false, default_pin_required=true)
        page.evaluate("""async () => {
            const card = document.querySelector("#doorshare-shot-wrap doorshare-card");
            card.setConfig({
                title: "Guest Keys",
                doors: ["button.building_entrance", "lock.flat_door"],
                display: "both",
                default_duration: "today",
                default_pin_required: true,
                allow_revoke: false,
                show_all_links: true,
            });
            await new Promise(r => setTimeout(r, 300));
        }""")
        card_box.screenshot(path=str(OUT_DIR / "ha-card-housemate.png"))
        print("Saved", OUT_DIR / "ha-card-housemate.png")
        page.locator("doorshare-card [data-open-key]").first.click()
        page.locator("doorshare-card #dialogBody").wait_for(
            state="visible", timeout=5000
        )
        assert page.locator("doorshare-card [data-revoke]").count() == 0, (
            "Delete should be hidden when allow_revoke=false"
        )
        page.keyboard.press("Escape")
        page.locator("doorshare-card #modal").wait_for(state="detached", timeout=5000)
        print("All Dashboard Card user story assertions passed!")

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
    capture_messenger_preview()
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
