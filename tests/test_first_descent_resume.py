"""Simulated logs and save bytes only, never Unreal evidence."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from test_campaign_resume import fixture, qa


def full_pair():
    first = fixture().splitlines(keepends=True)
    first[-1:-1] = [
        b"EIDOLON_QA event=map name=AbyssFloor001 chapter=2 cursor=1 objective=abyss_floor_1\n",
        *(f"EIDOLON_CHECKPOINT operation=written chapter=2 cursor={i} revision=0\n".encode() for i in range(2, 6)),
        b"EIDOLON_QA event=map name=ValdrisPrologue chapter=2 cursor=5 objective=dormitory_night\n",
        b"EIDOLON_QA event=move map=ValdrisPrologue cm=151\n",
        b"EIDOLON_CHECKPOINT operation=written chapter=2 cursor=6 revision=0\n",
        b"EIDOLON_CHECKPOINT operation=written chapter=3 cursor=7 revision=1\n",
        b"EIDOLON_QA event=completed objective=noah_reveal chapter=3 cursor=7\n",
    ]
    second = fixture(True).replace(b"chapter=2 cursor=1", b"chapter=3 cursor=7").replace(
        b"revision=0", b"revision=1").replace(b"abyss_floor_1", b"meet_riven")
    return b"".join(first), second


def saves(root):
    paths = []
    for folder in ("before", "after"):
        path = root / folder / ("EidolonQA_" + "c"*32 + ".sav")
        path.parent.mkdir()
        path.write_bytes(b"synthetic checkpoint bytes")
        paths.append(path)
    return paths


class FullRoute(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.before, self.after = saves(Path(tmp.name))

    def verify(self, *logs):
        return qa.check(*logs, first_descent=True, before=self.before, after=self.after)

    def test_receipt_requires_human_review(self):
        first, second = full_pair()
        result = self.verify(first, second)
        self.assertEqual(result["checkpoint_sha256"], sha256(self.before.read_bytes()).hexdigest())
        self.assertEqual(result["completed"], "noah_reveal")
        self.assertEqual(result["restored"]["objective"], "meet_riven")
        self.assertEqual(result["playtest"], "pending human review")
        self.assertNotIn("c"*32, str(result))
        self.verify(first.replace(b"EIDOLON_QA event=move map=ValdrisPrologue cm=151\n", b""), second)

    def test_every_mandatory_event_required_once_in_order(self):
        first, second = full_pair()
        with self.assertRaises(ValueError):
            self.verify(fixture(), fixture(True))
        for index, log in enumerate((first, second)):
            rows = log.splitlines(keepends=True)
            for i, row in enumerate(rows):
                if b"cm=151" in row:
                    continue
                for repl in (b"", row * 2):
                    logs = [first, second]
                    logs[index] = log.replace(row, repl)
                    with self.subTest(index=index, i=i, copies=bool(repl)), self.assertRaises(ValueError):
                        self.verify(*logs)
        for old, new in [(b"AbyssFloor001", b"Arena"), (b"dormitory_night", b"noah_reveal"),
                         (b"cursor=5 revision=0", b"cursor=6 revision=0"),
                         (b"EIDOLON_CHECKPOINT operation=written", b"EIDOLON_QA event=written")]:
            with self.assertRaises(ValueError):
                self.verify(first.replace(old, new), second)
        for old, new in [(b"ValdrisPrologue", b"Arena"), (b"chapter=3", b"chapter=2"),
                         (b"cursor=7", b"cursor=6"), (b"revision=1", b"revision=2"),
                         (b"meet_riven", b"abyss_floor_1"), (b"pid=202", b"pid=101")]:
            with self.assertRaises(ValueError):
                self.verify(first, second.replace(old, new))

    def test_no_second_run_or_different_slot(self):
        first, second = full_pair()
        with self.assertRaises(ValueError):
            self.verify(first, b"")
        with self.assertRaises(ValueError):
            qa.check(first, second, first_descent=True)
        for data in (b"", b"changed"):
            self.after.write_bytes(data)
            with self.assertRaises(ValueError):
                self.verify(first, second)
        self.after = self.before
        with self.assertRaises(ValueError):
            self.verify(first, second)
        self.after = self.before.with_name("EidolonAuthoredCampaign01.sav")
        self.after.write_bytes(self.before.read_bytes())
        with self.assertRaises(ValueError):
            self.verify(first, second)


if __name__ == "__main__":
    unittest.main()
