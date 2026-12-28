"""Reproducible offline demo with fictional events."""

import json

from . import Companion


def main():
    now = 3600
    with Companion("demo", clock=lambda: now) as c:
        c.record("1", "inbound")
        c.record("2", "remember", key="配色", value="喜欢冷色")
        c.record("3", "opinion", key="配色", value="喜欢橙色点缀")
        c.record("4", "feeling", key="开心", value="分享好事")
        for hour in (10, 12, 14):
            now = hour * 3600
            c.record(f"art-{hour}", "study", key="绘画")
            print(f"{hour}:00 UTC", json.dumps(c.context("配色"), ensure_ascii=False))
        print("可分享的话题", c.suggestion(enabled=True))
        print("SVG", len(c.artwork()), "characters")


if __name__ == "__main__":
    main()
