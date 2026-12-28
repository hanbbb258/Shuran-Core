HALF = {
    "开心": 4,
    "亲近": 10,
    "担心": 5,
    "委屈": 8,
    "好奇": 2,
    "害羞": 1.5,
    "疲惫": 3,
    "释然": 4,
}
POS = ("开心", "亲近", "释然", "好奇")


def clip(x):
    return round(min(1.0, max(0.0, float(x))), 4)


TAIL = {
    "分享好事": 19,
    "得到认可": 16,
    "表达亲近": 18,
    "分歧": 15,
    "遇到压力": 14,
    "修复": 17,
}


def energy(item, ts):
    age = (ts - item["t"]) / 3600
    if not 0 <= age <= 120 or item.get("resolved") or item.get("mood") not in HALF:
        return 0.0
    fast = 2 ** (-age / HALF[item["mood"]])
    slow = TAIL.get(item.get("cause"))
    if slow and item["strength"] >= 0.4:
        fast = 0.4 * fast + 0.6 * 2 ** (-age / slow)
    return clip(item["strength"] * fast)


def contact(state, now, mix, enabled=True):
    # Candidate only. No scheduler, external side effect, notification or delivery.
    last = state.get("last", {}).get("ts")
    gap = max(0.0, (now - last) / 3600) if last is not None else 0.0
    mood = mix[0][0] if mix else "平静"
    score = clip(
        min(0.52, gap / 26)
        + {"亲近": 0.37, "开心": 0.32, "担心": 0.16, "委屈": -0.27, "疲惫": -0.22}.get(
            mood, 0
        )
    )
    reason = "无意愿"
    if mood in POS and any(k in ("委屈", "疲惫") and v > 0.4 for k, v, _ in mix[1:]):
        score = clip(score - 0.22)
    if not enabled:
        reason = "已关闭"
    elif state.get("pause_until", 0) > now:
        reason = "免扰"
    elif state.get("unanswered"):
        reason = "未回不追"
    elif last is None or gap < 1:
        reason = "刚聊过"
    elif score >= 0.47:
        reason = "可以考虑"
    return {"score": score if enabled else 0, "decision": reason, "send": False}
