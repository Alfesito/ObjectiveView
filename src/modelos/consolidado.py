from dataclasses import dataclass, field
from typing import Any


@dataclass
class AnalisisConsolidado:
    tema: str | None
    fecha_analisis: str
    total_articulos: int
    resumen_objetivo: Any = None
    analisis_5w1h: Any = None
    puntos_comunes: Any = None
    divergencias: Any = None
    cobertura_por_medio: Any = None
    distribucion_articulos_por_medio: dict = field(default_factory=dict)
    estadisticas: dict = field(default_factory=dict)
    lista_medios: list = field(default_factory=list)
    medios_unicos: int = 0
    modelo_usado: str | None = None
    metodo: str = ""
    metadata: dict = field(default_factory=lambda: {"version": 1})
    noticias_analizadas: int = 0
    tags_seleccionados: list = field(default_factory=list)
    articulos_analizados: list = field(default_factory=list)

    def __post_init__(self):
        if self.total_articulos < 1 or self.noticias_analizadas != self.total_articulos:
            raise ValueError("Los conteos del análisis consolidado no son consistentes.")
        if self.metadata.get("version") != 1:
            raise ValueError("metadata.version debe ser 1.")
