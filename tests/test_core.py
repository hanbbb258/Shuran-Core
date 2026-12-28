import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree

from shuran_core import Companion

H = 3600


class CoreTest(unittest.TestCase):
    def setUp(self):
        self.t = H
        self.c = Companion("demo", clock=lambda: self.t)
        self.addCleanup(self.c.close)

    def test_opinion_separate(self):
        c = self.c
        c.record("1", "remember", key="颜色", value="蓝")
        c.record("2", "opinion", key="颜色", value="红")
        self.assertEqual(c.context()["memory"], {})
        self.assertEqual(c.context("颜色")["memory"], {"颜色": "蓝"})
        c.record("3", "forget", key="颜色")
        self.assertEqual(c.context("颜色")["memory"], {})
        self.assertEqual(c.context("颜色")["opinions"], {"颜色": "红"})

    def test_mood(self):
        c = self.c
        c.record("1", "feeling", key="开心", strength=0.8)
        self.t += 4 * H
        self.assertEqual(c.context()["mood"]["开心"], 0.4)
        self.t += 121 * H
        self.assertFalse(c.context()["mood"])

    def test_tail_and_repair(self):
        c = self.c
        c.record("1", "feeling", key="委屈", value="分歧", strength=0.8)
        self.t += 8 * H
        self.assertGreater(c.context()["mood"]["委屈"], 0.4)
        c.record("2", "feeling", key="释然", value="修复")
        self.assertEqual(c.context()["mood"], {"释然": 0.7})

    def test_duplicate_and_rollback(self):
        c = self.c
        with self.assertRaises(ValueError):
            c.record("1", "study", key="unknown")
        self.assertTrue(c.record("1", "study", key="音乐"))
        self.assertFalse(c.record("1", "study", key="绘画"))
        self.assertIsNone(c.artwork())
        score = c.context()["interests"]["音乐"]
        self.t += 24 * H
        self.assertLess(c.context()["interests"]["音乐"], score)

    def test_art_progress(self):
        c = self.c
        c.record("1", "study", key="绘画")
        first = c.artwork()
        c.record("2", "study", key="绘画")
        self.assertEqual(first, c.artwork())
        for i in (3, 4):
            self.t += 2 * H
            c.record(str(i), "study", key="绘画")
            ElementTree.fromstring(c.artwork())
        self.assertIn("倒影", c.context()["art"])

    def test_private_profiles_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "local.db"
            with Companion("a", db) as a:
                a.record("1", "remember", key="x", value="red")
            with Companion("b", db) as b:
                self.assertFalse(b.context("x")["memory"])
                self.assertTrue(b.record("1", "remember", key="x", value="blue"))
            with Companion("a", db) as a:
                self.assertEqual(a.context("x")["memory"], {"x": "red"})
                self.assertFalse(a.record("1", "inbound"))

    def test_concurrent_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"

            def post(_):
                with Companion("a", db) as c:
                    return c.record("once", "inbound")

            with ThreadPoolExecutor(4) as pool:
                self.assertEqual(sum(pool.map(post, range(12))), 1)

    def test_contact(self):
        c = self.c
        c.record("in", "inbound")
        self.t = 14 * H
        c.record("1", "study", key="绘画")
        self.assertIsNone(c.suggestion())
        self.assertIsNone(c.suggestion(enabled=True, muted=True))
        self.assertEqual(c.suggestion(enabled=True), c.context()["art"])
        c.record("sent", "contacted")
        self.t += 24 * H
        c.record("2", "study", key="绘画")
        self.assertIsNone(c.suggestion(enabled=True))

    def test_night_and_clock(self):
        c = self.c
        c.record("in", "inbound")
        self.t = 23 * H
        c.record("paint", "study", key="色彩")
        self.assertIsNone(c.suggestion(enabled=True))
        self.t = 10
        with self.assertRaises(ValueError):
            c.record("back", "inbound")
