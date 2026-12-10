"""Google Gemini Interactions API provider."""

import os

from .common import analizar_con_modelo
from .http import post_json_with_retry
from .modelos import obtener_modelo_por_id

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def llamar_gemini_con_retry(model_name, messages, max_retries=3):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "Falta GEMINI_API_KEY. Añádela a config/.env y reinicia la aplicación."
        )

    system_instruction = next(
        (message["content"] for message in messages if message["role"] == "system"),
        "",
    )
    input_text = "\n\n".join(
        message["content"] for message in messages if message["role"] == "user"
    )
    result = post_json_with_retry(
        URL,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        payload={
            "model": model_name,
            "input": input_text,
            "system_instruction": system_instruction,
            "generation_config": {
                "temperature": 0.3,
                "max_output_tokens": 8000,
                "thinking_level": "low",
            },
        },
        max_retries=max_retries,
    )

    if result.get("status") != "completed":
        raise RuntimeError(
            f"Gemini terminó con estado '{result.get('status', 'desconocido')}': "
            f"{result.get('error', 'sin detalles')}"
        )

    textos = [
        bloque["text"]
        for paso in result.get("steps", [])
        if paso.get("type") == "model_output"
        for bloque in paso.get("content", [])
        if bloque.get("type") == "text" and isinstance(bloque.get("text"), str)
    ]
    if not textos:
        raise RuntimeError("La respuesta de Gemini no contiene texto generado.")
    return "\n".join(textos).strip()


def analizar(
    noticias,
    tema,
    tags,
    model_name,
    callback_progreso=None,
    contexto_adicional="",
):
    if obtener_modelo_por_id("Gemini", model_name) is None:
        raise ValueError(f"Modelo Gemini no configurado: {model_name}")

    return analizar_con_modelo(
        noticias,
        tema,
        tags,
        model_name,
        lambda model, messages: llamar_gemini_con_retry(model, messages),
        callback_progreso,
        contexto_adicional,
    )
