from src.editorial.consolidacion import consolidar
from src.modelos.seleccion import SeleccionConfirmada, TagSeleccionado


def test_python_construye_metadatos_sin_llm():
    seleccion = SeleccionConfirmada(
        tags=[TagSeleccionado("Migración", ["Migración"])],
        noticias=[
            {
                "_indice_original": 0,
                "id": "n1",
                "url": "https://ejemplo.test/1",
                "title": "Titular",
                "newspaper": "Medio",
                "date": "2026-01-31",
                "body": "contenido",
            }
        ],
        coincidencias={},
        diagnosticos=[],
    )
    registro = consolidar(seleccion, [{"resumen": "síntesis"}], [])
    assert registro["articulos_analizados"] == [
        {
            "id": "n1",
            "url": "https://ejemplo.test/1",
        }
    ]
    assert not any(
        campo in registro
        for campo in (
            "sesgo_detectado",
            "analisis_individuales",
            "evidencias_validadas",
            "diagnosticos",
            "analisis_sentimiento",
            "incertidumbres",
            "divergencias_principales",
            "referencias",
        )
    )
    assert registro["cobertura_por_medio"]["Medio"] == {"articulos": 1}
    assert registro["fecha_analisis"]
    assert registro["metadata"]["version"] == 1
