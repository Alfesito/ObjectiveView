from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Diagnostico:
    codigo: str
    mensaje: str
    referencia: Any = None
    detalle: Any = None
    fase: str = ""
