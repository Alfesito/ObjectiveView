"""Pruebas opt-in contra un servidor Ollama real.

Ejecutar con:
    RUN_OLLAMA_TESTS=1 pytest -q tests/test_ollama_integracion.py
"""

import os

import pytest

from src.agentes.article_analyst import analizar_noticia
from src.proveedores.ollama_cliente import cliente_ollama_desde_entorno


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_OLLAMA_TESTS") != "1",
    reason="La integración real requiere RUN_OLLAMA_TESTS=1",
)


def test_article_analyst_con_ollama_real():
    salida = analizar_noticia(
        {
            "title": "El Gobierno anuncia una medida",
            "subtitle": "Información oficial",
            "body": "El Gobierno anunció hoy una medida en Madrid.",
        },
        cliente_ollama_desde_entorno(),
    )
    assert salida.resumen is not None
    assert isinstance(salida.hechos, list)
