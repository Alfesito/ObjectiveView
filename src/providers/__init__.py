"""Provider registry for analysis APIs."""

from .gemini import analizar as analizar_con_gemini
from .groq import analizar as analizar_con_groq
from .modelos import MODELOS

PROVIDERS = {
    "Gemini": analizar_con_gemini,
    "Groq": analizar_con_groq,
}


def analizar(
    nombre_modelo,
    noticias,
    tema,
    tags,
    callback_progreso=None,
    contexto_adicional="",
):
    """Run the selected analysis-capable model through its provider adapter."""
    try:
        modelo = MODELOS[nombre_modelo]
    except KeyError as error:
        disponibles = ", ".join(MODELOS)
        raise ValueError(
            f"Modelo '{nombre_modelo}' no disponible. Opciones: {disponibles}"
        ) from error

    if not modelo["puede_generar_analisis"]:
        raise ValueError(
            f"{nombre_modelo} es un clasificador y no puede generar el análisis TOON. "
            "Selecciona un modelo Gemini generativo."
        )

    analizar_proveedor = PROVIDERS[modelo["proveedor"]]
    return analizar_proveedor(
        noticias,
        tema,
        tags,
        modelo["id"],
        callback_progreso=callback_progreso,
        contexto_adicional=contexto_adicional,
    )
