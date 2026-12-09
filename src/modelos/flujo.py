from dataclasses import dataclass


ESTADOS = (
    "seleccion_pendiente", "seleccion_confirmada", "analisis_en_proceso",
    "analisis_completado", "redaccion_en_proceso", "articulo_borrador",
    "articulo_aprobado_humano", "borrador_x",
    "aprobacion_x_pendiente", "x_aprobado", "publicando", "publicado", "error",
)


@dataclass
class EstadoFlujoEditorial:
    estado: str = "seleccion_pendiente"
    iteraciones_calidad: int = 0
    requiere_intervencion_humana: bool = False
    diagnosticos: list[dict] = None

    def __post_init__(self):
        if self.diagnosticos is None:
            self.diagnosticos = []

    def transicionar(self, nuevo: str, evento=None):
        transiciones = {
            "seleccion_pendiente": {"seleccion_confirmada"},
            "seleccion_confirmada": {"analisis_en_proceso"},
            "analisis_en_proceso": {"analisis_completado", "error"},
            "analisis_completado": {"redaccion_en_proceso"},
            "redaccion_en_proceso": {"articulo_borrador"},
            "articulo_borrador": {"articulo_aprobado_humano"},
            "articulo_aprobado_humano": {"borrador_x"},
            "borrador_x": {"aprobacion_x_pendiente"},
            "aprobacion_x_pendiente": {"x_aprobado"},
            "x_aprobado": {"publicando"},
            "publicando": {"publicado", "error"},
            "error": set(),
        }
        if nuevo not in ESTADOS or nuevo not in transiciones.get(self.estado, set()):
            raise ValueError(f"Transición no permitida: {self.estado} → {nuevo}.")
        self.estado = nuevo
