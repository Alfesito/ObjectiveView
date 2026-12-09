from pathlib import Path


RUTA_DOCUMENTO = Path("docs/esquemas-fuentes.md")


def test_documenta_el_mapeo_verificado_del_diccionario():
    contenido = RUTA_DOCUMENTO.read_text(encoding="utf-8")

    requisitos = (
        "tag_dictionary.json",
        "raíz es un objeto JSON",
        "title",
        "subtitle",
        "total",
        "title + subtitle",
        "total == 0",
        "terminos_de_matching(tag) == [tag]",
        "no hay variantes explícitas",
        "dictionary {}",
        "no se usa fallback",
    )

    for requisito in requisitos:
        assert requisito in contenido


def test_documenta_la_url_y_un_comando_reproducible_de_verificacion():
    contenido = RUTA_DOCUMENTO.read_text(encoding="utf-8")

    assert (
        "https://raw.githubusercontent.com/Alfesito/News_Intelligence/"
        "refs/heads/main/data/tag_dictionary.json"
    ) in contenido
    assert "python3 -c" in contenido
    assert "urllib.request.urlopen" in contenido
    assert "json.load" in contenido


def test_documenta_esquema_de_noticias_y_historico():
    contenido = RUTA_DOCUMENTO.read_text(encoding="utf-8")
    for requisito in (
        "noticias_72h.json",
        "raíz es un array JSON",
        "indice_original",
        "image",
        "body",
        "analisis_historico.json",
        "metadata.version",
        "append-only",
        "escritura atómica",
    ):
        assert requisito in contenido
