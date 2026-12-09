from src.agentes.contextos import compactar_consolidado, compactar_noticia
from src.configuracion.ajustes import Configuracion
from src.observabilidad.rendimiento import tamano_contexto


def test_configuracion_de_rendimiento_se_lee_del_entorno(monkeypatch):
    monkeypatch.setenv("OLLAMA_NUM_CTX", "1024")
    monkeypatch.setenv("OLLAMA_KEEP_ALIVE", "0")
    config = Configuracion.desde_entorno()
    assert config.ollama_num_ctx == 1024
    assert config.ollama_keep_alive == "0"


def test_contexto_de_noticia_conserva_body_y_excluye_metadatos_innecesarios():
    noticia = {
        "_indice_original": 2,
        "body": "texto completo",
        "title": "titular",
        "tags": ["privado para matching"],
        "image": {"url": "grande"},
    }
    compacto = compactar_noticia(noticia)
    assert compacto["body"] == "texto completo"
    assert set(compacto) == {"title", "body"}
    assert "tags" not in compacto
    assert "image" not in compacto


def test_contexto_consolidado_no_duplica_cuerpos_de_noticias():
    consolidado = {
        "tema": "tema",
        "articulos_analizados": [
            {"_indice_original": 1, "body": "cuerpo muy largo", "url": "u"}
        ],
        "analisis_individuales": [{"resumen": "resumen"}],
    }
    compacto = compactar_consolidado(consolidado)
    assert "articulos_analizados" not in compacto
    assert compacto["referencias_articulos"][0]["url"] == "u"
    assert "cuerpo muy largo" not in str(compacto)
    assert tamano_contexto(compacto) < tamano_contexto(consolidado)
