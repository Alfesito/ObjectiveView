import pytest

from src.proveedores.contrato import ProveedorFalso
from src.fuentes.transporte import cargar_json_url
from src.integraciones.x_publisher import _hash


def test_hash_de_aprobacion_es_determinista_y_depende_de_texto_version_y_cuenta():
    base = _hash("texto", 1, "cuenta")
    assert base == _hash("texto", 1, "cuenta")
    assert base != _hash("texto cambiado", 1, "cuenta")
    assert base != _hash("texto", 2, "cuenta")
    assert base != _hash("texto", 1, "otra")


def test_transporte_rechaza_json_global_invalido(monkeypatch):
    class Respuesta:
        status = 200

        def read(self):
            return b"{invalido"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: Respuesta())
    with pytest.raises(ValueError):
        cargar_json_url("https://ejemplo.invalid", "fuente")
