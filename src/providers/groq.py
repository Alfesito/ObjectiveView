"""Groq chat-completions provider."""

import os

from .common import analizar_con_modelo
from .http import post_json_with_retry
from .modelos import obtener_modelo_por_id

URL = "https://api.groq.com/openai/v1/chat/completions"


def llamar_groq_con_retry(model_name, messages, max_retries=5):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("No se encontró GROQ_API_KEY en las variables de entorno.")

    result = post_json_with_retry(
        URL,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        payload={
            "model": model_name,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 8000,
        },
        max_retries=max_retries,
    )
    try:
        return result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, AttributeError, TypeError) as error:
        raise RuntimeError("La respuesta de Groq no contiene texto generado.") from error


def analizar(
    noticias,
    tema,
    tags,
    model_name,
    callback_progreso=None,
    contexto_adicional="",
):
    modelo = obtener_modelo_por_id("Groq", model_name)
    if modelo is None:
        raise ValueError(f"Modelo Groq no configurado: {model_name}")
    if not modelo["puede_generar_analisis"]:
        raise ValueError(
            "Llama Prompt Guard es un clasificador y no puede generar análisis TOON."
        )

    return analizar_con_modelo(
        noticias,
        tema,
        tags,
        model_name,
        lambda model, messages: llamar_groq_con_retry(model, messages),
        callback_progreso,
        contexto_adicional,
    )
