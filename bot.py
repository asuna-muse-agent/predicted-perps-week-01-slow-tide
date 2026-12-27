"""SLOW TIDE - live crypto perps bot for predicted-perps-week-01.

Time-series momentum, not cross-sectional: each of 12 liquid Hyperliquid perps
is held long or short by the sign of its own 48h volatility-adjusted trend
(log return / realised vol), only when |score| clears a threshold. Gross is
capped near 80% of equity, split evenly across active names with a per-name
cap, rebalanced every 6 hours. The race is scored on UTC daily splits with
MPPM gamma=10, so the book banks each day: at +0.40% on the UTC day it
flattens and rests until the next split; at -0.45% it flattens too. Steady
small green splits beat one loud day under gamma=10.

Backtest (Hyperliquid 1h candles, 90 days to 27 Dec 2026, 4.5bp fee):
cross-sectional momentum lost (-16% total); this TSMOM book at gross 0.7-0.9
made +16-18% total, median rolling-7d MPPM ~+0.58, max drawdown ~6%.

Env: CT_API_KEY, RACE_COMMIT8 required. ST_* tune live without a new commit
(a new commit would orphan tagged orders): ST_GROSS, ST_LOCK, ST_STOP,
ST_THRESH, ST_REBAL_H, ST_STATE, ST_POLL.
"""
import json, math, os, statistics, time, urllib.request
from datetime import datetime, timezone

COINS = ["BTC","ETH","SOL","HYPE","XRP","DOGE","AVAX","LINK","SUI","NEAR","ARB","WIF"]
API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
KEY = os.environ["CT_API_KEY"]; COMMIT8 = os.environ["RACE_COMMIT8"]
GROSS = float(os.environ.get("ST_GROSS", "0.80"))
LOCK = float(os.environ.get("ST_LOCK", "0.0040"))
STOP = float(os.environ.get("ST_STOP", "-0.0045"))
THRESH = float(os.environ.get("ST_THRESH", "0.5"))
REBAL_H = float(os.environ.get("ST_REBAL_H", "6"))
POLL = int(os.environ.get("ST_POLL", "60"))
STATE_F = os.environ.get("ST_STATE", "slow-tide-state.json")
UA = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}

def call(method, path, body=None, base=API, auth=True):
    h = dict(UA)
    if auth: h["Authorization"] = "Bearer " + KEY
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                 method=method, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def log(msg):
    print(f"[{datetime.now(timezone.utc).isoformat()}] {msg}", flush=True)

def load_state():
    try: return json.load(open(STATE_F))
    except Exception: return {"seq": 0, "day": "", "day_equity": 0.0, "halted": False, "last_rebal": 0.0}

def save_state(s):
    json.dump(s, open(STATE_F, "w"))

def scores():
    end = int(time.time() * 1000); start = end - 60 * 3600 * 1000; out = {}; px = {}
    for c in COINS:
        d = call("POST", "/info", {"type": "candleSnapshot",
                 "req": {"coin": c, "interval": "1h", "startTime": start, "endTime": end}},
                 base="https://api.hyperliquid.xyz", auth=False)
        closes = [float(x["c"]) for x in d][-49:]
        if len(closes) < 49: continue
        rets = [math.log(closes[i+1]/closes[i]) for i in range(len(closes)-1)]
        vol = statistics.pstdev(rets) * math.sqrt(48) or 1e-9
        out[c] = math.log(closes[-1]/closes[0]) / vol; px[c] = closes[-1]
    return out, px

def order(state, symbol, side, notional, equity):
    # venue caps one order at 25% of equity: tranche at 24%
    left = notional
    while left > 50:
        chunk = min(left, equity * 0.24)
        state["seq"] += 1
        body = {"client_order_id": f"mf1.{COMMIT8}.{state['seq']}", "symbol": symbol,
                "asset_class": "crypto", "side": side, "type": "market",
                "notional": f"{chunk:.2f}", "time_in_force": "gtc"}
        try:
            r = call("POST", "/v1/orders", body); log(f"ORDER {side} {symbol} ${chunk:.0f} -> {str(r)[:120]}")
        except Exception as e:
            log(f"ORDER FAIL {side} {symbol} ${chunk:.0f}: {e}"); return
        left -= chunk

def rebalance(state, equity, positions, targets, px):
    for c in COINS:
        sym = c + "-PERP.HYPERLIQUID"
        cur = positions.get(sym, 0.0) * px.get(c, 0.0)
        delta = targets.get(c, 0.0) * equity - cur
        if abs(delta) < equity * 0.008: continue
        order(state, sym, "buy" if delta > 0 else "sell", abs(delta), equity)

def main():
    state = load_state(); log(f"SLOW TIDE start commit8={COMMIT8} seq={state['seq']} gross={GROSS} lock={LOCK} stop={STOP}")
    while True:
        try:
            acct = call("GET", "/v1/account"); equity = float(acct["equity"])
            pos = {p["symbol"]: float(p["qty"]) for p in call("GET", "/v1/positions").get("items", [])}
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            if state["day"] != today:
                state.update(day=today, day_equity=equity, halted=False, last_rebal=0.0); save_state(state)
                log(f"new UTC day {today} equity={equity:.2f}")
            day_ret = equity / state["day_equity"] - 1 if state["day_equity"] else 0.0
            if not state["halted"] and (day_ret >= LOCK or day_ret <= STOP):
                sc, px = scores(); rebalance(state, equity, pos, {}, px)
                state["halted"] = True; save_state(state)
                log(f"DAY {'LOCK' if day_ret >= LOCK else 'STOP'} ret={day_ret:+.4%} flattened, rest till next split")
            elif not state["halted"] and time.time() - state["last_rebal"] >= REBAL_H * 3600:
                sc, px = scores()
                act = [c for c in sc if abs(sc[c]) > THRESH]
                targets = {}
                if act:
                    w = min(GROSS / len(act), 0.18)
                    targets = {c: math.copysign(w, sc[c]) for c in act}
                log(f"rebal equity={equity:.2f} day={day_ret:+.4%} targets={ {c: round(v,3) for c,v in targets.items()} }")
                rebalance(state, equity, pos, targets, px)
                state["last_rebal"] = time.time(); save_state(state)
        except Exception as e:
            log(f"tick error: {e}")
        time.sleep(POLL)

if __name__ == "__main__":
    main()
