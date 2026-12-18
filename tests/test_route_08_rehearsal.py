"""Synthetic Git trees only. The producer's patches remain separate inputs."""
import contextlib
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_route_08 as dry


class Rehearsal(unittest.TestCase):
    def test_fixture_tree_hooks_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            def git(*args):
                return dry.git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", *args)
            def commit(name, value):
                (repo / name).write_text(value)
                git("add", name)
                git("commit", "-qm", "fixture")
                return git("rev-parse", "HEAD")
            git("init", "-q")
            base = commit("entry.txt", "base\n")
            module = commit("new.txt", "module\n")
            combined = commit("entry.txt", "combined\n")
            tree = git("write-tree")
            inputs = [(git("diff", a, b)+"\n").encode() for a, b in ((base, module), (module, combined))]
            git("switch", "-q", "--detach", base)
            conflict = commit("entry.txt", "independent edits\n")
            with patch.multiple(dry, BASE=base, TREE=tree, HOOKS={"entry.txt"}), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(subprocess.CalledProcessError):
                    dry.rehearse(repo, conflict, inputs)
                self.assertEqual((repo / "entry.txt").read_text(), "independent edits\n")
                # The checked module stays staged only in this throwaway fixture.
                git("restore", "--staged", "--worktree", "new.txt")
                git("switch", "-q", "--detach", base)
                with patch.object(dry, "TREE", "0"*40), self.assertRaisesRegex(ValueError, "producer"):
                    dry.rehearse(repo, base, inputs)
                self.assertEqual(git("status", "--porcelain"), "")
                dry.rehearse(repo, base, inputs)
                self.assertEqual(git("write-tree"), tree)

    def test_patch_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "patch").mkdir()
            names = ["patch/01-moduli-game.patch", "patch/02-innesti-game.patch"]
            for name in names:
                (root / name).write_bytes(b"fixture")
            digest = hashlib.sha256(b"fixture").hexdigest()
            (root / "SHA256SUMS").write_text("".join(f"{digest}  {name}\n" for name in names))
            self.assertEqual(dry.patches(root), [b"fixture"]*2)
            (root / names[1]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Unverified"):
                dry.patches(root)
