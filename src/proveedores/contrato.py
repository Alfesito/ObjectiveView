from abc import ABC, abstractmethod
from dataclasses import is_dataclass
from src.errores import ErrorProveedor


class ProveedorModelo(ABC):
    nombre_modelo = None

    @abstractmethod
    def generar_json(self, instrucciones, contexto, esquema=None, temperatura=None):
        raise NotImplementedError


class ProveedorNoConfigurado(ProveedorModelo):
    def generar_json(self, instrucciones, contexto, esquema=None, temperatura=None):
        raise RuntimeError("No hay un proveedor de modelos configurado.")


class ProveedorFalso(ProveedorModelo):
    def __init__(self, respuestas, nombre_modelo="falso"):
        self.respuestas = iter(respuestas)
        self.nombre_modelo = nombre_modelo

    def generar_json(self, instrucciones, contexto, esquema=None, temperatura=None):
        return next(self.respuestas)


def validar_respuesta(respuesta, esquema, requerido=None):
    """Valida la forma mínima sin rellenar campos ausentes."""
    if respuesta is None or isinstance(respuesta, (list, tuple, str, int, float, bool)):
        raise ErrorProveedor("El proveedor devolvió una respuesta no estructurada.")
    return respuesta
