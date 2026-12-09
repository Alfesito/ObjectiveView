import json

import pytest

from src.agentes.article_analyst import analizar_noticia
from src.editorial.flujo_editorial import FlujoEditorial
from src.integraciones.publicador_x_falso import PublicadorXFalso
from src.integraciones.x_publisher import _hash, publicar_aprobado
from src.modelos.seleccion import TagSeleccionado
from src.proveedores.contrato import ProveedorFalso
from src.seleccion.matching import buscar_noticias
from src.seleccion.revision_noticias import RevisionNoticias


def noticia(body, indice=0, **extra):
    return {"body": body, "_indice_original": indice, "id": f"n{indice}", **extra}


def test_analyst_usa_una_noticia_y_conserva_referencia():
    proveedor = ProveedorFalso(
        [{"resumen": "resumen", "hecho_principal": "hecho"}]
    )
    salida = analizar_noticia(noticia("Texto", 7, url="https://ejemplo.test/7"), proveedor)
    assert salida.indice_original == 7
    assert salida.referencia_original["url"] == "https://ejemplo.test/7"
    assert salida.resumen == "resumen"


def test_consolidacion_no_requiere_validacion_humana_de_evidencias():
    resultado = buscar_noticias(
        [noticia("Gobierno")], [TagSeleccionado("Gobierno", ["Gobierno"])]
    )
    flujo = FlujoEditorial()
    flujo.confirmar(RevisionNoticias(resultado).confirmar())
    flujo.analizar_individual()
    consolidado = flujo.consolidar()
    assert "evidencias_validadas" not in consolidado


def test_publicador_previene_duplicado_en_registro_de_sesion():
    publicador = PublicadorXFalso("cuenta")
    texto = "texto exacto"
    aprobacion = {
        "texto_aprobado": texto,
        "version": 1,
        "cuenta_destino": "cuenta",
        "hash_aprobado": _hash(texto, 1, "cuenta"),
        "aprobacion_explicita": True,
    }
    registro = {}
    publicar_aprobado({"texto": texto, "version": 1}, aprobacion, publicador, registro)
    publicar_aprobado({"texto": texto, "version": 1}, aprobacion, publicador, registro)
    assert publicador.intentos == 1


def test_historico_preserva_campos_desconocidos(tmp_path):
    from src.persistencia.analisis_historico import append_analysis

    ruta = tmp_path / "historico.json"
    previo = {"version_antigua": 2, "campo_desconocido": {"valor": True}}
    append_analysis(ruta, previo)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos[0]["campo_desconocido"] == {"valor": True}
