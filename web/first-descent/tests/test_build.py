from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import build


class Bundle(unittest.TestCase):
    def test_artifact(self):
        html = build.render()
        self.assertEqual(html.count(b'data:image/webp;base64,'), 3)
        self.assertEqual(html.count(b'<script>'), 1)
        self.assertIn(b'Prototipo web', html)
        self.assertIn(b"connect-src 'none'", html)
        self.assertEqual(html, build.render())
        self.assertEqual(html, (build.OUT / 'index.html').read_bytes())

    def test_reject_extras_and_links(self):
        with TemporaryDirectory() as d, patch.object(build, 'OUT', Path(d)):
            extra = Path(d) / '.other'
            extra.touch()
            with self.assertRaises(ValueError):
                build.build()
            extra.unlink()
            (Path(d) / 'index.html').symlink_to(build.ROOT / 'src/page.html')
            with self.assertRaises(ValueError):
                build.build()
