"""Phase 1a spike (live feed): records Market Data Feed V3 messages to answer Blueprint §4 Q1.

Subscribes in `full` mode to Nifty 50, the current-month Nifty future, India VIX and three
F&O stocks; writes every decoded message with its local receive time to a JSONL file, then
summarises how the `I1` (1-minute) OHLC entries evolve: intra-minute updates or one message
per closed minute, and how a minute's close can be detected.

Run during a session:  uv run python scripts/spike_feed.py --seconds 600
Never prints the token.
"""

from __future__ import annotations

import argparse
import gzip
import json
import threading
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import websocket
from google.protobuf.json_format import MessageToDict
from upstox_client.feeder.proto import MarketDataFeedV3_pb2 as pb

from algo.core.settings import Secrets

STOCKS = [
    "NSE_EQ|INE002A01018",
    "NSE_EQ|INE040A01034",
    "NSE_EQ|INE009A01021",
]  # RELIANCE, HDFCBANK, INFY
INDICES = ["NSE_INDEX|Nifty 50", "NSE_INDEX|India VIX"]
MASTER = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"


def nifty_current_future() -> str:
    rows = json.loads(gzip.decompress(httpx.get(MASTER, timeout=120).content))
    futs = [
        r
        for r in rows
        if r.get("segment") == "NSE_FO"
        and r.get("instrument_type") == "FUT"
        and r.get("underlying_symbol") == "NIFTY"
    ]
    return str(min(futs, key=lambda r: r["expiry"])["instrument_key"])


def authorized_url(token: str) -> str:
    r = httpx.get(
        "https://api.upstox.com/v3/feed/market-data-feed/authorize",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=30,
    )
    r.raise_for_status()
    return str(r.json()["data"]["authorized_redirect_uri"])


def record(seconds: int, out: Path) -> None:
    secrets = Secrets()
    secrets.require("upstox_analytics_token")
    assert secrets.upstox_analytics_token is not None
    token = secrets.upstox_analytics_token.get_secret_value()
    keys = INDICES + [nifty_current_future()] + STOCKS
    print("instruments:", keys)

    out.parent.mkdir(parents=True, exist_ok=True)
    f = out.open("w")
    counts: dict[str, int] = defaultdict(int)

    def on_open(ws: websocket.WebSocketApp) -> None:
        req = {
            "guid": uuid.uuid4().hex,
            "method": "sub",
            "data": {"mode": "full", "instrumentKeys": keys},
        }
        ws.send(json.dumps(req).encode(), opcode=websocket.ABNF.OPCODE_BINARY)

    def on_message(ws: websocket.WebSocketApp, message: bytes) -> None:
        resp = pb.FeedResponse()
        resp.ParseFromString(message)
        d = MessageToDict(resp)
        counts[d.get("type", "?")] += 1
        f.write(json.dumps({"recv": datetime.now(UTC).isoformat(), "msg": d}) + "\n")

    def on_error(ws: websocket.WebSocketApp, err: Any) -> None:
        print("ws error:", type(err).__name__)

    ws = websocket.WebSocketApp(
        authorized_url(token), on_open=on_open, on_message=on_message, on_error=on_error
    )
    threading.Timer(seconds, ws.close).start()
    ws.run_forever()
    f.close()
    print("message types:", dict(counts), "->", out)


def analyse(path: Path) -> None:
    """Per instrument: how often I1 changes, and whether its ts advances only at minute boundaries."""
    per_key: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for line in path.open():
        rec = json.loads(line)
        for key, feed in (rec["msg"].get("feeds") or {}).items():
            ff = feed.get("fullFeed") or {}
            body = ff.get("marketFF") or ff.get("indexFF") or {}
            for o in (body.get("marketOHLC") or {}).get("ohlc", []):
                if o.get("interval") == "I1":
                    per_key[key].append((rec["recv"], o))
    for key, seq in per_key.items():
        ts_values = [o.get("ts") for _, o in seq]
        distinct_ts = list(dict.fromkeys(ts_values))
        changes_within_ts = sum(
            1 for a, b in zip(seq, seq[1:]) if a[1].get("ts") == b[1].get("ts") and a[1] != b[1]
        )
        print(
            f"{key}: {len(seq)} I1 entries, {len(distinct_ts)} distinct ts, {changes_within_ts} intra-ts changes"
        )
        for recv, o in seq if len(seq) <= 6 else seq[:3] + seq[-3:]:
            print("   ", recv[11:23], o)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seconds", type=int, default=600)
    p.add_argument(
        "--out", type=Path, default=Path(f"data/spike/feed-{time.strftime('%Y%m%d-%H%M')}.jsonl")
    )
    p.add_argument("--analyse", type=Path)
    a = p.parse_args()
    if a.analyse:
        analyse(a.analyse)
    else:
        record(a.seconds, a.out)
        analyse(a.out)


if __name__ == "__main__":
    main()
