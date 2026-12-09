import json

import pytest

from src.configuracion.ajustes import Configuracion
from src.errores import ErrorIncierto, ErrorPublicacion
from src.fuentes.diccionario_tags import cargar_diccionario_tags, terminos_de_matching
from src.integraciones.publicador_x_api import PublicadorXApi
from src.modelos.seleccion import TagSeleccionado
from src.agentes.skills import cargar_skill


def test_configuracion_lee_entorno_sin_secretos(monkeypatch, tmp_path):
    monkeypatch.setenv("NEWS_JSON_URL", "https://news.test")
    monkeypatch.setenv("X_LIMITE_CARACTERES", "280")
    monkeypatch.setenv("DATA_ANALISIS_PATH", str(tmp_path / "historico.json"))
    config = Configuracion.desde_entorno()
    assert config.noticias_url == "https://news.test"
    assert config.limite_x == 280
    assert "BEARER" not in repr(config)


def test_tag_matching_no_usa_contadores_y_rechaza_tag_vacio():
    datos = cargar_diccionario_tags(
        lambda _: {"Cero": {"title": 0, "subtitle": 0, "total": 0}}
    )
    assert list(datos) == ["Cero"]
    assert terminos_de_matching(datos["Cero"])[0] == ["Cero"]
    assert terminos_de_matching(TagSeleccionado("", []))[0] == []


def test_skill_loader_usa_lista_blanca_y_no_ejecuta_rutas():
    contenido = cargar_skill("article-analysis")
    assert "article-analysis" in contenido
    with pytest.raises(ValueError):
        cargar_skill("../AGENTS")


class Respuesta:
    def __init__(self, status, payload):
        self.status = status
        self.payload = json.dumps(payload).encode()

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_api_x_envia_payload_exacto_y_no_expone_token():
    llamadas = []

    def transporte(request, timeout):
        llamadas.append(request)
        return Respuesta(200, {"data": {"id": "123"}})

    api = PublicadorXApi(transporte=transporte, cuenta_destino="cuenta", token="SECRETO")
    resultado = api.publicar_texto(" hola ")
    assert resultado.id_publicacion == "123"
    assert json.loads(llamadas[0].data) == {"text": " hola "}
    assert "SECRETO" not in repr(resultado)


def test_api_x_respuesta_sin_id_es_indeterminada():
    api = PublicadorXApi(
        transporte=lambda request, timeout: Respuesta(200, {"data": {}}),
        cuenta_destino="cuenta",
        token="token",
    )
    with pytest.raises(ErrorIncierto):
        api.publicar_texto("texto")
