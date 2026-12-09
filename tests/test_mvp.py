import json
from pathlib import Path

import pytest

from src.fuentes.diccionario_tags import cargar_diccionario_tags
from src.fuentes.noticias import cargar_noticias
from src.modelos.seleccion import TagSeleccionado
from src.seleccion.matching import buscar_noticias
from src.seleccion.revision_noticias import RevisionNoticias
from src.persistencia.analisis_historico import append_analysis
from src.integraciones.x_publisher import publicar_aprobado
from src.integraciones.publicador_x_falso import PublicadorXFalso
from src.editorial.flujo_editorial import FlujoEditorial


def transporte(valor):
    return lambda url: valor


def noticia(body=None, **extra):
    base = {"id": extra.pop("id", "n1"), "title": "titular", "body": body}
    base.update(extra)
    return base


def test_diccionario_valido_y_total_cero_no_filtra():
    resultado = cargar_diccionario_tags(
        transporte({"Gobierno": {"title": 0, "subtitle": 0, "total": 0}})
    )
    assert resultado["Gobierno"].terminos_matching == ["Gobierno"]


def test_diccionario_invalido_global_falla_y_entrada_invalida_se_omite():
    with pytest.raises(ValueError):
        cargar_diccionario_tags(transporte([]))
    resultado = cargar_diccionario_tags(
        transporte(
            {
                "Bueno": {"title": 1, "subtitle": 0, "total": 1},
                "Malo": {"title": "1", "subtitle": 0, "total": 1},
            }
        )
    )
    assert list(resultado) == ["Bueno"]


def test_noticias_con_body_invalido_diagnostican_y_conservan_validas():
    resultado = cargar_noticias(
        transporte([noticia(None), noticia("Gobierno", id="n2"), "no objeto"])
    )
    assert len(resultado.noticias) == 2
    assert any(d.referencia == 0 for d in resultado.diagnosticos)


def test_matching_es_solo_body_and_y_conserva_todas_las_relaciones():
    noticias = [
        noticia("Gobierno y Senado", id="a", title="no debe decidir"),
        noticia("Gobierno", id="b", title="Senado"),
        noticia("nada", id="c", tags=["Gobierno"]),
    ]
    resultado = buscar_noticias(
        noticias,
        [TagSeleccionado("Gobierno", ["Gobierno"]), TagSeleccionado("Senado", ["Senado"])],
    )
    assert [n.referencia.indice_original for n in resultado.candidatas] == [0]
    assert {c.tag for c in resultado.coincidencias[0]} == {"Gobierno", "Senado"}
    assert resultado.total_unicas == 1


def test_matching_ignora_mayusculas_pero_no_tildes_y_no_duplica_apariciones():
    resultado = buscar_noticias(
        [noticia("GOBIERNO gobierno", id="a"), noticia("Gobierne", id="b")],
        [TagSeleccionado("Gobierno", ["Gobierno"])],
    )
    assert len(resultado.candidatas) == 1
    assert len(resultado.coincidencias[0]) == 1


def test_revision_no_admite_no_candidatas_y_congela():
    resultado = buscar_noticias(
        [noticia("Gobierno", id="a")],
        [TagSeleccionado("Gobierno", ["Gobierno"])],
    )
    revision = RevisionNoticias(resultado)
    with pytest.raises(ValueError):
        revision.incluir(99)
    seleccion = revision.confirmar()
    resultado.candidatas[0].noticia["body"] = "cambiado"
    assert seleccion.noticias[0]["body"] == "Gobierno"


def test_persistencia_append_only_y_fichero_corrupto(tmp_path):
    ruta = tmp_path / "historico.json"
    primero = {"tema": "uno", "metadata": {"version": 1}}
    segundo = {"tema": "dos", "metadata": {"version": 1}}
    append_analysis(ruta, primero)
    append_analysis(ruta, segundo)
    guardado = json.loads(ruta.read_text())
    assert [registro["tema"] for registro in guardado] == ["uno", "dos"]
    assert all("guardado_en" in registro["metadata"] for registro in guardado)
    ruta.write_text("{corrupto")
    with pytest.raises(ValueError):
        append_analysis(ruta, {"tema": "tres"})
    assert ruta.read_text() == "{corrupto"


def test_publicacion_exige_aprobacion_y_envia_texto_exacto():
    publicador = PublicadorXFalso("cuenta")
    aprobacion = {
        "texto_aprobado": "Texto exacto",
        "version": 1,
        "cuenta_destino": "cuenta",
        "aprobacion_explicita": True,
    }
    borrador = {"texto": "Texto exacto", "version": 1}
    resultado = publicar_aprobado(borrador, aprobacion, publicador)
    assert resultado.estado == "publicado"
    assert publicador.textos == ["Texto exacto"]


def test_publicacion_bloquea_texto_modificado_y_no_reintenta_incierto():
    publicador = PublicadorXFalso("cuenta", respuesta="indeterminado")
    aprobacion = {
        "texto_aprobado": "A",
        "version": 1,
        "cuenta_destino": "cuenta",
        "aprobacion_explicita": True,
    }
    resultado = publicar_aprobado({"texto": "A", "version": 1}, aprobacion, publicador)
    assert resultado.estado == "indeterminado"
    assert publicador.intentos == 1
    with pytest.raises(ValueError):
        publicar_aprobado({"texto": "B", "version": 1}, aprobacion, publicador)


def test_flujo_bloquea_hasta_analisis_y_aprobacion_editorial():
    resultado = buscar_noticias(
        [noticia("Gobierno", id="a")],
        [TagSeleccionado("Gobierno", ["Gobierno"])],
    )
    seleccion = RevisionNoticias(resultado).confirmar()
    flujo = FlujoEditorial()
    flujo.confirmar(seleccion)
    with pytest.raises(ValueError):
        flujo.consolidar()
    flujo.analizar_individual()
    flujo.consolidar()
    flujo.redactar()
    assert flujo.estado.estado == "articulo_borrador"
    flujo.aprobar_articulo()
    assert flujo.preparar_x().fuente_articulo_version == 1
