#!/usr/bin/env python3
"""Compute dealer-gamma levels from an option chain and print them for the Pine scripts.

    python3 tools/gamma_levels.py SPX NVDA            # Cboe 15-min delayed chains
    python3 tools/gamma_levels.py --file chain.json   # a saved Cboe chain
    python3 tools/gamma_levels.py ES NQ               # futures use SPX / NDX options

Each run is added to a history file, so run it as often as you like. Paste the
whole printed text into "Gamma levels" in both indicators. Standard library only.

Convention: dealers are long calls and short puts. This is the usual public
assumption, not something the data shows. Actual dealer positioning is unknown.
"""
import argparse
import json
import math
import re
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{}.json"
INDEXES = {"SPX", "NDX", "RUT", "XSP", "VIX", "DJX"}
# Futures and metals/oil use the matching index or ETF chain; the indicator rescales prices.
ALIASES = {"ES": "SPX", "MES": "SPX", "NQ": "NDX", "MNQ": "NDX", "RTY": "RUT", "M2K": "RUT",
           "GC": "GLD", "MGC": "GLD", "CL": "USO", "MCL": "USO"}
OCC = re.compile(r"^([A-Z0-9.]+?)(\d{6})([CP])(\d{8})$")
YEAR = 365 * 86400.0
PINE_INPUT_LIMIT = 40000  # Pine text inputs hold 40,960 characters
HISTORY = Path(__file__).resolve().parent.parent / "levels_history.txt"


