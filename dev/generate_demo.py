"""Generate a studio-quality sequential demo GIF and MP4 for DoorShare.

Usage:
    .venv/bin/python dev/generate_demo.py

Outputs:
    docs/media/demo.gif  (palette-optimized, ~15 fps, for README.md)
    docs/media/demo.mp4  (H.264, 30 fps, for Reddit / Discord / social posts)

Requires Playwright (Chromium) and ffmpeg. Uses the real guest.html UI and the
existing documentation screenshots in docs/screenshots/ (completely offline).
"""

from __future__ import annotations

from base64 import b64encode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
GUEST_HTML = ROOT / "custom_components" / "doorshare" / "www" / "guest.html"
PREVIEW_PNG = ROOT / "custom_components" / "doorshare" / "www" / "preview.png"
LOGO_SVG = ROOT / "assets" / "logo.svg"
SHOTS_DIR = ROOT / "docs" / "screenshots"
OUT_GIF = ROOT / "docs" / "media" / "demo.gif"
OUT_MP4 = ROOT / "docs" / "media" / "demo.mp4"

WIDTH = 960
HEIGHT = 600


def _b64(path: Path) -> str:
    return b64encode(path.read_bytes()).decode("ascii")


def _build_stage_html(guest_url: str) -> str:
    create_b64 = _b64(SHOTS_DIR / "ha-create-link.png")
    qr_b64 = _b64(SHOTS_DIR / "ha-qr-code.png")
    device_b64 = _b64(SHOTS_DIR / "ha-device.png")
    preview_b64 = _b64(PREVIEW_PNG)
    logo_b64 = _b64(LOGO_SVG)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {WIDTH}px;
    height: {HEIGHT}px;
    overflow: hidden;
    background: radial-gradient(circle at 50% 0%, #16233d 0%, #0b0f17 70%);
    color: #f3f4f6;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    -webkit-font-smoothing: antialiased;
  }}

  .topbar {{
    position: absolute;
    top: 20px;
    left: 28px;
    right: 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 20;
  }}

  .brand {{
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #f9fafb;
  }}
  .brand img {{
    width: 18px;
    height: 25px;
  }}

  .steps {{
    display: flex;
    gap: 8px;
  }}
  .step {{
    padding: 6px 13px;
    border-radius: 999px;
    font-size: 12.5px;
    font-weight: 600;
    color: #9ca3af;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    transition: all 0.35s ease;
  }}
  .step.active {{
    color: #ffffff;
    background: #1749d8;
    border-color: #3b6ff2;
    box-shadow: 0 0 18px rgba(23, 73, 216, 0.55);
  }}
  .step.done {{
    color: #d1fae5;
    background: rgba(16, 185, 129, 0.16);
    border-color: rgba(16, 185, 129, 0.35);
  }}

  .stage {{
    position: absolute;
    inset: 66px 28px 24px 28px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .scene {{
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    opacity: 0;
    transform: translateY(10px) scale(0.985);
    transition: opacity 0.45s ease, transform 0.45s ease;
    pointer-events: none;
  }}
  .scene.visible {{
    opacity: 1;
    transform: translateY(0) scale(1);
    pointer-events: auto;
  }}

  .caption {{
    margin-bottom: 14px;
    font-size: 15px;
    font-weight: 500;
    color: #cbd5e1;
    letter-spacing: -0.01em;
    text-align: center;
  }}
  .caption strong {{
    color: #ffffff;
    font-weight: 600;
  }}

  /* Desktop HA window frame */
  .ha-frame {{
    position: relative;
    border-radius: 14px;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
    background: #111111;
    max-height: 455px;
    display: flex;
  }}
  .ha-frame img {{
    display: block;
    max-height: 455px;
    max-width: 860px;
    width: auto;
    height: auto;
  }}

  /* Phone mockup */
  .phone {{
    position: relative;
    width: 266px;
    height: 468px;
    border-radius: 34px;
    padding: 9px;
    background: linear-gradient(145deg, #2b3242, #151922);
    box-shadow:
      0 26px 65px rgba(0, 0, 0, 0.65),
      inset 0 0 0 1px rgba(255, 255, 255, 0.14);
  }}
  .phone-screen {{
    position: relative;
    width: 100%;
    height: 100%;
    border-radius: 26px;
    overflow: hidden;
    background: #0b141a;
  }}
  .phone-notch {{
    position: absolute;
    top: 8px;
    left: 50%;
    transform: translateX(-50%);
    width: 72px;
    height: 18px;
    border-radius: 999px;
    background: #000000;
    z-index: 15;
  }}

  /* Phone screens (WhatsApp + live guest.html iframe) */
  .phone-view {{
    position: absolute;
    inset: 0;
    transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.4s ease;
  }}
  .chat-view {{
    background: #0b141a;
    display: flex;
    flex-direction: column;
    transform: translateX(0);
  }}
  .chat-view.slide-out {{
    transform: translateX(-35%);
    opacity: 0;
  }}
  .chat-header {{
    padding: 34px 14px 10px;
    background: #1f2c34;
    display: flex;
    align-items: center;
    gap: 9px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  }}
  .avatar {{
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: #1749d8;
    color: #fff;
    font-size: 12px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .chat-name {{
    font-size: 13px;
    font-weight: 600;
    color: #e9edef;
  }}
  .chat-sub {{
    font-size: 10px;
    color: #8696a0;
  }}
  .chat-body {{
    flex: 1;
    padding: 16px 10px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    gap: 10px;
  }}
  .incoming {{
    align-self: flex-start;
    background: #1f2c34;
    color: #e9edef;
    padding: 7px 10px;
    border-radius: 4px 12px 12px 12px;
    font-size: 11.5px;
    max-width: 82%;
    line-height: 1.35;
  }}
  .bubble {{
    align-self: flex-end;
    width: 92%;
    background: #005c4b;
    border-radius: 12px 4px 12px 12px;
    padding: 5px;
    color: #e9edef;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
    opacity: 0;
    transform: translateY(14px) scale(0.96);
    transition: all 0.4s cubic-bezier(0.22, 1, 0.36, 1);
  }}
  .bubble.pop {{
    opacity: 1;
    transform: translateY(0) scale(1);
  }}
  .card {{
    background: rgba(0, 0, 0, 0.24);
    border-radius: 8px;
    overflow: hidden;
    margin-bottom: 6px;
  }}
  .card img {{
    width: 100%;
    display: block;
  }}
  .meta {{
    padding: 7px 8px 8px;
  }}
  .meta-title {{
    font-size: 11.5px;
    font-weight: 600;
    color: #e9edef;
    margin-bottom: 2px;
  }}
  .meta-desc {{
    font-size: 10px;
    color: #aebac1;
    line-height: 1.3;
    margin-bottom: 3px;
  }}
  .meta-host {{
    font-size: 9.5px;
    color: #8696a0;
  }}
  .msg {{
    padding: 2px 5px 3px;
    font-size: 11px;
    line-height: 1.35;
  }}
  .url {{
    color: #53bdeb;
    text-decoration: underline;
    word-break: break-all;
  }}
  .time {{
    text-align: right;
    font-size: 9px;
    color: rgba(233, 237, 239, 0.65);
    margin-top: 2px;
  }}

  .guest-view {{
    background: #0f1115;
    transform: translateX(100%);
  }}
  .guest-view.slide-in {{
    transform: translateX(0);
  }}
  .guest-view iframe {{
    width: 390px;
    height: 706px;
    border: none;
    transform: scale(0.636);
    transform-origin: top left;
    display: block;
  }}

  /* Tap ripple effect */
  .ripple {{
    position: fixed;
    width: 44px;
    height: 44px;
    margin: -22px 0 0 -22px;
    border-radius: 50%;
    border: 3px solid rgba(255, 255, 255, 0.92);
    background: rgba(59, 130, 246, 0.35);
    pointer-events: none;
    z-index: 100;
    animation: tap 0.55s ease-out forwards;
  }}
  @keyframes tap {{
    0% {{ transform: scale(0.45); opacity: 1; }}
    100% {{ transform: scale(1.65); opacity: 0; }}
  }}
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <img src="data:image/svg+xml;base64,{logo_b64}" alt="">
      <span>DoorShare</span>
    </div>
    <div class="steps">
      <div class="step active" id="pill-1">1. Create</div>
      <div class="step" id="pill-2">2. Share</div>
      <div class="step" id="pill-3">3. Unlock</div>
      <div class="step" id="pill-4">4. Control</div>
    </div>
  </div>

  <div class="stage">
    <!-- Scene 1a: Create link -->
    <div class="scene visible" id="scene-create">
      <div class="caption">Pick <strong>doors</strong>, <strong>duration</strong>, and optional <strong>PIN</strong> in Home Assistant</div>
      <div class="ha-frame">
        <img src="data:image/png;base64,{create_b64}" alt="Create link">
      </div>
    </div>

    <!-- Scene 1b: QR & Link ready -->
    <div class="scene" id="scene-qr">
      <div class="caption">Instant <strong>shareable link</strong> &amp; scannable <strong>QR code</strong></div>
      <div class="ha-frame">
        <img src="data:image/png;base64,{qr_b64}" alt="QR code">
      </div>
    </div>

    <!-- Scene 2 & 3: Phone (Messenger -> Live Guest Page) -->
    <div class="scene" id="scene-phone">
      <div class="caption" id="phone-caption">Send via <strong>WhatsApp / iMessage / Signal</strong> — privacy-safe preview</div>
      <div class="phone">
        <div class="phone-screen">
          <div class="phone-notch"></div>
          <div class="phone-view chat-view" id="chat-view">
            <div class="chat-header">
              <div class="avatar">S</div>
              <div>
                <div class="chat-name">Sarah</div>
                <div class="chat-sub">online</div>
              </div>
            </div>
            <div class="chat-body">
              <div class="incoming">Hey! Almost at your building!</div>
              <div class="bubble" id="msg-bubble">
                <div class="card" id="preview-card">
                  <img src="data:image/png;base64,{preview_b64}" alt="">
                  <div class="meta">
                    <div class="meta-title">DoorShare — Open Door</div>
                    <div class="meta-desc">Tap to open the shared door. No app or login required.</div>
                    <div class="meta-host">home.ui.nabu.casa</div>
                  </div>
                </div>
                <div class="msg">
                  Here's your key:<br>
                  <span class="url">https://home.ui.nabu.casa/doorshare#k9X4…</span>
                  <div class="time">18:19 ✓✓</div>
                </div>
              </div>
            </div>
          </div>

          <div class="phone-view guest-view" id="guest-view">
            <iframe id="guest-iframe" src="{guest_url}"></iframe>
          </div>
        </div>
      </div>
    </div>

    <!-- Scene 4: HA Device Control -->
    <div class="scene" id="scene-device">
      <div class="caption">Track <strong>uses &amp; activity</strong>, pause, or revoke from its native <strong>HA device</strong></div>
      <div class="ha-frame">
        <img src="data:image/png;base64,{device_b64}" alt="HA device page">
      </div>
    </div>
  </div>

  <script>
    window.demo = {{
      setStep(n) {{
        for (let i = 1; i <= 4; i++) {{
          const el = document.getElementById("pill-" + i);
          el.classList.remove("active", "done");
          if (i < n) el.classList.add("done");
          if (i === n) el.classList.add("active");
        }}
      }},
      showScene(id) {{
        document.querySelectorAll(".scene").forEach(s => s.classList.remove("visible"));
        document.getElementById(id).classList.add("visible");
      }},
      ripple(x, y) {{
        const r = document.createElement("div");
        r.className = "ripple";
        r.style.left = x + "px";
        r.style.top = y + "px";
        document.body.appendChild(r);
        setTimeout(() => r.remove(), 600);
      }},
      popMessage() {{
        document.getElementById("msg-bubble").classList.add("pop");
      }},
      openGuest() {{
        document.getElementById("chat-view").classList.add("slide-out");
        document.getElementById("guest-view").classList.add("slide-in");
        document.getElementById("phone-caption").innerHTML =
          "Guest opens link — <strong>no app, no HA login</strong>, 1-tap unlock";
      }},
    }};
  </script>
</body>
</html>"""


def _start_demo_server() -> tuple[ThreadingHTTPServer, str, str]:
    guest_bytes = GUEST_HTML.read_bytes()
    doors_payload = json.dumps(
        {
            "ok": True,
            "status": "ok",
            "label": "Sarah",
            "pin_required": False,
            "note": "Push firmly when it buzzes — 3rd floor left",
            "valid_until": "2026-12-13T22:59:00+00:00",
            "doors": [
                {"entity_id": "switch.building_entrance", "name": "Building Entrance"},
                {"entity_id": "lock.flat_door", "name": "Flat Door"},
            ],
        }
    ).encode("utf-8")
    stage_holder: dict[str, bytes] = {"html": b""}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path.startswith("/doorshare"):
                body = guest_bytes
            else:
                body = stage_holder["html"]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            data: dict[str, Any] = json.loads(raw.decode("utf-8"))
            if data.get("action") == "open":
                resp = json.dumps({"ok": True, "status": "ok"}).encode("utf-8")
            else:
                resp = doors_payload
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(resp)

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    guest_url = f"{base}/doorshare#demo-token"
    stage_holder["html"] = _build_stage_html(guest_url).encode("utf-8")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"{base}/stage", guest_url


def _encode_outputs(webm_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("ffmpeg is required on PATH to encode demo.mp4 and demo.gif")
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    # 1. Crisp 30fps H.264 MP4 for Reddit / Discord / social posts
    subprocess.run(  # noqa: S603
        [
            ffmpeg,
            "-y",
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

    # 2. High-quality 2-pass palette GIF (760px wide, 12 fps) for README.md
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as pal:
        palette_path = Path(pal.name)
    try:
        vf_base = "fps=12,scale=760:-1:flags=lanczos"
        subprocess.run(  # noqa: S603
            [
                ffmpeg,
                "-y",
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
    server, stage_url, _ = _start_demo_server()
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                ctx = browser.new_context(
                    viewport={"width": WIDTH, "height": HEIGHT},
                    color_scheme="dark",
                    locale="en-US",
                    record_video_dir=tmpdir,
                    record_video_size={"width": WIDTH, "height": HEIGHT},
                )
                page = ctx.new_page()
                page.goto(stage_url, wait_until="networkidle")
                # Wait for guest iframe to finish initial status fetch before recording story
                guest_frame = page.frame_locator("#guest-iframe")
                guest_frame.locator("#doorList button").first.wait_for()

                # Beat 1a: Create link in HA (1.9s)
                page.wait_for_timeout(1900)

                # Beat 1b: QR code & link ready (2.1s)
                page.evaluate("window.demo.showScene('scene-qr')")
                page.wait_for_timeout(2100)

                # Beat 2: Messenger preview in phone (2.6s)
                page.evaluate("window.demo.setStep(2)")
                page.evaluate("window.demo.showScene('scene-phone')")
                page.wait_for_timeout(550)
                page.evaluate("window.demo.popMessage()")
                page.wait_for_timeout(1500)

                # Tap ripple on preview card
                card_box = page.locator("#preview-card").bounding_box()
                if card_box:
                    page.evaluate(
                        "([x, y]) => window.demo.ripple(x, y)",
                        [
                            card_box["x"] + card_box["width"] / 2,
                            card_box["y"] + card_box["height"] / 2,
                        ],
                    )
                page.wait_for_timeout(450)

                # Beat 3: Live guest.html slides in & guest taps both doors (4.2s)
                page.evaluate("window.demo.setStep(3)")
                page.evaluate("window.demo.openGuest()")
                page.wait_for_timeout(1000)

                # Tap Building Entrance
                btn1 = guest_frame.locator("#doorList button").nth(0)
                box1 = btn1.bounding_box()
                if box1:
                    page.evaluate(
                        "([x, y]) => window.demo.ripple(x, y)",
                        [box1["x"] + box1["width"] / 2, box1["y"] + box1["height"] / 2],
                    )
                btn1.click()
                page.wait_for_timeout(1350)

                # Tap Flat Door
                btn2 = guest_frame.locator("#doorList button").nth(1)
                box2 = btn2.bounding_box()
                if box2:
                    page.evaluate(
                        "([x, y]) => window.demo.ripple(x, y)",
                        [box2["x"] + box2["width"] / 2, box2["y"] + box2["height"] / 2],
                    )
                btn2.click()
                page.wait_for_timeout(1650)

                # Beat 4: Native HA device page (2.4s)
                page.evaluate("window.demo.setStep(4)")
                page.evaluate("window.demo.showScene('scene-device')")
                page.wait_for_timeout(2400)

                video = page.video
                ctx.close()
                browser.close()
                assert video is not None
                webm_path = Path(video.path())
                _encode_outputs(webm_path)
    finally:
        server.shutdown()

    gif_kb = OUT_GIF.stat().st_size / 1024
    mp4_kb = OUT_MP4.stat().st_size / 1024
    print(f"Saved {OUT_GIF} ({gif_kb:.0f} KB)")
    print(f"Saved {OUT_MP4} ({mp4_kb:.0f} KB)")


if __name__ == "__main__":
    main()
