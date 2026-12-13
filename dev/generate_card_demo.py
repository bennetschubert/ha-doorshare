"""Generate a smooth demo MP4 + GIF for the DoorShare Dashboard Card.

Shows the card embedded directly on a real Home Assistant dashboard with
step-by-step captions rendered cleanly in the top layer.

Usage (requires running local HA dev server + HA_DEV_USER / HA_DEV_PASSWORD):
    .venv/bin/python dev/generate_card_demo.py

Outputs:
    docs/media/card-demo.gif  (palette-optimized, ~12 fps, for README.md)
    docs/media/card-demo.mp4  (H.264, 30 fps)
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_GIF = ROOT / "docs" / "media" / "card-demo.gif"
OUT_MP4 = ROOT / "docs" / "media" / "card-demo.mp4"
HA_URL = os.environ.get("HA_SCREENSHOT_URL", "http://localhost:8123").rstrip("/")
WIDTH = 1080
HEIGHT = 760


def _load_dotenv() -> None:
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _encode_outputs(webm_path: Path, trim_start: float) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError(
            "ffmpeg is required on PATH to encode card-demo.mp4 and card-demo.gif"
        )
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    ss_args = ["-ss", f"{trim_start:.2f}"] if trim_start > 0.05 else []

    subprocess.run(  # noqa: S603
        [
            ffmpeg,
            "-y",
            *ss_args,
            "-i",
            str(webm_path),
            "-vf",
            f"fps=30,scale={WIDTH}:{HEIGHT}:flags=lanczos",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(OUT_MP4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as pal:
        palette_path = Path(pal.name)
    try:
        vf_base = "fps=12,scale=800:-1:flags=lanczos"
        subprocess.run(  # noqa: S603
            [
                ffmpeg,
                "-y",
                *ss_args,
                "-i",
                str(webm_path),
                "-vf",
                f"{vf_base},palettegen=max_colors=128:stats_mode=diff",
                str(palette_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(  # noqa: S603
            [
                ffmpeg,
                "-y",
                *ss_args,
                "-i",
                str(webm_path),
                "-i",
                str(palette_path),
                "-lavfi",
                f"{vf_base} [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=4",
                str(OUT_GIF),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        palette_path.unlink(missing_ok=True)


def main() -> None:
    _load_dotenv()
    user = os.environ.get("HA_DEV_USER", "")
    pw = os.environ.get("HA_DEV_PASSWORD", "")
    if not user or not pw:
        print(
            "Error: HA_DEV_USER and HA_DEV_PASSWORD are required.",
            file=sys.stderr,
        )
        raise SystemExit(2)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        state_file = tmp_path / "ha_state.json"

        with sync_playwright() as p:
            browser = p.chromium.launch()

            # 1. Authenticate cleanly before recording starts
            auth_ctx = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT})
            auth_page = auth_ctx.new_page()
            auth_page.goto(f"{HA_URL}/lovelace/0", wait_until="networkidle")
            if "/auth/authorize" in auth_page.url:
                auth_page.fill('input[name="username"]', user)
                auth_page.fill('input[name="password"]', pw)
                auth_page.keyboard.press("Enter")
                auth_page.wait_for_url("**/lovelace/**", timeout=15000)
                auth_page.wait_for_load_state("networkidle")
            # Remove any leftover "Alex" demo link before recording
            auth_page.evaluate("""async () => {
                const ha = document.querySelector("home-assistant");
                const res = await ha.hass.callWS({ type: "doorshare/list" });
                for (const l of (res.links || [])) {
                    if (l.label === "Alex") {
                        await ha.hass.callWS({ type: "doorshare/revoke", link_id: l.id });
                    }
                }
            }""")
            auth_ctx.storage_state(path=str(state_file))
            auth_ctx.close()

            # 2. Record the real dashboard + modal workflow
            rec_ctx = browser.new_context(
                storage_state=str(state_file),
                viewport={"width": WIDTH, "height": HEIGHT},
                record_video_dir=tmpdir,
                record_video_size={"width": WIDTH, "height": HEIGHT},
                color_scheme="dark",
                locale="en-US",
            )
            t_rec_start = time.monotonic()
            page = rec_ctx.new_page()
            page.goto(f"{HA_URL}/lovelace/0", wait_until="networkidle")
            page.wait_for_timeout(900)

            # Mount doorshare-card directly inside the real Lovelace dashboard view
            # and create a top-layer popover caption bar for step descriptions.
            page.evaluate("""async () => {
                function findDeep(root, selector) {
                    const direct = root.querySelector && root.querySelector(selector);
                    if (direct) return direct;
                    const all = root.querySelectorAll ? root.querySelectorAll("*") : [];
                    for (const el of all) {
                        if (el.shadowRoot) {
                            const found = findDeep(el.shadowRoot, selector);
                            if (found) return found;
                        }
                    }
                    return null;
                }

                const ha = document.querySelector("home-assistant");
                let view = null;
                for (let i = 0; i < 20; i++) {
                    view = findDeep(document, "hui-view");
                    if (view) break;
                    await new Promise(r => setTimeout(r, 150));
                }

                const card = document.createElement("doorshare-card");
                card.style.height = "auto";
                card.setConfig({
                    title: "DoorShare",
                    doors: ["button.building_entrance", "lock.flat_door"],
                    display: "both",
                    show_all_links: true,
                });
                card.hass = ha.hass;

                // Insert directly into the dashboard's card container if present
                const innerView = view && view.firstElementChild;
                const sr = innerView && innerView.shadowRoot;
                const col = sr && (sr.querySelector(".column") || sr.querySelector(".container"));
                if (col) {
                    col.prepend(card);
                } else if (view) {
                    const sectionCards = findDeep(view, ".cards");
                    if (sectionCards) {
                        sectionCards.prepend(card);
                    } else {
                        card.style.cssText = "display:block;max-width:460px;margin:16px auto;";
                        view.prepend(card);
                    }
                } else {
                    card.style.cssText = "position:fixed;top:80px;left:50%;transform:translateX(-50%);width:460px;z-index:10;";
                    document.body.appendChild(card);
                }

                // Top-layer step caption pill (stays visible even above <ha-dialog>)
                const style = document.createElement("style");
                style.textContent = `
                    #ds-demo-caption {
                        position: fixed;
                        inset: auto auto 20px 50%;
                        transform: translateX(-50%);
                        margin: 0;
                        padding: 10px 18px;
                        border-radius: 999px;
                        border: 1px solid rgba(255,255,255,0.18);
                        background: rgba(20, 24, 30, 0.92);
                        color: #f3f4f6;
                        font-family: Roboto, system-ui, sans-serif;
                        font-size: 14px;
                        line-height: 1.3;
                        box-shadow: 0 8px 28px rgba(0,0,0,0.45);
                        pointer-events: none;
                        display: flex;
                        align-items: center;
                        gap: 10px;
                        white-space: nowrap;
                    }
                    #ds-demo-caption .step-badge {
                        background: #03a9f4;
                        color: #fff;
                        font-weight: 600;
                        font-size: 12px;
                        padding: 2px 9px;
                        border-radius: 999px;
                    }
                `;
                document.head.appendChild(style);

                const cap = document.createElement("div");
                cap.id = "ds-demo-caption";
                cap.setAttribute("popover", "manual");
                cap.innerHTML = '<span class="step-badge">1 / 4</span><span class="step-text">Compact Keyring card right on your Home Assistant dashboard</span>';
                document.body.appendChild(cap);
                cap.showPopover();

                window._setDemoStep = (num, text) => {
                    cap.querySelector(".step-badge").textContent = `${num} / 4`;
                    cap.querySelector(".step-text").textContent = text;
                    // Re-promote to top of top-layer if a modal just opened
                    try { cap.hidePopover(); cap.showPopover(); } catch (_) {}
                };

                await new Promise(r => setTimeout(r, 700));
            }""")

            # Trim everything before the dashboard & card are fully settled
            trim_start = time.monotonic() - t_rec_start
            page.wait_for_timeout(1800)

            # Step 2: Open "+ Hand out key" modal and fill details
            page.evaluate(
                "window._setDemoStep(2, 'Tap \"+ Hand out key\" to set doors, duration & PIN')"
            )
            page.locator("doorshare-card #openCreateBtn").click()
            page.evaluate(
                "window._setDemoStep(2, 'Tap \"+ Hand out key\" to set doors, duration & PIN')"
            )
            page.wait_for_timeout(900)

            page.locator("doorshare-card #duration").select_option("1h")
            page.wait_for_timeout(350)
            label_input = page.locator("doorshare-card #label")
            label_input.click()
            label_input.type("Alex", delay=85)
            page.wait_for_timeout(350)

            page.locator("doorshare-card #pinRequired").click()
            page.wait_for_timeout(400)
            pin_input = page.locator("doorshare-card #pin")
            pin_input.click()
            pin_input.type("1234", delay=85)
            page.wait_for_timeout(700)

            # Step 3: Submit -> Key Details modal + expand QR code
            page.locator("doorshare-card #createSubmitBtn").click()
            page.wait_for_timeout(900)
            page.evaluate(
                "window._setDemoStep(3, 'Instant Key Details — Share, Copy Link, or show QR code')"
            )
            page.wait_for_timeout(700)

            page.locator("doorshare-card #toggleQrBtn").click()
            page.evaluate(
                "window._setDemoStep(3, 'Instant Key Details — Share, Copy Link, or show QR code')"
            )
            page.wait_for_timeout(2000)

            # Step 4: Close modal -> back to dashboard keyring with new key
            page.keyboard.press("Escape")
            page.wait_for_timeout(400)
            page.evaluate(
                "window._setDemoStep(4, 'Key added to your Keyring — tap anytime to manage or share')"
            )
            page.wait_for_timeout(1800)

            video = page.video
            assert video is not None
            rec_ctx.close()
            webm_path = Path(video.path())

            # Clean up the temporary "Alex" link after recording
            cleanup_ctx = browser.new_context(
                storage_state=str(state_file),
                viewport={"width": WIDTH, "height": HEIGHT},
            )
            cleanup_page = cleanup_ctx.new_page()
            cleanup_page.goto(f"{HA_URL}/lovelace/0", wait_until="networkidle")
            cleanup_page.evaluate("""async () => {
                const ha = document.querySelector("home-assistant");
                const res = await ha.hass.callWS({ type: "doorshare/list" });
                for (const l of (res.links || [])) {
                    if (l.label === "Alex") {
                        await ha.hass.callWS({ type: "doorshare/revoke", link_id: l.id });
                    }
                }
            }""")
            cleanup_ctx.close()
            browser.close()

        _encode_outputs(webm_path, trim_start)

    print(f"Saved {OUT_GIF} ({OUT_GIF.stat().st_size // 1024} KB)")
    print(f"Saved {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
