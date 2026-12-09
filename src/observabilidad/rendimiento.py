import json
import time
from contextlib import contextmanager


def tamano_contexto(contexto) -> int:
    return len(json.dumps(contexto, ensure_ascii=False, default=str))


@contextmanager
def medir_fase(mediciones: dict, nombre: str, contexto=None):
    inicio = time.perf_counter()
    entrada = tamano_contexto(contexto) if contexto is not None else None
    try:
        yield
    finally:
        mediciones[nombre] = {
            "duracion_segundos": round(time.perf_counter() - inicio, 4),
            "caracteres_contexto": entrada,
        }
