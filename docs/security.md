# Security & Troubleshooting

## Security Architecture

Because the guest page (`/doorshare#<token>`) and API (`/api/doorshare`) are served directly by Home Assistant without HA login (`requires_auth = False`):

- **Use HTTPS + 2FA (MFA)**: Always expose Home Assistant over HTTPS (Nabu Casa, Cloudflare Tunnel, or a TLS reverse proxy) and enable 2FA on your Home Assistant user accounts (guests will see your HA hostname).
- **Reverse Proxy `trusted_proxies`**: If Home Assistant sits behind Nginx, Caddy, or Traefik, configure `http.use_x_forwarded_for: true` and `http.trusted_proxies` in Home Assistant so DoorShare's per-IP rate limiter (`20` failures / `300s`) tracks real client IPs instead of the proxy IP.
- **URL fragment tokens**: Tokens (`secrets.token_urlsafe(24)`) live in `#<token>` and are sent only inside the TLS-encrypted `POST` body, keeping them out of HTTP `GET` logs and `Referer` headers.
- **Cryptography & brute-force protection**: 192-bit random tokens, `scrypt` salted PIN hashes, SHA-256 device cookie hashes, constant-time comparisons, 5-attempt / 15-minute per-link PIN lockout, and secondary per-IP rate limiting.
- **Pre-set PINs when sharing remotely**: If you require a PIN and leave it empty, the first person who opens the link claims it. Pre-set an initial PIN when creating sensitive links.
- **Browser hardening**: `HttpOnly; SameSite=Strict` (+ `Secure` over HTTPS) cookies, `Sec-Fetch-Site` / `Origin` checks, strict per-request nonce CSP (`frame-ancestors 'none'`), and `Referrer-Policy: no-referrer`.
- **Non-admin dashboard access**: Disabled by default (`allow_non_admin = false`). When enabled, `non_admin_doors` acts as a fail-closed allowlist alongside Home Assistant's `control` entity permissions (all doors on a link must be authorized).

See [SECURITY.md](../SECURITY.md) for private vulnerability reporting instructions.

## Troubleshooting

- **Guest link shows "Connection Error" or doesn't load on mobile data**: Verify your Home Assistant instance is reachable remotely over HTTPS and that **Public base URL** (if set manually in *Configure → Integration settings*) matches that URL.
- **Guest sees "Link Unavailable"**: The link is either expired, disabled via its `Enabled` switch, or revoked. Check the link's **Activity / Logbook** or Home Assistant's global Logbook for `Blocked attempt on …`.
- **Recipient forgot their PIN**: On the **DoorShare** integration page, click **⚙️** on the link's subentry row and enable **Reset PIN** (they can choose a new PIN on next open).
- **Reporting a bug**: Go to **Settings → Devices & Services → DoorShare → ⋮ → Download diagnostics** to attach a secret-free diagnostics snapshot (tokens, PIN hashes, and cookies are never included).
