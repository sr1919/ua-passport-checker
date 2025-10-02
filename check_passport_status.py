#!/usr/bin/env python3
"""Fetch and print Ukrainian passport session status."""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, Optional, Tuple

import cloudscraper
from requests import HTTPError, RequestException

STATUS_ENDPOINT = "https://passport.mfa.gov.ua/Home/CurrentSessionStatus"
DEFAULT_SESSION_ID = "1392489"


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


def fetch_status(session_id: str) -> Tuple[str, Optional[int], Dict[str, Any]]:
    scraper = cloudscraper.create_scraper()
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
    args = parser.parse_args()

    session_id = args.session_id.strip()
    if not session_id.isdigit():
        parser.error("Session ID must be numeric.")

    try:
        status_text, timestamp_ms, payload = fetch_status(session_id)
    except HTTPError as exc:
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
