import json

import pytest

from src.editorial.orquestador import EditorialOrchestrator, EstadoEjecucion
from src.modelos.contratos_llm import AnalisisIndividualLLM
from src.modelos.seleccion import TagSeleccionado
from src.proveedores.contrato import ProveedorFalso
from src.seleccion.matching import buscar_noticias
from src.seleccion.revision_noticias import RevisionNoticias
from src.proveedores.ollama_cliente import ClienteOllama


class RespuestaOllama:
    def __init__(self, contenido, done_reason="stop"):
        self.message = type("Mensaje", (), {"content": contenido})()
        self.done_reason = done_reason


class ClienteFalsoOllama:
    def __init__(self, contenido):
        self.contenido = contenido
        self.llamadas = []

    def chat(self, **kwargs):
        self.llamadas.append(kwargs)
        return RespuestaOllama(self.contenido)


class ClienteFalsoConReintento(ClienteFalsoOllama):
    def __init__(self):
        super().__init__("no-json")

    def chat(self, **kwargs):
        self.llamadas.append(kwargs)
        if len(self.llamadas) == 1:
            return RespuestaOllama('{"resumen": "incompleto', "length")
        return RespuestaOllama('{"resumen": "recuperado", "afirmaciones": []}')


def test_cliente_ollama_valida_json_con_pydantic_sin_red_real():
    falso = ClienteFalsoOllama('{"resumen": "ok", "afirmaciones": []}')
    cliente = ClienteOllama(cliente=falso)
    salida = cliente.generar_json("Analiza", {"body": "texto"}, AnalisisIndividualLLM)
    assert salida.resumen == "ok"
    assert falso.llamadas[0]["format"]["type"] == "object"
    assert falso.llamadas[0]["options"]["num_ctx"] == 8192
    assert falso.llamadas[0]["options"]["num_predict"] == 2048
    assert falso.llamadas[0]["keep_alive"] == "5m"


def test_cliente_ollama_rechaza_json_invalido():
    cliente = ClienteOllama(cliente=ClienteFalsoOllama("no-json"))
    with pytest.raises(Exception, match="JSON válido"):
        cliente.generar_json("Analiza", {}, AnalisisIndividualLLM)


def test_cliente_ollama_diagnostica_respuesta_vacia():
    cliente = ClienteOllama(cliente=ClienteFalsoOllama(""))
    with pytest.raises(Exception, match="respuesta vacía"):
        cliente.generar_json("Analiza", {}, AnalisisIndividualLLM)


def test_cliente_ollama_no_reintenta_json_invalido_si_no_hubo_truncamiento():
    falso = ClienteFalsoConReintento()
    falso_done_reason = "stop"
    original_chat = falso.chat

    def chat_sin_truncamiento(**kwargs):
        resultado = original_chat(**kwargs)
        resultado.done_reason = falso_done_reason
        return resultado

    falso.chat = chat_sin_truncamiento
    cliente = ClienteOllama(cliente=falso)
    with pytest.raises(Exception, match="JSON válido"):
        cliente.generar_json("Analiza", {}, AnalisisIndividualLLM)
    assert len(falso.llamadas) == 1


def test_cliente_ollama_reintenta_json_truncado_por_longitud():
    falso = ClienteFalsoConReintento()
    cliente = ClienteOllama(cliente=falso)
    salida = cliente.generar_json("Analiza", {}, AnalisisIndividualLLM)
    assert salida.resumen == "recuperado"
    assert len(falso.llamadas) == 2
    assert falso.llamadas[1]["options"]["num_predict"] == 4096


def test_pipeline_sin_human_evidence_check_con_varias_noticias_y_metadatos_python():
    noticias = []
    for indice in range(10):
        noticias.append({
            "_indice_original": indice,
            "id": f"n{indice}",
            "title": f"Titular {indice}",
            "subtitle": "Subtítulo",
            "body": "Gobierno",
            "newspaper": f"Medio {indice % 3}",
            "url": f"https://ejemplo.test/{indice}",
        })
    resultado = buscar_noticias(noticias, [TagSeleccionado("Gobierno", ["Gobierno"])])
    seleccion = RevisionNoticias(resultado).confirmar()
    assert len(seleccion.noticias) == 10
    respuestas = [{"resumen": "Resumen", "afirmaciones": []} for _ in range(10)]
    respuestas.extend([
        {
            "resumen_objetivo": "Síntesis",
            "analisis_5w1h": {
                "que": "Hecho",
                "quien": "Actor",
                "cuando": None,
                "donde": None,
                "por_que": None,
                "como": None,
            },
            "puntos_comunes": [],
            "divergencias": [],
        },
        {
            "titular": "Titular",
            "entradilla": "Entradilla",
            "cuerpo": "Cuerpo",
            "contexto": "Contexto",
            "referencias": [{"indice_original": 0}],
        },
    ])
    orquestador = EditorialOrchestrator(ProveedorFalso(respuestas))
    orquestador.seleccionar(seleccion)
    orquestador.analizar()
    assert orquestador.estado == EstadoEjecucion.ANALYSIS_COMPLETED
    orquestador.consolidar()
    assert orquestador.analisis_consolidado["total_articulos"] == 10
    assert orquestador.analisis_consolidado["noticias_analizadas"] == 10
    assert len(orquestador.analisis_consolidado["articulos_analizados"]) == 10
    assert set(orquestador.analisis_consolidado["articulos_analizados"][0]) == {
        "id", "url"
    }
    assert sum(
        datos["articulos"] for datos in
        orquestador.analisis_consolidado["cobertura_por_medio"].values()
    ) == 10
    orquestador.redactar()
    orquestador.aprobar_resultado(True)


def test_orquestador_controla_fases_y_persiste_tras_confirmacion(tmp_path):
    resultado = buscar_noticias(
        [{"body": "Gobierno Senado", "id": "n1", "newspaper": "Medio"}],
        [TagSeleccionado("Gobierno", ["Gobierno"]), TagSeleccionado("Senado", ["Senado"])],
    )
    seleccion = RevisionNoticias(resultado).confirmar()
    proveedor = ProveedorFalso(
        [
            {"resumen": "Resumen", "afirmaciones": []},
        {
            "resumen_objetivo": "Síntesis",
            "analisis_5w1h": {
                "que": "Hecho",
                "quien": "Actor",
                "cuando": None,
                "donde": None,
                "por_que": None,
                "como": None,
            },
            "puntos_comunes": [],
            "divergencias": [],
        },
            {
                "titular": "Titular",
                "entradilla": "Entradilla",
                "cuerpo": "Cuerpo",
                "contexto": "Contexto",
                "referencias": [{"indice_original": 0}],
            },
        ],
        nombre_modelo="ollama-falso",
    )
    orquestador = EditorialOrchestrator(proveedor)
    orquestador.seleccionar(seleccion)
    orquestador.analizar()
    assert orquestador.estado == EstadoEjecucion.ANALYSIS_COMPLETED
    orquestador.consolidar("Crisis institucional")
    assert orquestador.analisis_consolidado["titulo_editorial"] == "Crisis institucional"
    assert set(orquestador.analisis_consolidado["articulos_analizados"][0]) == {
        "id", "url"
    }
    assert orquestador.analisis_consolidado["cobertura_por_medio"]["Medio"] == {
        "articulos": 1,
    }
    orquestador.redactar()
    orquestador.aprobar_resultado(True)
    orquestador.persistir(tmp_path / "historico.json")
    assert json.loads((tmp_path / "historico.json").read_text())[0]["metadata"]["version"] == 1
    assert "consolidator" in orquestador.mediciones
    with pytest.raises(ValueError):
        orquestador.analizar()
