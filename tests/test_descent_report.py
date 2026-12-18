"""Synthetic parser fixtures only. Never pass fixture output off as a UE run."""
from pathlib import Path
import sys
import tempfile
import unittest
import json
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import report_first_descent as qa


def simulated(d=140,s=60,a=0):
    return "EIDOLON Crawler rig bound fixture\n"+"".join(
        f"EIDOLON_VIEW t={i/60:.4f} rig=1 reach={d} shoulder={s} distance={d} clip={i/60:.4f} "
        f"body=1 aid={a} hidden={a} wall=0 frame=1 u=750 v=400 w=1920 h=1080 eye=.. rot=..\n" for i in range(70))


class Capture(unittest.TestCase):
    def test_matrix(self):
        with tempfile.TemporaryDirectory() as out:
            folder=Path(out)
            for d,s,a in qa.REQUIRED:
                (folder/f"{d}-{s}-{a}.log").write_text(simulated(d,s,a))
            self.assertEqual(len(qa.collect(folder)["trials"]),12)
            (folder/"new.log").write_text(simulated())
            with self.assertRaisesRegex(ValueError,"Duplicate"):
                qa.collect(folder)

    def test_rejections(self):
        lines=simulated()
        for change in ("",lines+simulated(190),lines.replace("rig=1","rig=0"),lines.replace("u=750","u=nan"),
                       lines.replace("hidden=0","hidden=1"),lines.replace("distance=140","distance=80"),
                       lines.replace("EIDOLON Crawler","unbound"),lines[:640]):
            with self.assertRaises(ValueError):
                qa.trial(change.splitlines())
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaisesRegex(ValueError,"Missing trials"):
                qa.collect(Path(out))

    def test_candidate(self):
        with tempfile.TemporaryDirectory() as out:
            base=Path(out)
            rig=base/"rig"
            rig.write_bytes(b"fixture")
            rev="a"*40
            archive=base/f"Eidolon-Campaign-Prototype-Win64-{rev}.zip"
            maps=base/"authored-maps.json"
            maps.write_text(json.dumps(dict(startup_map=qa.START,maps=[qa.START]+[
                f"/Game/Eidolon/Maps/AbyssFloor{i:03d}" for i in range(1,22)])))
            with ZipFile(archive,"w") as package:
                package.writestr("Eidolon.exe",b"fixture")
                package.writestr(qa.LAUNCH,f"Eidolon.exe {qa.START} -EidolonAuthoredCampaign")
            data=dict(archive=archive.name,platform="Win64",configuration="Development",
                      commit=rev,map=qa.START,launcher=qa.LAUNCH,cook_input_manifest=maps.name,
                      crawler_rig_requested=True,engine=dict(MajorVersion=5,MinorVersion=6),
                      automationTestsPassed=1,sha256=qa.digest(archive),cook_input_sha256=qa.digest(maps),
                      crawler_glb_sha256=qa.digest(rig))
            manifest=base/"manifest.json"
            manifest.write_text(json.dumps(data))
            self.assertEqual(qa.delivery(base,rev,rig),data["sha256"])
            for k,v in (("commit","b"*40),("map","Arena"),("crawler_rig_requested",False),("sha256","wrong"),
                        ("engine",dict(MajorVersion=5,MinorVersion=8))):
                manifest.write_text(json.dumps({**data,k:v}))
                with self.assertRaises(ValueError):
                    qa.delivery(base,rev,rig)
