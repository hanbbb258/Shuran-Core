import hashlib
import json


def code(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


PALETTES = (
    ("烟紫", "杏黄", "#463955", "#a59bc8", "#ffd392"),
    ("海蓝", "琥珀", "#163e58", "#6fa9b3", "#ffc071"),
    ("松青", "月白", "#19423f", "#609388", "#fff7db"),
    ("石墨", "柿红", "#323d49", "#929ba9", "#ff997e"),
    ("栗棕", "雾粉", "#563741", "#ae7c7d", "#ffddd4"),
)
VISUAL = {"设计", "色彩", "摄影", "绘画", "地理", "天文"}


def advance(state, topic, stamp, event, mix):
    if topic not in VISUAL:
        return
    book = state.setdefault("sketchbook", {})
    if book.get("event") == event or ("ts" in book and stamp - book["ts"] < 7200):
        return
    old = book.get("piece", {})
    mood = mix[0][0] if mix else "平静"
    if not old or old["step"] == 3:
        seed = int(code(topic, event, stamp)[:10], 16)
        idx = (seed + int(mood in ("担心", "委屈")) * 2) % len(PALETTES)
        if old.get("palette") == idx:
            idx = (idx + 1) % len(PALETTES)
        p = {
            "index": old.get("index", 0) + 1,
            "step": 1,
            "palette": idx,
            "topic": topic,
            "x": 32 + seed % 94,
            "y": 25 + (seed // 97) % 14,
            "horizon": 65 + (seed // 13) % 12,
            "light": 0,
        }
        desc = "给新小画铺了" + PALETTES[idx][0] + "色的底"
    else:
        p = {**old, "step": old["step"] + 1}
        if p["step"] == 2:
            p["light"] = (
                6 if mood in ("疲惫", "委屈") else 10 if mood in ("开心", "亲近") else 8
            )
            desc = (
                "给"
                + PALETTES[p["palette"]][0]
                + "的底添了颗"
                + PALETTES[p["palette"]][1]
                + "色的小太阳"
            )
        else:
            p["water"] = min(6, max(2, int(p["light"] / 2)))
            desc = "给小太阳画了倒影，留下" + str(p["water"]) + "道水纹"
    book.update(ts=stamp, event=event, piece=p, detail=desc)
    if p["step"] == 3:
        book["finished"] = (book.get("finished", []) + [p])[-4:]


def svg(piece):
    """Only RGB literals from a fixed table and bounded integers enter markup."""
    _, _, base, sky, sun = PALETTES[int(piece["palette"])]
    x, y, r, h, step = (int(piece[k]) for k in ("x", "y", "light", "horizon", "step"))
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 110">',
        f'<rect width="160" height="110" fill="{base}"/>',
        f'<rect width="160" height="{h}" fill="{sky}"/>',
    ]
    if step > 1:
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{sun}"/>')
    parts.append(
        f'<path d="M0 {h - 8}Q35 {h - 29} 70 {h - 11}T160 {h - 13}V{h}H0Z" fill="{base}"/>'
    )
    for i in range(min(6, int(piece.get("water", 0)))):
        w = 4 + 2 * i
        parts.append(
            f'<path d="M{x - w + (i % 2) * 2} {h + 2 + 5 * i}h{w * 2}" stroke="{sun}" stroke-width="1.6" opacity=".{9 - i}"/>'
        )
    return "".join(parts) + "</svg>"
