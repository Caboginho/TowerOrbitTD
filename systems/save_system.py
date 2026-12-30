import json
from pathlib import Path

SAVE_PATH = Path(__file__).resolve().parent.parent / "savegame.json"


def save_game(state: dict) -> None:
    SAVE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def load_game() -> dict | None:
    if not SAVE_PATH.exists():
        return None
    try:
        data = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError):
        return None
    return None


def has_save() -> bool:
    return load_game() is not None


def delete_save() -> None:
    if SAVE_PATH.exists():
        SAVE_PATH.unlink()
