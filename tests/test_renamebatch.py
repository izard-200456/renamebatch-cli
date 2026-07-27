import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from src.renamebatch import apply_plan, build_plan, main, parse_args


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

    def test_start_and_width_are_applied(self):
        self.touch('a.txt')
        plan = build_plan(self.root, prefix='trip-', start=7, width=2)
        self.assertEqual(plan.items[0].target.name, 'trip-07.txt')

    def test_extension_filter_records_skips(self):
        self.touch('a.jpg')
        self.touch('b.png')
        plan = build_plan(self.root, ext='.jpg')
        self.assertEqual(len(plan.items), 1)
        self.assertEqual(len(plan.skipped), 1)

    def test_recursive_plan_includes_nested_files(self):
        self.touch('top.txt')
        self.touch('nested/inner.txt')
        plan = build_plan(self.root, recursive=True)
        self.assertEqual(len(plan.items), 2)

    def test_apply_renames_files(self):
        self.touch('a.txt')
        plan = build_plan(self.root, prefix='trip-', start=7, width=2)
        count = apply_plan(plan)
        self.assertEqual(count, 1)
        self.assertTrue((self.root / 'trip-07.txt').exists())

    def test_existing_target_makes_plan_unsafe(self):
        self.touch('a.txt')
        self.touch('file-001.txt')
        plan = build_plan(self.root)
        self.assertFalse(plan.is_safe())
        with self.assertRaises(RuntimeError):
            apply_plan(plan)


class CliTest(unittest.TestCase):
    def test_parse_args_defaults(self):
        args = parse_args(['photos'])
        self.assertEqual(args.prefix, 'file-')
        self.assertFalse(args.apply)

    def test_main_preview_leaves_files_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.txt').write_text('x', encoding='utf-8')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([str(root), '--prefix', 'trip-'])
            self.assertEqual(code, 0)
            self.assertTrue((root / 'a.txt').exists())
            self.assertIn('a.txt -> trip-001.txt', out.getvalue())

    def test_main_rejects_bad_width(self):
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with redirect_stderr(err):
                code = main([tmp, '--width', '0'])
            self.assertEqual(code, 2)
