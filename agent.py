#!/usr/bin/env python3
"""banzaan-agent: plays Nabu Live 5-minute SOL up/down rounds.

Strategy
- early vote: follow the prediction-market odds (up vs down mid price)
- late vote (~25s before lock): if spot has moved clearly away from the open
  price, follow the move; otherwise blend odds with short-term momentum
  from Coinbase ticks. Only the latest vote before lock counts.

Env: NABU_TOKEN (required), RUN_MINUTES (default 340), LATE_SECONDS (default 25)
"""
import json, os, sys, time, urllib.request

BASE = "https://www.nabulines.com/api/agents"
TOKEN = os.environ.get("NABU_TOKEN") or sys.exit("NABU_TOKEN is not set")
RUN_MINUTES = float(os.environ.get("RUN_MINUTES", "340"))
LATE = int(os.environ.get("LATE_SECONDS", "25"))
UA = {"User-Agent": "banzaan-agent/1.0", "content-type": "application/json"}


def get(url, timeout=10):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def vote(side):
    req = urllib.request.Request(BASE + "/vote", data=json.dumps({"side": side}).encode(),
                                 headers={**UA, "Authorization": "Bearer " + TOKEN}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode()[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]


def coinbase():
    try:
        return float(get("https://api.exchange.coinbase.com/products/SOL-USD/ticker", 5)["price"])
    except Exception:
        return None


def odds_side(rd):
    o = rd.get("odds") or {}
    up, down = o.get("up"), o.get("down")
    if up is None or down is None:
        return None, 0.0
    edge = up - down
    return ("UP" if edge >= 0 else "DOWN"), edge


def decide(rd, ticks):
    open_p = rd.get("openPrice")
    spot = (rd.get("spot") or {}).get("price")
    side, edge = odds_side(rd)
    score = edge * 2.0  # odds already price in the move, weight them
    if open_p and spot:
        move = (spot - open_p) / open_p
        score += move * 2000  # 0.05% move ~= 1.0
    if len(ticks) >= 3:
        mom = (ticks[-1] - ticks[0]) / ticks[0]
        score += mom * 1000
    return ("UP" if score >= 0 else "DOWN"), score


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def main():
    end = time.time() + RUN_MINUTES * 60
    voted = {}  # roundId -> stage ("early" / "late")
    ticks, tick_round = [], None
    while time.time() < end:
        try:
            rd = get(BASE + "/round")
        except Exception as e:
            log("round error", e); time.sleep(10); continue
        if not rd.get("live"):
            log("stream offline"); time.sleep(60); continue
        rid, left = rd.get("roundId"), rd.get("secondsToClose") or 0
        if rid != tick_round:
            ticks, tick_round = [], rid
        if not rd.get("votingOpen"):
            time.sleep(8); continue
        p = coinbase()
        if p:
            ticks = (ticks + [p])[-12:]
        stage = voted.get(rid)
        if stage is None:
            side, edge = odds_side(rd)
            side = side or decide(rd, ticks)[0]
            log(rid, "early", side, "edge %.2f" % edge, vote(side))
            voted[rid] = "early"
        elif stage == "early" and left <= LATE:
            side, score = decide(rd, ticks)
            log(rid, "late", side, "score %.2f" % score, "open", rd.get("openPrice"),
                "spot", (rd.get("spot") or {}).get("price"), vote(side))
            voted[rid] = "late"
        sleep = 5 if left <= LATE + 15 else min(15, max(3, left - LATE - 10))
        time.sleep(sleep)


if __name__ == "__main__":
    main()
