import json
from pathlib import Path


DEFAULT_CONFIG = {
    "master": 100,
    "music": 60,
    "sfx": 80,
    "fullscreen": False,
    "resolution": [1280, 720],
}


def _config_path() -> Path:
    return Path(__file__).resolve().parent.parent / "config.json"


def load_config() -> dict:
    """Carrega config do arquivo JSON (cria se nao existir)."""
    path = _config_path()
    if not path.exists():
        save_config(DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        data = {}

    config = dict(DEFAULT_CONFIG)
    if isinstance(data, dict):
        config.update(data)

    config["master"] = _clamp_int(config.get("master", 100), 0, 100)
    config["music"] = _clamp_int(config.get("music", 60), 0, 100)
    config["sfx"] = _clamp_int(config.get("sfx", 80), 0, 100)
    config["fullscreen"] = bool(config.get("fullscreen", False))

    res = config.get("resolution", [1280, 720])
    if (
        not isinstance(res, (list, tuple))
        or len(res) != 2
        or not all(isinstance(v, (int, float)) for v in res)
    ):
        res = [1280, 720]
    config["resolution"] = [int(res[0]), int(res[1])]
    return config


def save_config(config: dict) -> None:
    """Salva config no arquivo."""
    path = _config_path()
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")


def _clamp_int(value, lo: int, hi: int) -> int:
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = lo
    return max(lo, min(hi, value))
