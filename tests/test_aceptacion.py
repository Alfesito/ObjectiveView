import pytest

from src.modelos.seleccion import TagSeleccionado
from src.seleccion.matching import buscar_noticias


def test_aceptacion_body_only_and_y_tildes():
    noticias = [
        {"id": "1", "body": "GOBIERNO anuncia"},
        {"id": "2", "title": "Gobierno", "body": "otro contenido"},
        {"id": "3", "body": "Gobierne"},
        {"id": "4", "body": "Gobierno y economía"},
    ]
    resultado = buscar_noticias(
        noticias,
        [TagSeleccionado("Gobierno", ["Gobierno"]), TagSeleccionado("Economía", ["Economía"])],
    )
    assert [n.referencia.indice_original for n in resultado.candidatas] == [3]
    assert resultado.por_tag == {"Gobierno": 1, "Economía": 1}


def test_aceptacion_body_invalido_y_campos_opcionales():
    resultado = buscar_noticias(
        [{"title": "Gobierno"}, {"body": None}, {"body": "Gobierno"}],
        [TagSeleccionado("Gobierno", ["Gobierno"])],
    )
    assert resultado.total_unicas == 1
    assert len(resultado.diagnosticos) == 2


def test_aceptacion_literal_no_semantico():
    resultado = buscar_noticias(
        [{"body": "administración pública"}],
        [TagSeleccionado("Gobierno", ["Gobierno"])],
    )
    assert resultado.total_unicas == 0


def test_aceptacion_no_hay_red_en_fuentes(monkeypatch):
    from src.fuentes import transporte
    from src.errores import ErrorFuente
    monkeypatch.setattr(
        transporte.urllib.request, "urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("red no permitida")),
    )
    with pytest.raises(ErrorFuente):
        transporte.cargar_json_url("https://no-red.test", "prueba")
