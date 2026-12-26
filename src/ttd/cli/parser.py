import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class TreeRequest:
    path: Path


@dataclass(frozen=True, slots=True)
class IconsConfigRequest:
    icons: bool


@dataclass(frozen=True, slots=True)
class IgnoreConfigRequest:
    residuais: bool


@dataclass(frozen=True, slots=True)
class ColorConfigRequest:
    color: bool


@dataclass(frozen=True, slots=True)
class LimitRequest:
    count: int
    path: Path | None = None


@dataclass(frozen=True, slots=True)
class VersionRequest:
    pass


Request = (
    TreeRequest
    | IconsConfigRequest
    | IgnoreConfigRequest
    | ColorConfigRequest
    | LimitRequest
    | VersionRequest
)


def boolean_value(value: str) -> bool:
    normalized = value.casefold()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise argparse.ArgumentTypeError("expected true or false")


class HelpFormatter(argparse.RawDescriptionHelpFormatter):
    def _format_action_invocation(self, action: argparse.Action) -> str:
        if action.dest == "config" and action.option_strings:
            return f"{action.option_strings[0]} KEY [VALUE ...]"
        return super()._format_action_invocation(action)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ttd",
        usage=(
            "ttd [path]\n"
            "       ttd [path] viw N\n"
            "       ttd viw N\n"
            "       ttd --config KEY VALUE\n"
            "       ttd --version"
        ),
        description="Print a deterministic directory tree.",
        epilog=(
            "configuration:\n"
            "  icons true|false                 show or hide Nerd Font icons\n"
            "  ignore residuais true|false      filter residual entries (default: true)\n"
            "  color true|false                 enable or disable colored output\n"
            "\n"
            "examples:\n"
            "  ttd\n"
            "  ttd pasta/pasta2\n"
            "  ttd viw 10\n"
            "  ttd pasta/pasta2 viw 10\n"
            "  ttd --config icons false\n"
            "  ttd --config ignore residuais false\n"
            "  ttd --config color true\n"
        ),
        formatter_class=HelpFormatter,
    )
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        help="directory to scan (default: current directory)",
    )
    parser.add_argument(
        "--config",
        nargs="+",
        metavar="KEY [VALUE ...]",
        help="update configuration and exit",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="show version and ASCII art",
    )
    return parser


def parse_boolean(parser: argparse.ArgumentParser, value: str) -> bool:
    try:
        return boolean_value(value)
    except argparse.ArgumentTypeError as error:
        parser.error(str(error))


def parse_config(
    parser: argparse.ArgumentParser, values: list[str]
) -> IconsConfigRequest | IgnoreConfigRequest | ColorConfigRequest:
    if len(values) == 2 and values[0] == "icons":
        return IconsConfigRequest(icons=parse_boolean(parser, values[1]))
    if len(values) == 3 and values[0] == "ignore" and values[1] == "residuais":
        return IgnoreConfigRequest(residuais=parse_boolean(parser, values[2]))
    if len(values) == 2 and values[0] == "color":
        return ColorConfigRequest(color=parse_boolean(parser, values[1]))
    parser.error(
        "expected 'icons true|false', 'ignore residuais true|false' or 'color true|false'"
    )


def parse_limit(
    parser: argparse.ArgumentParser, arguments: Sequence[str]
) -> LimitRequest:
    path: Path | None = None
    if len(arguments) == 2 and arguments[0] in {"viw", "view"}:
        value = arguments[1]
    elif len(arguments) == 3 and arguments[1] in {"viw", "view"}:
        path = Path(arguments[0])
        value = arguments[2]
    else:
        parser.error("viw requires [path] and exactly one positive integer")

    try:
        count = int(value)
    except ValueError:
        parser.error("viw requires [path] and exactly one positive integer")
    if count < 1:
        parser.error("viw requires [path] and exactly one positive integer")
    return LimitRequest(count=count, path=path)


def parse_args(arguments: Sequence[str] | None = None) -> Request:
    parser = build_parser()
    raw_arguments = list(sys.argv[1:] if arguments is None else arguments)

    if raw_arguments and (
        raw_arguments[0] in {"viw", "view"}
        or (len(raw_arguments) >= 2 and raw_arguments[1] in {"viw", "view"})
    ):
        return parse_limit(parser, raw_arguments)

    namespace = parser.parse_args(raw_arguments)
    config_values: list[str] | None = namespace.config
    path: Path | None = namespace.path

    if namespace.version:
        if path is not None or config_values is not None:
            parser.error("--version cannot be combined with other arguments")
        return VersionRequest()

    if config_values is not None:
        if path is not None:
            parser.error("a path cannot be combined with --config")
        return parse_config(parser, config_values)

    return TreeRequest(path=path if path is not None else Path.cwd())
