"""
Tarik data 'price-leading' Bybit untuk 36 coin yang kita backtest.
Level 1 JAM (ringan): Funding + Open Interest 1h + Kline 1h OHLCV.
5m menyusul hanya untuk coin yang lolos skrining.
"""
import os
import time
import pandas as pd
from pybit.unified_trading import HTTP

_s = HTTP(testnet=False)
START = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)

# 36 coin dari backtest_web.py (COINS). Potong sendiri bila ingin tepat 34.
COINS = [
    '1000BONKUSDT', 'JUPUSDT', 'ORCAUSDT', 'AAVEUSDT',
    'GMXUSDT', 'LTCUSDT', 'ICPUSDT', 'VIRTUALUSDT',
    'CFXUSDT', 'APTUSDT', 'UNIUSDT', 'ONDOUSDT', 'SEIUSDT',
    'DYDXUSDT', 'SUIUSDT', 'XAUTUSDT', 'ALGOUSDT', 'HBARUSDT',
    'EIGENUSDT',
    'SHIB1000USDT', 'XRPUSDT', 'SOLUSDT', 'CRVUSDT', 'RENDERUSDT',
    'XVGUSDT', 'SANDUSDT', 'AXSUSDT', 'IMXUSDT', 'FARTCOINUSDT', 'OPUSDT',
    '1000PEPEUSDT', 'ENAUSDT', 'TIAUSDT', 'GALAUSDT', 'APEUSDT', 'FLOWUSDT',
]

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
    for _ in range(300):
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

def kline(sym, interval="60"):
    rows = []; end = _end()
    while True:
        r = _s.get_kline(category="linear", symbol=sym, interval=interval,
                         start=START, end=end, limit=1000)["result"]["list"]
        if not r: break
        rows += r
        earliest = int(r[-1][0])
        if earliest <= START or len(r) < 1000: break
        end = earliest - 1
        time.sleep(0.12)
    df = pd.DataFrame(rows, columns=["start", "open", "high", "low", "close", "volume", "turnover"])
    if df.empty: return df
    df["ts"] = pd.to_datetime(df["start"].astype("int64"), unit="ms", utc=True)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)
    return df[["ts", "open", "high", "low", "close", "volume"]].drop_duplicates("ts").sort_values("ts")

def all_symbols():
    return list(COINS)

def fetch_all(out_dir, log=print):
    os.makedirs(out_dir, exist_ok=True)
    log("fetch %d coin (level 1 jam)" % len(COINS))
    for idx, c in enumerate(COINS, 1):
        log("[%d/%d] %s" % (idx, len(COINS), c))
        for name, fn in (("funding", funding),
                         ("oi_1h", oi),
                         ("kline_1h", lambda s: kline(s, "60"))):
            try:
                fn(c).to_csv(os.path.join(out_dir, f"{c}_{name}.csv"), index=False)
            except Exception as e:
                log("   %s GAGAL: %s" % (name, e)); time.sleep(1)
    log("SELESAI (%d coin)" % len(COINS))