def fetch(symbol):
    name = ("_" if symbol in INDEXES else "") + symbol
    req = urllib.request.Request(URL.format(name), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def quote_time(chain):
    """When the underlying price was observed. Overnight this is the last session's close."""
    raw = chain["data"].get("last_trade_time")
    if raw:
        return datetime.fromisoformat(raw).replace(tzinfo=ET)
    # The file timestamp is UTC and the quotes in it are 15 minutes old.
    sent = datetime.fromisoformat(chain["timestamp"]).replace(tzinfo=timezone.utc)
    return sent - timedelta(minutes=15)


def saved_time(chain):
    """When a saved chain was downloaded, as a unix time."""
    raw = chain.get("timestamp")
    if not raw:
        return int(quote_time(chain).timestamp())
    return int(datetime.fromisoformat(raw).replace(tzinfo=timezone.utc).timestamp())


def parse(chain, max_dte):
    """Return (spot, time, contracts), keeping expiries within max_dte days."""
    data = chain["data"]
    spot = float(data.get("current_price") or data.get("close") or 0)
    if spot <= 0:
        raise ValueError("chain has no underlying price")
    now = quote_time(chain)
    contracts = []
    for o in data["options"]:
        m = OCC.match(o["option"])
        if not m:
            continue
        expiry = datetime.strptime(m[2], "%y%m%d").replace(hour=16, tzinfo=ET)
        secs = (expiry - now).total_seconds()
        if secs <= 0 or secs > max_dte * 86400:
            continue
        contracts.append({
            "call": m[3] == "C",
            "strike": int(m[4]) / 1000,
            "years": max(secs, 3600) / YEAR,
            "iv": float(o.get("iv") or 0),
            "oi": float(o.get("open_interest") or 0),
            "volume": float(o.get("volume") or 0),
            "delta": float(o.get("delta") or 0),
        })
    return spot, now, contracts


def gamma(spot, strike, years, iv):
    """Black-Scholes gamma with zero rates and dividends."""
    sd = iv * math.sqrt(years)
    d1 = math.log(spot / strike) / sd + sd / 2
    return math.exp(-d1 * d1 / 2) / (math.sqrt(2 * math.pi) * spot * sd)


def dollar_gamma(c, spot):
    """Signed dollars dealers must hedge per 1% move, for one contract line."""
    g = gamma(spot, c["strike"], c["years"], c["iv"]) * c["oi"] * 100 * spot * spot * 0.01
    return g if c["call"] else -g


def find_flip(contracts, spot, span=0.12, steps=96):
    """Price nearest spot where net dealer gamma changes sign, or None within +/- span."""
    grid = [spot * (1 - span + 2 * span * i / steps) for i in range(steps + 1)]
    net = [sum(dollar_gamma(c, s) for c in contracts) for s in grid]
    crossings = [a + (b - a) * na / (na - nb)
                 for a, b, na, nb in zip(grid, grid[1:], net, net[1:]) if na * nb < 0]
    return min(crossings, key=lambda x: abs(x - spot), default=None)


def levels(chain, taken, max_dte=45):
    """Levels known at unix time `taken`. The indicator never applies them to earlier bars."""
    spot, now, contracts = parse(chain, max_dte)
    live = [c for c in contracts if c["oi"] > 0 and c["iv"] > 0]
    if not live:
        raise ValueError(f"no contracts with open interest and IV within {max_dte} days")
    calls, puts, total = defaultdict(float), defaultdict(float), defaultdict(float)
    for c in live:
        g = dollar_gamma(c, spot)
        (calls if c["call"] else puts)[c["strike"]] += abs(g)
        total[c["strike"]] += abs(g)
    above = {k: v for k, v in calls.items() if k > spot}
    below = {k: v for k, v in puts.items() if k < spot}
    # Delta-weighted volume balance: +1 all calls, -1 all puts. Volume has no buyer/seller side.
    size = sum(abs(c["delta"]) * c["volume"] for c in contracts)
    return {
        "time": max(taken, int(now.timestamp())),
        "quote_time": int(now.timestamp()),
        "spot": spot,
        "flip": find_flip(live, spot),
        "call_wall": max(above, key=above.get) if above else None,
        "put_wall": max(below, key=below.get) if below else None,
        "magnet": max(total, key=total.get),
        "gex_bn": sum(dollar_gamma(c, spot) for c in live) / 1e9,
        "flow": sum(c["delta"] * c["volume"] for c in contracts) / size if size else None,
    }


def encode(root, lv):
    num = lambda x, d: "na" if x is None else f"{x:.{d}f}"
    return ",".join([root, str(lv["time"]), num(lv["spot"], 2), num(lv["flip"], 2),
                     num(lv["call_wall"], 2), num(lv["put_wall"], 2), num(lv["magnet"], 2),
                     num(lv["gex_bn"], 3), num(lv["flow"], 3), str(lv["quote_time"])])


def merge(history, new):
    """Add snapshots in time order, dropping exact repeats of the same ticker and time."""
    seen = {}
    for snap in history + new:
        seen.setdefault(tuple(snap.split(",")[:2]), snap)
    return sorted(seen.values(), key=lambda s: int(s.split(",")[1]))


def paste_text(snaps):
    """Newest snapshots that fit in one Pine text input."""
    while len(";".join(snaps)) > PINE_INPUT_LIMIT:
        snaps = snaps[1:]
    return ";\n".join(snaps)


def main():
    ap = argparse.ArgumentParser(description="Gamma levels for the Gamma Flow ML indicators")
    ap.add_argument("symbols", nargs="*", help="e.g. SPX NDX NVDA (ES, NQ, GC, CL are mapped)")
    ap.add_argument("--file", action="append", default=[], help="read a saved Cboe chain JSON")
    ap.add_argument("--max-dte", type=int, default=45, help="ignore expiries beyond this (default 45)")
    ap.add_argument("--history", type=Path, default=HISTORY)
    a = ap.parse_args()
    if not a.symbols and not a.file:
        ap.error("give at least one symbol or --file")

    new, failed = [], False
    roots = dict.fromkeys(ALIASES.get(s.upper(), s.upper()) for s in a.symbols)
    for kind, src in [("net", r) for r in roots] + [("file", f) for f in a.file]:
        try:
            chain = fetch(src) if kind == "net" else json.loads(Path(src).read_text())
            root = src if kind == "net" else chain["data"]["symbol"].lstrip("^_")
            taken = int(time.time()) if kind == "net" else saved_time(chain)
            lv = levels(chain, taken, a.max_dte)
        except (OSError, ValueError, KeyError) as e:
            print(f"{src}: {type(e).__name__}: {e}", file=sys.stderr)
            failed = True
            continue
        print("{}: spot {spot:.2f}  flip {flip}  call wall {call_wall}  put wall {put_wall}  "
              "net GEX {gex_bn:.2f}bn".format(root, **{**lv, "flip": lv["flip"] and round(lv["flip"], 2)}),
              file=sys.stderr)
        new.append(encode(root, lv))

    old = []
    if a.history.exists():
        old = [s for s in a.history.read_text().replace("\n", "").split(";") if s]
    snaps = merge(old, new)
    if new:
        a.history.write_text(";\n".join(snaps) + "\n")
    print(paste_text(snaps))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
