import json

import pytest

from src.modelos.flujo import EstadoFlujoEditorial
from src.persistencia.analisis_historico import append_analysis


def test_transiciones_no_permiten_saltar_gates():
    estado = EstadoFlujoEditorial()
    with pytest.raises(ValueError):
        estado.transicionar("publicado")
    estado.transicionar("seleccion_confirmada")
    with pytest.raises(ValueError):
        estado.transicionar("borrador_x")


def test_persistencia_corrupta_no_sobrescribe(tmp_path):
    ruta = tmp_path / "historico.json"
    original = b'{"corrupto": true}'
    ruta.write_bytes(original)
    with pytest.raises(ValueError):
        append_analysis(ruta, {"tema": "nuevo"})
    assert ruta.read_bytes() == original


def test_persistencia_anade_un_registro_y_preserva_extras(tmp_path):
    ruta = tmp_path / "historico.json"
    previo = [{"version": 2, "extra": {"x": 1}}]
    ruta.write_text(json.dumps(previo), encoding="utf-8")
    append_analysis(ruta, {"tema": "nuevo", "total_articulos": 1})
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos[0] == previo[0]
    assert len(datos) == 2
    assert datos[1]["metadata"]["version"] == 1
