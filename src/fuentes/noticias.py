from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from src.modelos.seleccion import ReferenciaNoticia


@dataclass(frozen=True)
class Diagnostico:
    codigo: str
    mensaje: str
    referencia: Any = None
    fase: str = ""


@dataclass
class ResultadoNoticias:
    noticias: list[dict[str, Any]]
    diagnosticos: list[Diagnostico]


def cargar_noticias(transporte: Callable[[str], Any]) -> ResultadoNoticias:
    datos = transporte("")
    if not isinstance(datos, list):
        raise ValueError("La fuente de noticias debe tener una raíz array JSON.")
    noticias = []
    diagnosticos = []
    for indice, registro in enumerate(datos):
        if not isinstance(registro, dict):
            diagnosticos.append(Diagnostico("REGISTRO_INVALIDO", "El registro no es un objeto.", indice, "fuentes"))
            continue
        copia = dict(registro)
        copia["_indice_original"] = indice
        if not isinstance(copia.get("body"), str) or not copia["body"]:
            diagnosticos.append(Diagnostico("BODY_INVALIDO", "La noticia no tiene un body textual no vacío.", indice, "fuentes"))
        noticias.append(copia)
    return ResultadoNoticias(noticias, diagnosticos)


def es_noticia_reciente(noticia, ahora=None, max_edad=timedelta(hours=24)) -> bool:
    """Devuelve True solo para fechas válidas con una edad menor que ``max_edad``."""
    if not isinstance(noticia, dict) or not isinstance(noticia.get("date"), str):
        return False
    fecha_texto = noticia["date"].strip()
    if not fecha_texto:
        return False
    if fecha_texto.endswith(("Z", "z")):
        fecha_texto = fecha_texto[:-1] + "+00:00"
    try:
        fecha = datetime.fromisoformat(fecha_texto)
    except ValueError:
        return False
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    else:
        fecha = fecha.astimezone(timezone.utc)
    momento = ahora or datetime.now(timezone.utc)
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    else:
        momento = momento.astimezone(timezone.utc)
    edad = momento - fecha
    return timedelta(0) <= edad < max_edad


def filtrar_noticias_ultimas_24h(noticias, ahora=None):
    return [noticia for noticia in noticias if es_noticia_reciente(noticia, ahora)]
