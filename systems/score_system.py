import json
from datetime import datetime
from pathlib import Path


def _scores_path() -> Path:
    return Path(__file__).resolve().parent.parent / "scores.json"


def load_scores() -> list[dict]:
    """Carrega scores do arquivo JSON (cria se nao existir)."""
    path = _scores_path()
    if not path.exists():
        path.write_text("[]", encoding="utf-8")
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass
    # Fallback em caso de arquivo corrompido
    path.write_text("[]", encoding="utf-8")
    return []


def save_score(name: str, score: int, wave: int, difficulty: str) -> None:
    """Salva um score no arquivo."""
    scores = load_scores()
    entry = {
        "name": str(name).strip() or "Player",
        "score": int(score),
        "wave": int(wave),
        "difficulty": str(difficulty).strip() or "normal",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    scores.append(entry)
    path = _scores_path()
    path.write_text(json.dumps(scores, indent=2), encoding="utf-8")


def get_top_scores(n: int = 10) -> list[dict]:
    """Retorna os top scores (ordenado por score e wave)."""
    scores = load_scores()
    scores.sort(key=lambda s: (s.get("score", 0), s.get("wave", 0)), reverse=True)
    return scores[: max(1, int(n))]
