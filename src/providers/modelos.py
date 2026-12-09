"""Catálogo central de modelos disponibles en la interfaz."""

MODELOS = {
    "Gemini 3.8 Flash": {
        "proveedor": "Gemini",
        "id": "gemini-3.8-flash",
        "puede_generar_analisis": True,
    },
    "Gemini 3.1 Flash-Lite": {
        "proveedor": "Gemini",
        "id": "gemini-3.1-flash-lite",
        "puede_generar_analisis": True,
    },
    "Llama Prompt Guard 2 22M": {
        "proveedor": "Groq",
        "id": "meta-llama/llama-prompt-guard-2-22m",
        "puede_generar_analisis": False,
    },
    "Llama Prompt Guard 2 86M": {
        "proveedor": "Groq",
        "id": "meta-llama/llama-prompt-guard-2-86m",
        "puede_generar_analisis": False,
    },
}


def obtener_modelo_por_id(proveedor, model_id):
    return next(
        (
            modelo
            for modelo in MODELOS.values()
            if modelo["proveedor"] == proveedor and modelo["id"] == model_id
        ),
        None,
    )
