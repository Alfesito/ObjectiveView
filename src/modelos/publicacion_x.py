from dataclasses import dataclass


@dataclass
class AprobacionX:
    texto_aprobado: str
    version: int
    cuenta_destino: str
    hash_aprobado: str
    aprobacion_explicita: bool = True
    aprobado_por_humano: bool = True
    aprobado_en: str | None = None
    hash_contenido: str | None = None

    def __post_init__(self):
        if not self.aprobacion_explicita or not self.aprobado_por_humano:
            raise ValueError("La aprobación X debe ser humana y explícita.")
