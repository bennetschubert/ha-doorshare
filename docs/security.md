# Security

## Choosing a PIN Mode

Every link supports three PIN modes. Because a link without a strong PIN acts like a physical spare key, **we recommend always using a predefined PIN** for anything beyond a brief one-off visit:

- **Predefined PIN *(Recommended)***: Set an initial 4–6 digit PIN when creating the link (and ideally share the PIN over a separate channel). Nobody can claim the link before your guest, and forwarded links are blocked by the PIN.
- **No PIN *(Short-term links only)*:** Anyone who has the URL—including via forwarded messages, chat backups, screenshots, or browser history—can unlock the door immediately with no second factor. Only leave PIN disabled for **very short-term links** (such as a 15-minute delivery window).
- **Guest-chosen PIN *(Leave PIN empty)*:** Whoever opens the link **first** chooses the PIN and receives a trusted device cookie. If the link is intercepted or opened by someone else before your intended guest, that person can set their own PIN and lock your guest out.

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

## Reverse Proxy Setup

If Home Assistant runs behind Nginx, Caddy, Traefik, or Cloudflare, ensure `http` trusts your proxy so DoorShare's rate limiter sees real guest IPs:

```yaml
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 172.30.33.0/24  # Replace with your proxy / Docker subnet
```
