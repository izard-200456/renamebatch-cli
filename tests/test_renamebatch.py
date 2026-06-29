import tempfile
import unittest
from pathlib import Path

from src.renamebatch import apply_plan, build_plan


class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def touch(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding='utf-8')
        return path

    def test_default_plan_sorts_and_pads(self):
        self.touch('b.txt')
        self.touch('a.txt')
        plan = build_plan(self.root)
        self.assertEqual(
            [item.target.name for item in plan.items],
            ['file-001.txt', 'file-002.txt'],
        )

    def test_apply_renames_files(self):
        self.touch('a.txt')
        plan = build_plan(self.root, prefix='trip-', start=7, width=2)
        count = apply_plan(plan)
        self.assertEqual(count, 1)
        self.assertTrue((self.root / 'trip-07.txt').exists())
