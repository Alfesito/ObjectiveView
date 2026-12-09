from dataclasses import dataclass, field
from typing import Any


@dataclass
class Afirmacion:
    claim_id: str
    texto: str
    pasaje_apoyo: str | None = None
    articulo_id: Any = None
    url_fuente: str | None = None
    hablante: str | None = None
    tipo: str | None = None
    estado_humano: str | None = None
    desconocido: bool = False


@dataclass
class AnalisisIndividual:
    indice_original: int
    referencia_original: dict[str, Any]
    resumen: str | None = None
    afirmaciones: list[Afirmacion] = field(default_factory=list)
    hechos: list[Any] = field(default_factory=list)
    actores: list[Any] = field(default_factory=list)
    fechas: list[Any] = field(default_factory=list)
    lugares: list[Any] = field(default_factory=list)
    cifras: list[Any] = field(default_factory=list)
    declaraciones: list[Any] = field(default_factory=list)
    fuentes_citadas: list[Any] = field(default_factory=list)
    opiniones: list[Any] = field(default_factory=list)
    incertidumbres: list[Any] = field(default_factory=list)
    contradicciones: list[Any] = field(default_factory=list)
    hecho_principal: str | None = None
    acontecimiento: str | None = None
    personas: list[Any] = field(default_factory=list)
    organizaciones: list[Any] = field(default_factory=list)
    citas: list[Any] = field(default_factory=list)
    informacion_no_disponible: list[Any] = field(default_factory=list)
    contradicciones_internas: list[Any] = field(default_factory=list)
    que: str | None = None
    quien: str | None = None
    cuando: str | None = None
    donde: str | None = None
    por_que: str | None = None
    como: str | None = None
