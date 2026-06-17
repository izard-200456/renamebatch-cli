'''Plan numbered batch renames.'''
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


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
