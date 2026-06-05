"""REST fetcher: funding / open interest / long-short ratio -> CSV."""
import os
import time
import pandas as pd
from pybit.unified_trading import HTTP

_s = HTTP(testnet=False)
START = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)

def _end():
    return int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)

def funding(sym):
    rows = []; end = _end()
    while True:
        r = _s.get_funding_rate_history(category="linear", symbol=sym,
                                        startTime=START, endTime=end, limit=200)["result"]["list"]
        if not r: break
        rows += r
        earliest = int(r[-1]["fundingRateTimestamp"])
        if earliest <= START or len(r) < 200: break
        end = earliest - 1
        time.sleep(0.15)
    df = pd.DataFrame(rows)
    if df.empty: return df
    df["ts"] = pd.to_datetime(df["fundingRateTimestamp"].astype("int64"), unit="ms", utc=True)
    df["funding"] = df["fundingRate"].astype(float)
    return df[["ts", "funding"]].drop_duplicates("ts").sort_values("ts")

def oi(sym, interval="1h"):
    rows = []; cursor = None
    for _ in range(200):
        kw = dict(category="linear", symbol=sym, intervalTime=interval,
                  startTime=START, endTime=_end(), limit=200)
        if cursor: kw["cursor"] = cursor
        res = _s.get_open_interest(**kw)["result"]
        r = res["list"]
        if not r: break
        rows += r
        cursor = res.get("nextPageCursor")
        if not cursor: break
        time.sleep(0.15)
    df = pd.DataFrame(rows)
    if df.empty: return df
    df["ts"] = pd.to_datetime(df["timestamp"].astype("int64"), unit="ms", utc=True)
    df["oi"] = df["openInterest"].astype(float)
    return df[["ts", "oi"]].drop_duplicates("ts").sort_values("ts")

def lsr(sym, period="1h"):
    r = _s.get_long_short_ratio(category="linear", symbol=sym, period=period, limit=500)["result"]["list"]
    df = pd.DataFrame(r)
    if df.empty: return df
    df["ts"] = pd.to_datetime(df["timestamp"].astype("int64"), unit="ms", utc=True)
    df["buyRatio"]  = df["buyRatio"].astype(float)
    df["sellRatio"] = df["sellRatio"].astype(float)
    return df[["ts", "buyRatio", "sellRatio"]].drop_duplicates("ts").sort_values("ts")

def kline(sym, interval="60"):
    # interval menit sbg string: "60"=1h, "5"=5m. Bybit row: [start,o,h,l,c,vol,turnover] (terbaru dulu)
    rows = []; end = _end()
    while True:
        r = _s.get_kline(category="linear", symbol=sym, interval=interval,
                         start=START, end=end, limit=1000)["result"]["list"]
        if not r: break
        rows += r
        earliest = int(r[-1][0])
        if earliest <= START or len(r) < 1000: break
        end = earliest - 1
        time.sleep(0.1)
    df = pd.DataFrame(rows, columns=["start", "open", "high", "low", "close", "volume", "turnover"])
    if df.empty: return df
    df["ts"] = pd.to_datetime(df["start"].astype("int64"), unit="ms", utc=True)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)
    return df[["ts", "open", "high", "low", "close", "volume"]].drop_duplicates("ts").sort_values("ts")

def fetch_all(out_dir, coins, log=print):
    os.makedirs(out_dir, exist_ok=True)
    for c in coins:
        log("fetch %s" % c)
        for name, fn in (("funding", funding), ("oi_1h", oi), ("lsr_1h", lsr),
                         ("kline_1h", lambda s: kline(s, "60")),
                         ("kline_5m", lambda s: kline(s, "5"))):
            try:
                df = fn(c)
                df.to_csv(os.path.join(out_dir, f"{c}_{name}.csv"), index=False)
                log("  %s: %d baris" % (name, len(df)))
            except Exception as e:
                log("  %s GAGAL: %s" % (name, e))
    log("SELESAI")
