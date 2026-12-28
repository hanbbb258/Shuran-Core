import tempfile
import unittest
from pathlib import Path

from shuran_core.chat import Chat
from shuran_core.model import ChatCompletions


class Model:
    def __init__(self):
        self.calls = []

    def complete(self, system, data):
        self.calls.append(dict(data))
        if "intent" not in data:
            return '{"intent":"倾听","mood":"担心"}'
        return "你接着说吧。"


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "app.db"
        self.t = 3600
        self.model = Model()
        self.app = self.create()

    def create(self, name="demo", model=None):
        a = Chat(name, self.path, clock=lambda: self.t, model=model)
        self.addCleanup(a.close)
        return a

    def test_recall(self):
        a = self.app
        a.ask("/remember 配色=蓝", "1")
        a.ask("/opinion 配色=红", "2")
        b = self.create()
        answer = b.ask("我的配色？", "3")
        self.assertIn("蓝", answer)
        self.assertIn("红", answer)
        self.assertFalse(self.create("other").state()["history"])
        b.ask("/forget 配色", "4")
        self.assertFalse(b.state()["history"])
        self.assertNotIn("蓝", b.ask("配色", "5"))
        self.assertNotIn("蓝", b.ask("配色", "3"))

    def test_selection(self):
        a = self.create(model=self.model)
        a.ask("/remember 食物=面包", "1")
        a.ask("/remember 果汁=梨汁", "2")
        a.ask("果汁", "3")
        a.ask("果汁", "3")
        self.assertEqual(a.calls(), 2)
        self.assertEqual(len(self.model.calls), 2)
        self.assertEqual(self.model.calls[-1]["context"]["memory"], {"果汁": "梨汁"})
        self.assertEqual(self.model.calls[-1]["intent"], "倾听")
        self.assertIn("担心", a.state()["mood"])

    def test_failure(self):
        a = self.create(model=self.model)

        def fail(*args):
            raise TimeoutError()

        self.model.complete = fail
        with self.assertRaises(TimeoutError):
            a.ask("hello", "a")
        with self.assertRaises(RuntimeError):
            a.ask("hello", "a")
        self.assertEqual(a.calls(), 1)
        self.assertFalse(a.state()["history"])

    def test_budget(self):
        a = self.create(model=self.model)
        a.limit = 2
        a.ask("hello", "1")
        with self.assertRaises(RuntimeError):
            a.ask("hi", "2")
        self.assertEqual(a.calls(), 2)
        self.t += 86400
        self.assertEqual(a.calls(), 0)

    def test_history(self):
        for i in range(10):
            self.app.ask(str(i), str(i))
        self.assertEqual(len(self.app.state()["history"]), 6)

    def test_tick(self):
        a = self.app
        self.assertTrue(a.tick())
        self.assertFalse(self.create().tick())
        first = a.c.artwork()
        self.t += 7200
        a.tick()
        self.assertNotEqual(a.c.artwork(), first)

    def test_no_repeat(self):
        a = self.app
        a.ask("hi", "in")
        self.t = 14 * 3600
        a.tick()
        self.assertTrue(a.offer())
        self.assertIsNone(a.offer())
        self.assertFalse(a.calls())

    def test_endpoint(self):
        with self.assertRaises(ValueError):
            ChatCompletions("http://example.invalid", "model", "fake")

    def test_fenced_plan(self):
        from shuran_core.chat import parse_plan

        fence = chr(96) * 3
        self.assertEqual(parse_plan(fence + "json\n{}\n" + fence), {})
        with self.assertRaises(TypeError):
            parse_plan("[]")


class InboxTest(unittest.IsolatedAsyncioTestCase):
    async def test_merge(self):
        import asyncio

        from shuran_core.inbox import Inbox

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "messages.db"
            box = Inbox(lambda: Chat(database=db), delay=0.01)
            a, b = await asyncio.gather(
                box.receive("1", "今天"), box.receive("2", "开心")
            )
            self.assertIsNone(a)
            self.assertTrue(b)
            self.assertIsNone(await box.receive("1", "今天"))
            c = Chat(database=db)
            try:
                self.assertEqual(c.state()["history"][0][0], "今天\n开心")
            finally:
                c.close()

    async def test_interruption(self):
        import asyncio
        import threading

        from shuran_core.inbox import Inbox

        ready = threading.Event()
        resume = threading.Event()

        class Delayed(Model):
            def complete(self, system, data):
                if data["message"] == "旧":
                    ready.set()
                    resume.wait(3)
                return super().complete(system, data)

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "messages.db"
            model = Delayed()
            box = Inbox(lambda: Chat(database=db, model=model), delay=0)
            first = asyncio.create_task(box.receive("a", "旧"))
            self.assertTrue(await asyncio.to_thread(ready.wait, 2))
            second = asyncio.create_task(box.receive("b", "新"))
            await asyncio.sleep(0.01)
            resume.set()
            self.assertIsNone(await first)
            self.assertTrue(await second)
            self.assertEqual(len(model.calls), 3)
            self.assertEqual(model.calls[-1]["recent"], [])
