"""Small, synchronous event processor. Each instance belongs to one profile."""

import json
import math
import sqlite3
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from . import affect, interests, studio


def _text(value, length=100):
    if not isinstance(value, str) or not value.strip() or len(value) > length:
        raise ValueError(f"expected 1–{length} characters")
    return value


def _mix(state, now):
    peaks = {}
    for item in state.get("feelings", []):
        value = affect.energy(item, now)
        label = item["mood"]
        if value >= 0.05 and value > peaks.get(label, (None, 0))[1]:
            peaks[label] = (label, value, item["cause"])
    return sorted(peaks.values(), key=lambda x: -x[1])


class Companion:
    """Use one connection per thread. A profile is a namespace, not authentication."""

    def __init__(
        self,
        profile: str,
        database: str | Path = ":memory:",
        *,
        clock: Callable[[], float] = time.time,
    ):
        self.profile = _text(profile)
        self.clock = clock
        self.db = sqlite3.connect(database, timeout=5)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS profiles(profile TEXT PRIMARY KEY, state TEXT NOT NULL)"
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS receipts(profile TEXT, event TEXT, PRIMARY KEY(profile,event))"
        )

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _state(self):
        row = self.db.execute(
            "SELECT state FROM profiles WHERE profile=?", (self.profile,)
        ).fetchone()
        return json.loads(row[0]) if row else {}

    def _now(self):
        now = float(self.clock())
        if not math.isfinite(now) or not 0 <= now < 253402214400:
            raise ValueError("invalid timestamp")
        return now

    def record(
        self,
        event_id: str,
        kind: str,
        *,
        key: str = "",
        value: str = "",
        strength: float = 0.7,
        scheduled: bool = False,
    ) -> bool:
        """Commit one trusted event. Return False for a previously committed ID."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if not self.db.execute(
                "INSERT OR IGNORE INTO receipts VALUES(?,?)",
                (self.profile, _text(event_id)),
            ).rowcount:
                return False
            s = self._state()
            now = self._now()
            if now < s.get("updated", 0):
                raise ValueError("clock moved backwards")
            if kind == "inbound":
                s["last"] = {"ts": now}
                s["unanswered"] = False
            elif kind == "contacted":
                s["unanswered"] = True
                s["sent_at"] = now
            elif kind in ("remember", "opinion"):
                s.setdefault(kind, {})[_text(key)] = _text(value, 500)
                s.setdefault("dates", {}).setdefault(kind, {})[key] = now
            elif kind == "forget":
                s.setdefault("remember", {}).pop(_text(key), None)
                s.get("dates", {}).get("remember", {}).pop(key, None)
            elif kind == "feeling":
                if key not in affect.HALF or not 0 <= strength <= 1:
                    raise ValueError("invalid feeling")
                if value and value not in affect.TAIL:
                    raise ValueError("unknown cause")
                if value == "修复":
                    for old in s.get("feelings", []):
                        if old["cause"] == "分歧":
                            old["resolved"] = True
                item = {"t": now, "mood": key, "cause": value, "strength": strength}
                s["feelings"] = (s.get("feelings", []) + [item])[-32:]
            elif kind == "study":
                if key not in interests.SHARE_TOPICS:
                    raise ValueError("unknown topic")
                if scheduled:
                    s["schedule"] = {
                        "index": s.get("schedule", {}).get("index", 0) + 1,
                        "ts": now,
                    }
                interests.record(s, key, now, event_id)
                studio.advance(s, key, now, event_id, _mix(s, now))
            else:
                raise ValueError("unknown event")
            s["updated"] = now
            self.db.execute(
                "INSERT OR REPLACE INTO profiles VALUES(?,?)",
                (self.profile, json.dumps(s, ensure_ascii=False)),
            )
        return True

    def context(self, *keys: str) -> dict:
        """Return selected facts, independent opinions, emotions and current art."""
        s = self._state()
        now = self._now()

        def selected(field):
            return {k: s[field][k] for k in keys if k in s.get(field, {})}

        return {
            "memory": selected("remember"),
            "opinions": selected("opinion"),
            "mood": {label: v for label, v, _ in _mix(s, now)},
            "interests": interests.rank(s, now),
            "art": s.get("sketchbook", {}).get("detail"),
        }

    def artwork(self) -> str | None:
        piece = self._state().get("sketchbook", {}).get("piece")
        return studio.svg(piece) if piece else None

    def suggestion(
        self, *, enabled=False, muted=False, zone=timezone.utc
    ) -> str | None:
        """Return a topic only. The host owns scheduling, consent and delivery."""
        if enabled is not True or muted:
            return None
        s = self._state()
        now = self._now()
        if not 9 <= datetime.fromtimestamp(now, zone).hour < 22:
            return None
        last = s.get("last", {}).get("ts")
        art = s.get("sketchbook", {})
        if (
            last is None
            or not 0 <= now - last < 86400
            or now - s.get("sent_at", -86400) < 86400
        ):
            return None
        if not last < art.get("ts", -1) <= now or now - art["ts"] >= 3600:
            return None
        if affect.contact(s, now, _mix(s, now))["decision"] == "可以考虑":
            return art["detail"]
        return None
