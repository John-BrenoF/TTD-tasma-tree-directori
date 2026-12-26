import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

DEFAULT_CONFIG_PATH: Final[Path] = Path.home() / ".config" / "ttd" / "config.json"


@dataclass(frozen=True, slots=True)
class IgnoreConfig:
    residuais: bool = True


@dataclass(frozen=True, slots=True)
class Config:
    icons: bool = True
    ignore: IgnoreConfig = field(default_factory=IgnoreConfig)
    color: bool = False


class ConfigError(Exception):
    pass


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> Config:
    if not path.exists():
        return Config()

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ConfigError(f"Unable to read configuration {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise ConfigError(f"Invalid JSON in configuration {path}: {error}") from error

    if not isinstance(raw, dict):
        raise ConfigError(f"Configuration must be a JSON object: {path}")

    unknown_keys = set(raw) - {"icons", "ignore", "color"}
    if unknown_keys:
        names = ", ".join(sorted(unknown_keys))
        raise ConfigError(f"Unknown configuration keys: {names}")

    icons = raw.get("icons", True)
    if type(icons) is not bool:
        raise ConfigError("Configuration key 'icons' must be true or false")

    raw_ignore = raw.get("ignore", {})
    if not isinstance(raw_ignore, dict):
        raise ConfigError("Configuration key 'ignore' must be a JSON object")

    unknown_ignore_keys = set(raw_ignore) - {"residuais"}
    if unknown_ignore_keys:
        names = ", ".join(sorted(unknown_ignore_keys))
        raise ConfigError(f"Unknown ignore configuration keys: {names}")

    residuais = raw_ignore.get("residuais", True)
    if type(residuais) is not bool:
        raise ConfigError("Configuration key 'ignore.residuais' must be true or false")

    color = raw.get("color", False)
    if type(color) is not bool:
        raise ConfigError("Configuration key 'color' must be true or false")

    return Config(
        icons=icons,
        ignore=IgnoreConfig(residuais=residuais),
        color=color,
    )


def save_config(config: Config, path: Path = DEFAULT_CONFIG_PATH) -> None:
    if type(config.icons) is not bool:
        raise ConfigError("Configuration key 'icons' must be true or false")
    if type(config.ignore.residuais) is not bool:
        raise ConfigError("Configuration key 'ignore.residuais' must be true or false")
    if type(config.color) is not bool:
        raise ConfigError("Configuration key 'color' must be true or false")

    raw = {
        "icons": config.icons,
        "ignore": {"residuais": config.ignore.residuais},
        "color": config.color,
    }

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
        )
        temporary_path = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(raw, stream, ensure_ascii=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            temporary_path.replace(path)
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise
    except OSError as error:
        raise ConfigError(f"Unable to write configuration {path}: {error}") from error
