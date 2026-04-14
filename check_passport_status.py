#!/usr/bin/env python3
"""Fetch and print Ukrainian passport session status."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, Optional, Tuple

import cloudscraper
from requests import HTTPError, RequestException

STATUS_ENDPOINT = "https://passport.mfa.gov.ua/Home/CurrentSessionStatus"
DEFAULT_SESSION_ID = "1392489"
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Referer": "https://passport.mfa.gov.ua/",
}
ENV_PROXY = "UA_PASSPORT_PROXY"
ENV_COOKIES = "UA_PASSPORT_COOKIES"


def _ensure_utf8_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except AttributeError:
        pass


def _format_timestamp(value: Optional[int]) -> str:
    if not value:
        return "unknown time"
    try:
        # API returns epoch milliseconds in UTC.
        dt = datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return "unknown time"
    return dt.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def _parse_cookie_string(raw: str) -> Tuple[str, str]:
    if "=" not in raw:
        raise ValueError(f"Cookie must look like name=value, got: {raw}")
    name, value = raw.split("=", 1)
    name = name.strip()
    value = value.strip()
    if not name:
        raise ValueError(f"Cookie name missing in: {raw}")
    if not value:
        raise ValueError(f"Cookie value missing in: {raw}")
    return name, value


def _build_scraper(proxy: Optional[str], cookies: Dict[str, str]) -> cloudscraper.CloudScraper:
    scraper = cloudscraper.create_scraper()
    scraper.headers.update(DEFAULT_HEADERS)
    if proxy:
        scraper.proxies.update({"http": proxy, "https": proxy})
    if cookies:
        for name, value in cookies.items():
            scraper.cookies.set(name, value)
    return scraper


def fetch_status(session_id: str, scraper: Optional[cloudscraper.CloudScraper] = None) -> Tuple[str, Optional[int], Dict[str, Any]]:
    if scraper is None:
        scraper = _build_scraper(proxy=None, cookies={})
    response = scraper.get(STATUS_ENDPOINT, params={"sessionId": session_id}, timeout=15)
    response.raise_for_status()
    payload: Dict[str, Any] = response.json()

    history: Iterable[Dict[str, Any]] = payload.get("StatusInfo") or []
    latest_entry: Optional[Dict[str, Any]] = None
    for entry in history:
        ts = entry.get("StatusDateUF")
        if latest_entry is None or (isinstance(ts, (int, float)) and ts > latest_entry.get("StatusDateUF", 0)):
            latest_entry = entry

    if latest_entry and latest_entry.get("StatusName"):
        return str(latest_entry["StatusName"]), latest_entry.get("StatusDateUF"), payload

    fallback = payload.get("CurrentStatus")
    if fallback:
        return str(fallback), None, payload

    raise ValueError("No status information returned for session ID {}".format(session_id))


def main() -> int:
    _ensure_utf8_stdout()

    parser = argparse.ArgumentParser(description="Check Ukrainian passport processing status by session ID.")
    parser.add_argument("session_id", nargs="?", default=DEFAULT_SESSION_ID, help="Numeric session identifier from the MFA receipt")
    parser.add_argument(
        "--proxy",
        help=(
            "HTTP(S) proxy to use when fetching the status. Can also be provided via "
            f"{ENV_PROXY}."
        ),
    )
    parser.add_argument(
        "--cookie",
        action="append",
        default=[],
        help=(
            "Additional cookie to send, formatted as name=value. "
            "Repeat the flag for multiple cookies. Accepts defaults from "
            f"{ENV_COOKIES} (semicolon separated)."
        ),
    )
    args = parser.parse_args()

    session_id = args.session_id.strip()
    if not session_id.isdigit():
        parser.error("Session ID must be numeric.")

    proxy = args.proxy or os.environ.get(ENV_PROXY)
    cookies: Dict[str, str] = {}

    env_cookie_string = os.environ.get(ENV_COOKIES)
    if env_cookie_string:
        for chunk in env_cookie_string.split(";"):
            stripped = chunk.strip()
            if stripped:
                try:
                    name, value = _parse_cookie_string(stripped)
                except ValueError as exc:
                    parser.error(str(exc))
                cookies[name] = value

    for raw_cookie in args.cookie:
        try:
            name, value = _parse_cookie_string(raw_cookie.strip())
        except ValueError as exc:
            parser.error(str(exc))
        cookies[name] = value

    scraper = _build_scraper(proxy=proxy, cookies=cookies)

    try:
        status_text, timestamp_ms, payload = fetch_status(session_id, scraper=scraper)
    except HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 403:
            print(
                "Access was denied by passport.mfa.gov.ua (HTTP 403). "
                "Cloudflare often blocks datacenter IPs; try rerunning with a "
                "residential proxy via --proxy or supply your browser cookies "
                "with --cookie / UA_PASSPORT_COOKIES.",
                file=sys.stderr,
            )
        print(f"Request failed with HTTP error: {exc}", file=sys.stderr)
        return 1
    except RequestException as exc:
        print(f"Network error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Session {session_id}: {status_text}")
    if timestamp_ms:
        print(f"Last update: {_format_timestamp(timestamp_ms)}")

    history = payload.get("StatusInfo") or []
    if history:
        print("\nStatus history:")
        for entry in history:
            name = entry.get("StatusName", "(unknown)")
            ts = _format_timestamp(entry.get("StatusDateUF"))
            print(f"- {ts}: {name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
