from pathlib import Path
from functools import lru_cache

SKILLS_AUTORIZADAS = {
    "article-analysis",
    "news-writing",
}


@lru_cache(maxsize=8)
def cargar_skill(nombre: str, raiz=None) -> str:
    if nombre not in SKILLS_AUTORIZADAS or Path(nombre).name != nombre:
        raise ValueError("Skill no autorizada.")
    base = Path(raiz) if raiz else Path(__file__).resolve().parents[2] / ".agents" / "skills"
    ruta = base / nombre / "SKILL.md"
    try:
        return ruta.read_text(encoding="utf-8")
    except OSError as exc:
        raise FileNotFoundError(f"No se pudo cargar la skill autorizada: {nombre}") from exc
