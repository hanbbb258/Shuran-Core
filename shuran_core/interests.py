import math

DAY = 86400
SHARE_TOPICS = (
    "设计",
    "色彩",
    "猫",
    "故事",
    "地理",
    "摄影",
    "天文",
    "音乐",
    "绘画",
    "游戏",
)


def rank(s, now):
    weights = {}
    for k, v in s.get("interests", {}).items():
        if k in SHARE_TOPICS and 0 <= now - v["ts"] <= 90 * DAY and v["n"] > 0:
            weights[k] = min(3, math.log1p(v["n"])) * math.exp(
                -(now - v["ts"]) / (21 * DAY)
            )
    return weights


def record(s, topic, now, event):
    if topic not in SHARE_TOPICS or not event:
        return
    hist = s.setdefault("interests", {})
    old = hist.get(topic, {})
    if old.get("event") == event or old.get("ts", 0) > now:
        return
    n = old.get("n", 0) if now - old.get("ts", 0) < 90 * DAY else 0
    hist[topic] = {"n": n + 1, "ts": now, "event": event}
