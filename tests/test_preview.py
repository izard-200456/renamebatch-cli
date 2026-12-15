import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.renamebatch import main


class PreviewTest(unittest.TestCase):
    def test_preview_does_not_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.txt').write_text('x', encoding='utf-8')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([str(root), '--prefix', 'trip-'])
            self.assertEqual(code, 0)
            self.assertTrue((root / 'a.txt').exists())
            self.assertIn('a.txt -> trip-001.txt', out.getvalue())
