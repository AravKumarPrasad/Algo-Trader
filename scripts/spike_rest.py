"""Phase 1a spike (REST): answers Blueprint §4 questions 2–5 with evidence.

Run: uv run python scripts/spike_rest.py  (needs UPSTOX_ANALYTICS_TOKEN in .env)
Prints evidence only; never prints the token.
"""

from __future__ import annotations

import csv
import io
import json
import time
import zipfile
from datetime import date
from typing import Any
from urllib.parse import quote

import httpx

from algo.core.settings import Secrets

API = "https://api.upstox.com"
RELIANCE = "NSE_EQ|INE002A01018"  # 1:1 bonus, ex/record date 2024-10-28
NIFTY = "NSE_INDEX|Nifty 50"
VIX = "NSE_INDEX|India VIX"


def client() -> httpx.Client:
    s = Secrets()
    s.require("upstox_analytics_token")
    assert s.upstox_analytics_token is not None
    token = s.upstox_analytics_token.get_secret_value()
    return httpx.Client(
        base_url=API,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=30,
    )


def get(c: httpx.Client, path: str, **params: Any) -> tuple[int, dict[str, Any], httpx.Headers]:
    r = c.get(path, params=params or None)
    try:
        body = r.json()
    except ValueError:
        body = {"raw": r.text[:300]}
    time.sleep(0.25)
    return r.status_code, body, r.headers


def candles(c: httpx.Client, key: str, unit: str, interval: int, to: str, frm: str) -> list[Any]:
    status, body, _ = get(
        c, f"/v3/historical-candle/{quote(key, safe='')}/{unit}/{interval}/{to}/{frm}"
    )
    if status != 200:
        print("  ERROR", status, json.dumps(body)[:300])
        return []
    return sorted(body["data"]["candles"], key=lambda x: x[0])


def nse_bhavcopy_close(d: date, symbol: str) -> dict[str, str] | None:
    url = (
        "https://nsearchives.nseindia.com/content/cm/"
        f"BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    )
    r = httpx.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30, follow_redirects=True)
    if r.status_code != 200:
        print("  bhavcopy HTTP", r.status_code)
        return None
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        rows = csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8"))
        for row in rows:
            if row.get("TckrSymb") == symbol and row.get("SctySrs") == "EQ":
                return {
                    k: row[k]
                    for k in ("ClsPric", "LastPric", "OpnPric", "HghPric", "LwPric", "TtlTradgVol")
                }
    return None


def main() -> None:
    with client() as c:
        print("== Q3 timestamp convention / Q2 adjustment: RELIANCE daily around 1:1 bonus ==")
        for row in candles(c, RELIANCE, "days", 1, "2024-10-31", "2024-10-22"):
            print(" ", row)

        print("== Q2: RELIANCE 1-minute around the bonus (last bar 25 Oct, first bars 28 Oct) ==")
        m = candles(c, RELIANCE, "minutes", 1, "2024-10-28", "2024-10-25")
        for row in m[:2] + m[373:377] + m[-2:]:
            print(" ", row)
        print("  bars:", len(m))

        print("== Q3: Nifty 5-minute, first bars of a session ==")
        for row in candles(c, NIFTY, "minutes", 5, "2026-10-30", "2026-10-30")[:3]:
            print(" ", row)

        print("== Q5: daily close vs last 1-minute close vs NSE bhavcopy (2026-10-30) ==")
        d = candles(c, RELIANCE, "days", 1, "2026-10-30", "2026-10-30")
        one = candles(c, RELIANCE, "minutes", 1, "2026-10-30", "2026-10-30")
        print("  upstox daily:", d)
        print("  upstox last 1m bars:", one[-2:] if one else None, "count", len(one))
        print("  NSE bhavcopy:", nse_bhavcopy_close(date(2026, 10, 30), "RELIANCE"))

        print("== India VIX daily (volume/oi fields) ==")
        print(" ", candles(c, VIX, "days", 1, "2026-10-30", "2026-10-28"))

        print("== earliest daily data (Nifty, RELIANCE) ==")
        for key in (NIFTY, RELIANCE):
            rows = candles(c, key, "days", 1, "2009-12-31", "2000-01-01")
            print(f"  {key}: {len(rows)} rows, first {rows[0] if rows else None}")

        print("== Q4: option chain fields (Nifty, current_week) ==")
        status, body, headers = get(
            c, "/v2/option/chain", instrument_key=NIFTY, expiry_date="current_week"
        )
        print(
            "  status",
            status,
            "| rate-limit headers:",
            {k: v for k, v in headers.items() if "limit" in k.lower()},
        )
        data = body.get("data") or []
        print("  strikes:", len(data))
        if data:
            print("  sample:", json.dumps(data[len(data) // 2])[:1500])

        print("== holidays and timings ==")
        status, body, _ = get(c, "/v2/market/holidays")
        print("  holidays", status, json.dumps(body.get("data", [])[:2])[:600])
        status, body, _ = get(c, "/v2/market/timings/2026-11-02")
        print("  timings", status, json.dumps(body)[:600])

        print("== Nifty futures: current contract history depth ==")
        status, body, _ = get(c, "/v2/market-quote/ltp", instrument_key=NIFTY)
        print("  ltp status", status)


if __name__ == "__main__":
    main()
