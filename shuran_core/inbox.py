"""Optional async bridge for a single trusted private conversation."""

import asyncio
import hashlib
import json
from contextlib import closing


class Inbox:
    """Coalesce bursts and suppress stale replies. Factory must reopen the same file-backed Chat."""

    def __init__(self, factory, delay=0.45):
        self.factory = factory
        self.delay = delay
        self.pending = []
        self.generation = 0
        self.lock = asyncio.Lock()
        self.seen = {}

    async def receive(self, event_id, text):
        if (
            not isinstance(event_id, str)
            or not event_id
            or not isinstance(text, str)
            or not text.strip()
            or len(text) > 1600
        ):
            raise ValueError("invalid message")
        if text.strip().startswith("/"):
            raise ValueError("Handle commands separately")
        if event_id in self.seen:
            return None
        if sum(len(t) + 1 for _, t in self.pending) + len(text) > 1600:
            raise ValueError("burst too long")
        self.seen[event_id] = None
        if len(self.seen) > 4096:
            self.seen.pop(next(iter(self.seen)))
        self.generation += 1
        current = self.generation
        self.pending.append((event_id, text))
        await asyncio.sleep(self.delay)
        async with self.lock:
            if current != self.generation:
                return None
            batch, self.pending = self.pending, []
            identity = hashlib.sha256(
                json.dumps([k for k, _ in batch]).encode()
            ).hexdigest()

            def reply():
                with closing(self.factory()) as app:
                    return app.ask(
                        "\n".join(s for _, s in batch),
                        identity,
                        valid=lambda: current == self.generation,
                    )

            answer = await asyncio.to_thread(reply)
            return answer if current == self.generation else None
