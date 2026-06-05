"""Live collector: taker order-flow + liquidations -> bucket 5m CSV."""
import json
import time
import os
import threading
from collections import defaultdict
import websocket

URL = "wss://stream.bybit.com/v5/public/linear"

def start_collector(out_dir, coins, bucket=300):
    os.makedirs(out_dir, exist_ok=True)
    buf  = defaultdict(lambda: dict(tbuy=0.0, tsell=0.0, liq_long=0.0, liq_short=0.0))
    lock = threading.Lock()

    for c in coins:
        p = os.path.join(out_dir, f"{c}_flowliq_5m.csv")
        if not os.path.exists(p):
            open(p, "w").write("bucket_sec,symbol,taker_buy,taker_sell,liq_long,liq_short\n")

    def bkey(ms):
        sec = ms // 1000
        return sec - (sec % bucket)

    def flush_loop():
        while True:
            time.sleep(bucket)
            now = int(time.time()); cut = now - (now % bucket)
            with lock:
                keys = [k for k in list(buf.keys()) if k[1] < cut]
                for k in keys:
                    sym, b = k; d = buf.pop(k)
                    line = f"{b},{sym},{d['tbuy']:.4f},{d['tsell']:.4f},{d['liq_long']:.4f},{d['liq_short']:.4f}\n"
                    with open(os.path.join(out_dir, f"{sym}_flowliq_5m.csv"), "a") as f:
                        f.write(line)

    def on_message(ws, msg):
        m = json.loads(msg); topic = m.get("topic", ""); data = m.get("data")
        if not data: return
        if topic.startswith("publicTrade"):
            for t in data:
                ms = int(t["T"]); sym = t["s"]; v = float(t["v"]); side = t["S"]  # taker side
                with lock:
                    d = buf[(sym, bkey(ms))]
                    if side == "Buy": d["tbuy"]  += v
                    else:             d["tsell"] += v
        elif topic.startswith("allLiquidation"):
            for t in data:
                ms = int(t["T"]); sym = t["s"]; v = float(t["v"]); side = t["S"]
                # Sell = LONG dilikuidasi ; Buy = SHORT dilikuidasi (verifikasi sampel)
                with lock:
                    d = buf[(sym, bkey(ms))]
                    if side == "Sell": d["liq_long"]  += v
                    else:              d["liq_short"] += v

    def on_open(ws):
        args = []
        for c in coins:
            args += [f"publicTrade.{c}", f"allLiquidation.{c}"]
        for i in range(0, len(args), 10):
            ws.send(json.dumps({"op": "subscribe", "args": args[i:i+10]}))
        print("WS subscribed:", len(args), "topics", flush=True)

    def loop():
        while True:
            try:
                ws = websocket.WebSocketApp(URL, on_message=on_message, on_open=on_open)
                ws.run_forever(ping_interval=20, ping_timeout=10)
            except Exception as e:
                print("WS reconnect:", e, flush=True); time.sleep(5)

    threading.Thread(target=flush_loop, daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    print("collector started ->", out_dir, flush=True)
