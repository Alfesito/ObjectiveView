"""Versiones compactas de las skills para reducir el contexto enviado a Ollama.

Los documentos completos en `.agents/skills/` se conservan como referencia.
"""

SKILLS_RUNTIME = {
    "article-analysis": """Analiza solo la noticia recibida. No inventes datos ni mezcles noticias.
Devuelve JSON conciso con resumen, actores, hechos, incertidumbres y afirmaciones.
Incluye como máximo 5 hechos y 5 afirmaciones.
Cada afirmación: claim_id, texto, pasaje_apoyo (cita literal si existe),
tipo ∈ hecho|opinion|atribuida|interpretacion|desconocida.
Distingue afirmaciones confirmadas por la noticia, opinión, atribución e
incertidumbre. No inventes citas, referencias ni contexto.""",
    "news-writing": """Redacta en español natural, profesional, neutral y conciso usando solo los
análisis individuales, incertidumbres y referencias recibidas. No inventes hechos, cifras,
nombres, fechas, citas, fuentes, contexto ni conclusiones. Conserva atribuciones
reales, perspectivas relevantes, diferencias entre fuentes, contradicciones e
incertidumbres. Distingue hecho, declaración, acusación, opinión y no verificado.
Una fuente no es independiente solo porque haya varios medios si reproduce la
misma información. Prioriza la información relevante; evita repetición, lenguaje
sensacionalista, adjetivos innecesarios, introducción y conclusión genéricas.
Ordena hechos por importancia y ofrece contexto relevante. Atribuye a sus
fuentes. Respeta contradicciones e incertidumbres; no presentes como confirmado
lo que no lo está. Respeta `titulo_editorial` como
contexto, sin hacer matching.
Devuelve JSON con titular, subtitulo (o null), entradilla, cuerpo, contexto,
atribuciones, referencias e incertidumbres. `cuerpo` contiene párrafos con
jerarquía; `contexto` contiene antecedentes relevantes; `referencias` solo usa
datos disponibles; no inventes `claim_id`, `source_references` ni metadatos.
Antes de responder verifica nombres, fechas, cifras, atribuciones, fuentes,
contradicciones, incertidumbres y ausencia de afirmaciones inventadas.""",
}


def cargar_skill_runtime(nombre: str) -> str:
    """Devuelve la instrucción compacta; no lee ni ejecuta contenido externo."""
    if nombre not in SKILLS_RUNTIME:
        raise ValueError("Skill runtime no autorizada.")
    return SKILLS_RUNTIME[nombre]
