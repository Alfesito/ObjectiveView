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
    "Openai GPT oss 20b": {
        "proveedor": "Groq",
        "id": "openai/gpt-oss-20b",
        "puede_generar_analisis": True,
    },
    "Openai GPT oss 120b": {
        "proveedor": "Groq",
        "id": "openai/gpt-oss-120b",
        "puede_generar_analisis": True,
    },
    "Qwen 3.8 27B": {
        "proveedor": "Groq",
        "id": "qwen/qwen3.8-27b",
        "puede_generar_analisis": True,
    },
    "Llama Prompt Guard 2 22M": {
        "proveedor": "Groq",
        "id": "meta-llama/llama-prompt-guard-2-22m",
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
