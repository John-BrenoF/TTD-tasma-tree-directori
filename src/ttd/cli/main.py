import sys
from collections.abc import Sequence
from pathlib import Path

from ttd import __version__
from ttd.cli.formatter import format_tree
from ttd.cli.parser import (
    ColorConfigRequest,
    IconsConfigRequest,
    IgnoreConfigRequest,
    LimitRequest,
    Request,
    VersionRequest,
    parse_args,
)
from ttd.core.config import ConfigError, IgnoreConfig, load_config, save_config
from ttd.core.tree import TreeScanError, scan_tree

VERSION_ART = "\n".join(
    (
        "TTD - tasma tree diretorios⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⠀⢀⡴⢲⡄⠀⠀⠀⢀⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⢀⡞⠀⠀⡇⠀⢀⡴⠋⠁⢸⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⣸⠁⠀⠀⡇⣠⠟⠀⠀⠀⣼⣠⣤⣤⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⣿⠀⢠⢤⡿⠃⣀⠀⢀⡞⠉⠁⠀⠀⠈⠙⠶⡄⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⣻⣰⡏⣼⢁⡴⠋⣰⠋⠀⠀⠀⠀⠀⠀⠀⠀⠹⡄⣀⡀⠀⠀⠀⠀",
        "  ⠀⠀⠀⢀⡾⠋⠉⠁⠀⠙⠁⠞⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢹⡈⢷⠀⠀⠀⠀",
        "  ⠀⠀⠀⣼⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠄⠀⠀⠀⠀⠀⠀⠀⢀⣧⡾⠁⠀⠀⠀",
        "  ⠀⠀⠀⡏⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠄⠀⠀⠀⠀⠀⠀⠀⣾⠃⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⣹⡄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⠁⠀⠀⡀⠀⠀⢰⡾⠋⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⢻⡇⣀⡀⠀⠺⣿⠇⠀⣀⣤⣄⣀⣠⣬⣥⣤⠾⠛⠁⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠉⠛⠓⠂⠤⠤⠖⠊⠉⠉⠉⠉⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀",
        "  ⠀⠀⠀⠀⠀⠀⠀versio x.x.x",
    )
)


def colorize_art(art: str) -> str:
    lines = art.splitlines()
    last_index = max(len(lines) - 1, 1)
    colored_lines: list[str] = []
    for index, line in enumerate(lines):
        ratio = index / last_index
        red = round(60 + 110 * ratio)
        green = round(80 - 20 * ratio)
        colored_lines.append(f"\033[38;2;{red};{green};255m{line}\033[0m")
    return "\n".join(colored_lines)


def apply_config(
    request: IconsConfigRequest | IgnoreConfigRequest | ColorConfigRequest,
) -> None:
    config = load_config()
    if isinstance(request, IconsConfigRequest):
        config = type(config)(
            icons=request.icons,
            ignore=config.ignore,
            color=config.color,
        )
    elif isinstance(request, IgnoreConfigRequest):
        config = type(config)(
            icons=config.icons,
            ignore=IgnoreConfig(residuais=request.residuais),
            color=config.color,
        )
    else:
        config = type(config)(
            icons=config.icons,
            ignore=config.ignore,
            color=request.color,
        )
    save_config(config)


def run(arguments: Sequence[str] | None = None) -> int:
    try:
        request: Request = parse_args(arguments)

        if isinstance(request, VersionRequest):
            config = load_config()
            output = VERSION_ART.replace("x.x.x", __version__)
            if config.color:
                output = colorize_art(output)
            sys.stdout.write(output.rstrip("\n") + "\n")
            return 0

        if isinstance(
            request, IconsConfigRequest | IgnoreConfigRequest | ColorConfigRequest
        ):
            apply_config(request)
            return 0

        config = load_config()
        if isinstance(request, LimitRequest):
            scan_path = str(request.path or Path.cwd())
        else:
            scan_path = str(request.path)
        entries = scan_tree(scan_path, config.ignore.residuais)
        limit = request.count if isinstance(request, LimitRequest) else None
        output = format_tree(entries, config, limit=limit)
        if output:
            sys.stdout.write(output + "\n")
        return 0
    except (ConfigError, TreeScanError) as error:
        sys.stderr.write(f"ttd: {error}\n")
        return 1
    except BrokenPipeError:
        return 0
    except OSError as error:
        sys.stderr.write(f"ttd: {error}\n")
        return 1


def main() -> None:
    raise SystemExit(run())
