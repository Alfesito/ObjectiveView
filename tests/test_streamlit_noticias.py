from pathlib import Path

import pytest

from src.modelos.seleccion import NoticiaCandidata, ReferenciaNoticia, ResultadoMatching
from src.seleccion.revision_noticias import RevisionNoticias


def test_estilos_responsive_usan_ancho_adaptable_y_apilado_en_movil():
    from src.interfaz.streamlit_app import CSS_RESPONSIVE

    assert "max-width: 100%" in CSS_RESPONSIVE
    assert "clamp(" in CSS_RESPONSIVE
    assert "@media (max-width: 768px)" in CSS_RESPONSIVE
    assert "flex-direction: column" in CSS_RESPONSIVE
    assert "flex-wrap: wrap" in CSS_RESPONSIVE
    assert ".st-key-noticia_detalle" in CSS_RESPONSIVE
    assert "overflow-wrap: anywhere" in CSS_RESPONSIVE


def test_panel_derecho_abre_periodico_y_muestra_un_box_con_titulo_subtitulo_y_body():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    noticia = {
        "_indice_original": 0,
        "id": "n1",
        "url": "https://ejemplo.test/noticia",
        "title": "Titular",
        "subtitle": "Subtítulo",
        "body": "Cuerpo completo",
        "newspaper": "Medio",
        "date": "2026-12-09T11:00:00Z",
    }
    resultado = ResultadoMatching(
        candidatas=[
            NoticiaCandidata(
                noticia,
                ReferenciaNoticia(0, "n1", noticia["url"], None),
            )
        ],
        coincidencias=[[]],
        por_tag={},
        total_unicas=1,
        diagnosticos=[],
    )
    app = AppTest.from_file(
        Path(__file__).parents[1] / "src" / "interfaz" / "streamlit_app.py"
    )
    app.session_state["revision_noticias"] = RevisionNoticias(resultado)
    app.run(timeout=20)

    assert not app.exception
    assert any(boton.label == "Ver noticia" for boton in app.button)
    app.button(key="detalle_0").click().run(timeout=20)
    assert not app.exception
    assert any(caption.value == "Medio" for caption in app.caption)
    areas = {area.label: area.value for area in app.text_area}
    assert set(areas).isdisjoint({"URL", "Título", "Subtítulo", "Body"})
    assert areas["Noticia"] == (
        noticia["title"] + "\n\n" + noticia["subtitle"] + "\n\n" + noticia["body"]
    )
    rendered = "\n".join(str(component.value) for component in app.markdown)
    assert 'href="https://ejemplo.test/noticia"' in rendered
    assert 'target="_blank"' in rendered
    assert 'rel="noopener noreferrer"' in rendered
    assert "Abrir en el periodico" in rendered
    assert "Noticia seleccionada" not in rendered
    checkboxes = [checkbox.label for checkbox in app.checkbox]
    assert checkboxes[0] == noticia["title"]
