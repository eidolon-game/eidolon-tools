"""Synthetic logs exercise the checker, never evidence of a game session."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_campaign_resume as qa


def fixture(restart=False):
    pid = 202 if restart else 101
    run = ("b" if restart else "a") * 32
    identity = f"profile={'c'*32} run={run} pid={pid}"
    lines = [f"EIDOLON_QA event=start {identity} ticks={pid}",
             f"EIDOLON_QA event=slot occupied={int(restart)}"]
    if not restart:
        lines += ["EIDOLON_QA event=map name=ValdrisPrologue chapter=1 cursor=0 objective=veyr_farewell",
                  "EIDOLON_CHECKPOINT operation=written chapter=2 cursor=0 revision=0",
                  "EIDOLON_QA event=move map=ValdrisPrologue cm=103",
                  "EIDOLON_CHECKPOINT operation=written chapter=2 cursor=1 revision=0",
                  "EIDOLON_QA event=completed objective=guild_register chapter=2 cursor=1"]
    else:
        lines += ["EIDOLON_CHECKPOINT operation=loaded chapter=2 cursor=1 revision=0",
                  "EIDOLON_QA event=map name=ValdrisPrologue chapter=2 cursor=1 objective=abyss_floor_1"]
    lines += [f"EIDOLON_QA event=stop {identity} ticks={pid+20}"]
    return "".join(f"[00]LogTemp: Display: {line}\n" for line in lines).encode()


class ResumeProbe(unittest.TestCase):
    def test_command_reports_human_gate_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ("a.log", "b.log", "synthetic.zip")]
            for path, data in zip(paths, (fixture(), fixture(True), b"package checksum fixture")):
                path.write_bytes(data)
            args = ["check_campaign_resume.py", str(paths[0]), str(paths[1]), "--package", str(paths[2]),
                    "--commit", "e"*40]
            with patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()) as stdout:
                qa.main()
            output = json.loads(stdout.getvalue())
            self.assertEqual(output["net_movement_cm"], 103)
            self.assertEqual(output["playtest"], "pending human review")
            self.assertNotIn(tmp, str(output))
            self.assertNotIn("c"*32, str(output))

    def test_smoke_only_or_invalid_first_run(self):
        for old, new in [(b"occupied=0", b"occupied=1"), (b"ValdrisPrologue", b"Arena"),
                         (b"cm=103", b"cm=0"), (b"cm=103", b"cm=9000"), (b"move", b"screen_changed"),
                         (b"completed", b"watch"), (b"guild_register", b"noah_reveal"),
                         (b"operation=written", b"operation=write_failed"), (b"event=stop", b"event=idle")]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                qa.check(fixture().replace(old, new), fixture(True))
        with self.assertRaises(ValueError):
            qa.check(b"ValdrisPrologue LogLoad: Took 1s\n", fixture(True))

    def test_restart_must_match_the_same_profile_and_checkpoint(self):
        for old, new in [(b"pid=202", b"pid=101"), (b"b"*32, b"a"*32), (b"c"*32, b"e"*32),
                         (b"ticks=202", b"ticks=120"), (b"occupied=1", b"occupied=0"),
                         (b"loaded", b"written"), (b"chapter=2", b"chapter=3"), (b"cursor=1", b"cursor=0"),
                         (b"revision=0", b"revision=1"), (b"abyss_floor_1", b"guild_register")]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                qa.check(fixture(), fixture(True).replace(old, new))
        for bad in (b"", fixture(True)*2, fixture(True)+b"Fatal error!"):
            with self.assertRaises(ValueError):
                qa.check(fixture(), bad)
