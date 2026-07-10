'''Plan and apply numbered batch renames for a directory.'''
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class PlanItem:
    source: Path
    target: Path


@dataclass
class RenamePlan:
    root: Path
    prefix: str
    start: int
    width: int
    items: list[PlanItem] = field(default_factory=list)
    skipped: list[tuple[Path, str]] = field(default_factory=list)

    def collisions(self) -> list[str]:
        seen: set[str] = set()
        duplicates: list[str] = []
        for item in self.items:
            key = str(item.target).casefold()
            if key in seen:
                duplicates.append(str(item.target))
            seen.add(key)
        return duplicates

    def existing_targets(self) -> list[str]:
        return [str(item.target) for item in self.items if item.target.exists()]

    def is_safe(self) -> bool:
        return not self.collisions() and not self.existing_targets()

    def preview(self) -> list[str]:
        lines = [
            f'{item.source.name} -> {item.target.name}' for item in self.items
        ]
        lines.extend(f'skip {path.name}: {reason}' for path, reason in self.skipped)
        return lines


def _validate_prefix(prefix: str) -> str:
    if not prefix:
        raise ValueError('prefix cannot be empty')
    if '/' in prefix:
        raise ValueError('prefix cannot contain path separators')
    return prefix


def _validate_numbering(start: int, width: int) -> None:
    if start < 0:
        raise ValueError('start must be zero or greater')
    if not 1 <= width <= 9:
        raise ValueError('width must be between 1 and 9')


def _iter_files(root: Path, recursive: bool) -> list[Path]:
    if not root.is_dir():
        raise ValueError(f'not a directory: {root}')
    pattern = '**/*' if recursive else '*'
    return sorted(
        (path for path in root.glob(pattern) if path.is_file()),
        key=lambda path: str(path).casefold(),
    )


def build_plan(
    root: Path,
    prefix: str = 'file-',
    start: int = 1,
    width: int = 3,
    ext: str | None = None,
    recursive: bool = False,
) -> RenamePlan:
    prefix = _validate_prefix(prefix)
    _validate_numbering(start, width)
    wanted = ext.casefold() if ext else None
    plan = RenamePlan(root=root, prefix=prefix, start=start, width=width)
    number = start
    for path in _iter_files(root, recursive):
        if wanted and path.suffix.casefold() != wanted:
            plan.skipped.append((path, 'extension filter'))
            continue
        target = path.with_name(f'{prefix}{number:0{width}d}{path.suffix}')
        plan.items.append(PlanItem(source=path, target=target))
        number += 1
    return plan


def apply_plan(plan: RenamePlan) -> int:
    if not plan.is_safe():
        raise RuntimeError('refusing to apply an unsafe plan')
    count = 0
    for item in plan.items:
        item.source.rename(item.target)
        count += 1
    return count


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='renamebatch',
        description='Preview or apply numbered batch renames.',
    )
    parser.add_argument('root', type=Path, help='directory containing files')
    parser.add_argument('--prefix', default='file-', help='new filename prefix')
    parser.add_argument('--start', type=int, default=1, help='first number')
    parser.add_argument('--width', type=int, default=3, help='zero-pad width')
    parser.add_argument('--ext', default=None, help='only files with this suffix')
    parser.add_argument('--recursive', action='store_true', help='walk subfolders')
    parser.add_argument(
        '--apply',
        action='store_true',
        help='rename files; without this flag only a preview is printed',
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        plan = build_plan(
            args.root,
            prefix=args.prefix,
            start=args.start,
            width=args.width,
            ext=args.ext,
            recursive=args.recursive,
        )
    except ValueError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2

    for line in plan.preview():
        print(line)

    if not plan.items:
        print('no matching files')
        return 0

    if not plan.is_safe():
        for target in plan.existing_targets():
            print(f'target exists: {target}', file=sys.stderr)
        for target in plan.collisions():
            print(f'duplicate target: {target}', file=sys.stderr)
        return 1

    if not args.apply:
        print(f'dry run: {len(plan.items)} file(s) would be renamed')
        return 0

    count = apply_plan(plan)
    print(f'renamed {count} file(s)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
