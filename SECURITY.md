# Security Policy

DoorShare grants physical door access over the web without requiring guests to log in to Home Assistant. Security is therefore a first-class design constraint.

## Supported Versions

Only the latest minor release of DoorShare receives security fixes.

| Version | Supported |
| ------- | --------- |
| `0.6.x` | Yes       |
| `< 0.6` | No        |

## Security Model

DoorShare exposes two unauthenticated HTTP endpoints on your Home Assistant instance (`GET /doorshare` and `POST /api/doorshare`, plus the static Open Graph image `GET /doorshare/preview.png`) and applies defense-in-depth at every layer:

- **Tokens stay out of HTTP `GET` logs**: Link tokens are 192-bit random secrets placed in the URL fragment (`#<token>`). Browsers do not send fragments in `GET` requests or `Referer` headers; the guest page reads `#<token>` in JavaScript and sends it only inside the TLS-encrypted `POST /api/doorshare` body.
- **Strict per-door scoping**: Every unlock request is validated against the link's allowed door list *and* restricted strictly to supported door domains (`lock`, `button`, `cover`, `script`, `switch`). Guests cannot trigger arbitrary Home Assistant entities or services.
- **No secret leakage in HA state or diagnostics**: Raw link tokens, PIN hashes, and device cookie hashes are never exposed in Home Assistant entity state attributes, events, logs, or downloadable diagnostics (`diagnostics.py`).
- **PIN & trusted device cryptography**:
  - Optional 4–6 digit PINs are hashed with per-link salted `scrypt` (executed in Home Assistant's thread pool so the event loop is never blocked).
  - Trusted devices receive an `HttpOnly; SameSite=Strict` cookie (with `Secure` automatically set over HTTPS) storing a random token whose SHA-256 hash is kept server-side (capped at 10 devices per link).
  - All secret comparisons use constant-time `hmac.compare_digest`.
- **Brute-force & abuse protection**:
  - Per-link PIN lockout: 5 failed attempts lock a link for 15 minutes and fire `doorshare_pin_locked_out`.
  - Per-door unlock cooldown: 3-second cooldown per `(link, door)` prevents physical actuator/battery spam (`HTTP 429`).
  - Secondary per-IP rate limiting (sliding window, bounded memory) throttles repeated invalid tokens, wrong PINs, and disallowed door probes with `HTTP 429`.
- **Browser & transport hardening**:
  - Strict Content Security Policy with per-request cryptographic nonces (`default-src 'none'; script-src 'nonce-…'; style-src 'nonce-…'; frame-ancestors 'none'` — no `'unsafe-inline'`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.
  - `POST /api/doorshare` enforces same-origin requests (`Origin` / `Sec-Fetch-Site`), requires `Content-Type: application/json`, and caps request payloads at 4 KB.
- **Admin-only management**: Creating, revoking, or resetting links via `doorshare.*` services requires Home Assistant administrator privileges.
- **Privacy-safe link previews**: Open Graph tags and `/doorshare/preview.png` are generic and never expose guest labels, door names, or token validity.

### User Responsibilities

- **Use HTTPS** (e.g., Home Assistant Cloud / Nabu Casa, Cloudflare Tunnel, or a TLS reverse proxy).
- **Enable 2FA (MFA)** on all Home Assistant user accounts, since recipients will see your Home Assistant hostname.
- **Enable PIN protection** for long-lived or permanent links (such as neighbours or cleaners) so forwarded links cannot be abused.

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Instead, report it privately via **[GitHub Security Advisories](https://github.com/bennetschubert/ha-doorshare/security/advisories/new)**.

Please include:
- A description of the vulnerability and its potential impact.
- Steps to reproduce or a proof of concept.
- Your DoorShare and Home Assistant versions.

You can expect an acknowledgment within 72 hours and coordinated disclosure once a fix is released.
