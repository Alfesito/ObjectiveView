from dataclasses import dataclass
from typing import Any


@dataclass
class ResultadoFalso:
    estado: str
    id_publicacion: str | None = "x-falso-1"
    respuesta_real: Any = None


class PublicadorXFalso:
    def __init__(self, cuenta_destino: str, respuesta: str = "publicado"):
        self.cuenta_destino = cuenta_destino
        self.respuesta = respuesta
        self.textos = []
        self.intentos = 0

    def verificar_permisos(self):
        return True

    def cuenta_actual(self):
        return self.cuenta_destino

    def publicacion_duplicada(self, clave):
        return False

    def registrar_resultado(self, resultado):
        return resultado

    def publicar_texto(self, texto_exacto: str):
        self.intentos += 1
        self.textos.append(texto_exacto)
        return ResultadoFalso(self.respuesta, None if self.respuesta != "publicado" else "x-falso-1", {"texto": texto_exacto})
