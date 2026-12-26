from pathlib import Path
from typing import Final

from ttd.core.config import Config
from ttd.core.tree import TreeEntry

DIRECTORY_ICON: Final[str] = "\uf07b"
FILE_ICON: Final[str] = "\uf15b"
DIRECTORY_COLOR: Final[str] = "\033[36m"
FILE_COLOR: Final[str] = "\033[32m"
COLOR_RESET: Final[str] = "\033[0m"
EXTENSION_ICONS: Final[dict[str, str]] = {
    ".py": "\uf17c",
    ".pyw": "\uf17c",
    ".pyi": "\uf17c",
    ".rs": "\uf170",
    ".js": "\uf179",
    ".mjs": "\uf179",
    ".cjs": "\uf179",
    ".ts": "\uf17b",
    ".tsx": "\uf17b",
    ".mts": "\uf17b",
    ".cts": "\uf17b",
    ".java": "\uf17b",
    ".html": "\uf17a",
    ".htm": "\uf17a",
    ".css": "\uf17a",
    ".json": "\uf15c",
    ".md": "\uf0f6",
    ".markdown": "\uf0f6",
    ".rst": "\uf0f6",
    ".txt": "\uf0f6",
    ".csv": "\uf0f6",
    ".toml": "\uf0f6",
    ".yaml": "\uf0f6",
    ".yml": "\uf0f6",
    ".sh": "\uf120",
    ".bash": "\uf120",
    ".zsh": "\uf120",
    ".git": "\uf1d3",
    ".png": "\uf03e",
    ".jpg": "\uf03e",
    ".jpeg": "\uf03e",
    ".gif": "\uf03e",
    ".svg": "\uf03e",
    ".webp": "\uf03e",
    ".zip": "\uf011",
    ".tar": "\uf011",
    ".gz": "\uf011",
    ".xz": "\uf011",
    ".7z": "\uf011",
}


def icon_for(entry: TreeEntry) -> str:
    if entry.is_directory:
        return DIRECTORY_ICON
    extension = Path(entry.name).suffix.casefold()
    return EXTENSION_ICONS.get(extension, FILE_ICON)


def build_relations(
    entries: tuple[TreeEntry, ...],
) -> tuple[list[int], list[bool]]:
    parents: list[int] = []
    has_next: list[bool] = [False] * len(entries)
    parent_stack: list[int] = []
    last_child: list[int] = [-1] * len(entries)

    for index, entry in enumerate(entries):
        depth = entry.depth
        if depth == 0:
            parents.append(-1)
            parent_stack = [index]
            continue

        if depth <= len(parent_stack):
            parent = parent_stack[depth - 1]
        elif parent_stack:
            parent = parent_stack[-1]
        else:
            parent = -1

        parents.append(parent)
        if parent >= 0:
            previous = last_child[parent]
            if previous >= 0:
                has_next[previous] = True
            last_child[parent] = index

        del parent_stack[depth:]
        parent_stack.append(index)

    return parents, has_next


def styled_label(entry: TreeEntry, config: Config, icon: str) -> str:
    label = f"{icon}{entry.name}"
    if not config.color:
        return label
    color = DIRECTORY_COLOR if entry.is_directory else FILE_COLOR
    return f"{color}{label}{COLOR_RESET}"


def format_tree(
    entries: tuple[TreeEntry, ...], config: Config, limit: int | None = None
) -> str:
    lines: list[str] = []
    parents, has_next = build_relations(entries)
    node_stack: list[int] = []

    for index, entry in enumerate(entries):
        if limit is not None and index >= limit:
            break

        depth = entry.depth
        if depth == 0:
            node_stack = [index]
        else:
            del node_stack[depth:]
            parent = parents[index]
            if not node_stack or node_stack[-1] != parent:
                chain: list[int] = []
                cursor = parent
                while cursor >= 0:
                    chain.append(cursor)
                    cursor = parents[cursor]
                chain.reverse()
                node_stack = chain
            node_stack.append(index)

        prefix = "".join(
            "│   " if has_next[node] else "    " for node in node_stack[1:depth]
        )
        if depth == 0:
            connector = ""
        elif has_next[index]:
            connector = "├── "
        else:
            connector = "└── "

        icon = ""
        if config.icons:
            icon = icon_for(entry) + " "
        label = styled_label(entry, config, icon)
        lines.append(f"{prefix}{connector}{label}")

    return "\n".join(lines)
