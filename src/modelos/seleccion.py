from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ReferenciaNoticia:
    indice_original: int
    id_original: Any = None
    url: Any = None
    hash: Any = None


@dataclass(frozen=True)
class Noticia:
    indice_original: int
    body: str
    id: Any = None
    newspaper: Any = None
    date: Any = None
    tags: Any = None
    title: Any = None
    subtitle: Any = None
    url: Any = None
    author: Any = None
    image: Any = None
    hash: Any = None
    scraped_at: Any = None
    extras: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not isinstance(self.body, str) or not self.body:
            raise ValueError("Noticia: body debe ser texto no vacío.")


@dataclass(frozen=True)
class TagSeleccionado:
    tag: str
    terminos_matching: list[str]


@dataclass
class NoticiaCandidata:
    noticia: dict[str, Any]
    referencia: ReferenciaNoticia


@dataclass(frozen=True)
class Coincidencia:
    tag: str
    termino: str
    referencia_noticia: ReferenciaNoticia


@dataclass
class ResultadoMatching:
    candidatas: list[NoticiaCandidata]
    coincidencias: list[list[Coincidencia]]
    por_tag: dict[str, int]
    total_unicas: int
    diagnosticos: list[Any]


@dataclass
class SeleccionConfirmada:
    tags: list[TagSeleccionado]
    noticias: list[dict[str, Any]]
    coincidencias: list[Coincidencia]
    diagnosticos: list[Any]
    confirmado: bool = True

    def __post_init__(self):
        self.tags = deepcopy(self.tags)
        self.noticias = deepcopy(self.noticias)
        self.coincidencias = deepcopy(self.coincidencias)
        self.diagnosticos = deepcopy(self.diagnosticos)
