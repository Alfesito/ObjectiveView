from dataclasses import dataclass, field
from typing import Any


@dataclass
class ArticuloEditorial:
    titular: str
    entradilla: str
    cuerpo: str
    contexto: str | None = None
    subtitulo: str | None = None
    atribuciones: list[dict[str, Any]] = field(default_factory=list)
    referencias: list[dict[str, Any]] = field(default_factory=list)
    incertidumbres: list[str] = field(default_factory=list)
    version: int = 1


@dataclass
class AprobacionEditorial:
    version_articulo: int
    aprobacion_explicita: bool

    def __post_init__(self):
        if not self.aprobacion_explicita:
            raise ValueError("La aprobación editorial debe ser explícita.")


@dataclass
class BorradorX:
    texto: str
    version: int = 1
    num_caracteres: int = 0
    fuente_articulo_version: int = 1
    alternativa: str | None = None
    hashtags: list[str] = field(default_factory=list)
    enlace: str | None = None
    referencias: list[dict[str, Any]] = field(default_factory=list)
    incertidumbres: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.num_caracteres = len(self.texto)


@dataclass
class ResultadoPublicacion:
    estado: str
    mensaje: str
    id_publicacion: str | None = None
    respuesta_real: Any = None
    cuenta: str | None = None
    hash_aprobado: str | None = None
    publicado_en: str | None = None
    diagnostico: dict[str, Any] | None = None
