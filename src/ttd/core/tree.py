from dataclasses import dataclass

from ttd import ttd_core


class TreeScanError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class TreeEntry:
    name: str
    depth: int
    is_directory: bool


def scan_tree(path: str, ignore_residuais: bool) -> tuple[TreeEntry, ...]:
    try:
        rows = ttd_core.scan_tree(path, ignore_residuais)
    except (OSError, ValueError) as error:
        raise TreeScanError(str(error)) from error

    return tuple(
        TreeEntry(name=name, depth=depth, is_directory=is_directory)
        for name, depth, is_directory in rows
    )
