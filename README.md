# UA Passport Status Checker

Small helper around the Ukrainian MFA tracking endpoint. The service now sits behind Cloudflare bot protection which often denies requests from cloud or CI networks. Use a residential connection, provide your own browser cookies, or set up a proxy before running the checker.

## Quick start

```bash
./run                # uses the default demo session id 1392489
./run 1234567        # check a specific session id
./run --proxy http://user:pass@proxy.example:3128 7654321
./run --cookie cf_clearance=... --cookie __cf_bm=... 7654321
```

Environment alternatives:

- `UA_PASSPORT_PROXY` – proxy URL applied to both HTTP and HTTPS requests.
- `UA_PASSPORT_COOKIES` – semicolon-separated list such as `cf_clearance=...; __cf_bm=...`.

## Bypassing HTTP 403 blocks

1. Open https://passport.mfa.gov.ua in a regular browser on a residential network.
2. Copy the session cookies that start with `cf_clearance` or `__cf_bm` (Developer Tools → Application → Cookies).
3. Pass them to the script using `--cookie` (repeat per cookie) or `UA_PASSPORT_COOKIES`.
4. If you prefer, configure a proxy/VPN that egresses through a non-datacenter IP and provide it via `--proxy` or `UA_PASSPORT_PROXY`.

The checker will surface a dedicated hint when Cloudflare responds with HTTP 403 so you know to supply the extra context.
