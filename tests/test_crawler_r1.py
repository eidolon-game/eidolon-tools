"""Only a tiny local Git fixture is patched. The real master is read without writes."""
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_crawler_r1 as r1


class CrawlerHandoff(unittest.TestCase):
    def test_scan_current_master(self):
        data = r1.read_verified(r1.ROOT / r1.MASTER, r1.MASTER_SHA256)
        scan = r1.inspect_glb(data)
        self.assertEqual((scan["normal_mapped"], scan["missing"]), (174, 93))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            r1.read_verified(r1.ROOT / r1.MASTER, "0"*64)
        # Corrupt the first existing tangent in memory, without changing the GLB on disk.
        length = struct.unpack_from("<I", data, 12)[0]
        doc = json.loads(data[20:20+length])
        acc = doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["TANGENT"]]
        pos = 28 + length + doc["bufferViews"][acc["bufferView"]]["byteOffset"] + acc.get("byteOffset", 0)
        corrupt = bytearray(data)
        struct.pack_into("<f", corrupt, pos, float("nan"))
        with self.assertRaisesRegex(ValueError, "invalid tangent"):
            r1.inspect_glb(corrupt)

    def test_dry_run_no_write_and_wrong_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            def git(*args):
                return r1.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                              "-c", "commit.gpgsign=false", *args, cwd=repo)
            def commit(path, content):
                (repo / path).write_text(content)
                git("add", path)
                git("commit", "-qm", "fixture")
                return git("rev-parse", "HEAD").decode().strip()
            git("init", "-q")
            base = commit("model.txt", "base\n")
            revision = commit("model.txt", "candidate\n")
            patch = git("format-patch", "--stdout", "-1")
            git("switch", "--quiet", "--detach", base)
            staging = commit("staging.txt", "preserved\n")
            def dry(patch_data=patch, parent=base, files=("model.txt",)):
                return r1.check_patch(patch_data, parent, files, repo=repo, source=base, revision=revision)
            self.assertTrue(dry()["commit_checked"])
            self.assertEqual(git("rev-parse", "HEAD").decode().strip(), staging)
            self.assertEqual(git("status", "--porcelain"), b"")
            self.assertEqual((repo / "model.txt").read_text(), "base\n")
            with self.assertRaisesRegex(ValueError, "base"):
                dry(parent=staging)
            with self.assertRaisesRegex(ValueError, "header"):
                dry(patch.replace(revision.encode(), b"f"*40))
            with self.assertRaisesRegex(ValueError, "paths"):
                dry(files=("other.txt",))
            with self.assertRaisesRegex(ValueError, "reconstruct"):
                dry(patch.replace(b"+candidate", b"+replacement"))
            commit("model.txt", "overlapping work\n")
            with self.assertRaises(subprocess.CalledProcessError):
                dry()
