"""Shared TOON context, prompt, and result normalization for API providers."""

from datetime import datetime

import toon_format


def _crear_mensajes(noticias, tema, tags, medios):
    contexto = {
        "tema": tema,
        "tags": tags,
        "articulos": [
            {
                "medio": noticia["newspaper"],
                "titulo": noticia["title"],
                "fecha": noticia.get("date", "")[:10],
                "url": noticia["url"],
                "texto": (noticia.get("body") or noticia.get("content") or "")[:800],
            }
            for noticia in noticias
        ],
    }
    contexto_toon = toon_format.dumps(contexto)
    prompt = f"""Analiza todas las noticias del contexto. Resume hechos verificables, separa coincidencias de divergencias y no inventes datos.
Devuelve SOLO TOON válido, sin markdown, con exactamente estas claves y tipos:
- tema, fecha_analisis y resumen: texto.
- hechos_clave y coincidencias: objetos con claves numéricas ("0", "1", ...) y valores de texto.
- divergencias: objeto con claves numéricas y valores con aspecto (texto) y perspectivas (objeto medio -> texto).
- omisiones_relevantes: objeto con claves numéricas y valores con medio e informacion (texto).
- medios: objeto medio -> objeto con enfoque (texto) para cada uno de estos medios: {', '.join(medios)}. Usa exactamente sus nombres.
- estadisticas: objeto con total_articulos={len(noticias)} y total_medios={len(medios)}.
Para evitar tablas CSV ambiguas, representa cada lista como un objeto TOON cuyas claves sean índices numéricos entre comillas, empezando en "0"; usa {{}} si está vacía. No uses tablas ni sintaxis de listas TOON/YAML. No añadas otras claves."""

    return [
        {
            "role": "system",
            "content": (
                "Eres un analista objetivo de noticias. No infieras causas ni hechos que "
                "no aparezcan en las fuentes. Responde únicamente en TOON válido."
            ),
        },
        {
            "role": "user",
            "content": f"{prompt}\n\nContexto en TOON:\n{contexto_toon}",
        },
    ]


def _decodificar_respuesta(texto):
    texto = texto.strip()
    if texto.startswith("```"):
        texto = texto.split("\n", 1)[-1].removesuffix("```").strip()

    try:
        respuesta = toon_format.loads(texto, strict=False)
    except toon_format.ToonDecodeError as error:
        raise ValueError(f"No se pudo interpretar la respuesta TOON: {error}") from error

    if not isinstance(respuesta, dict):
        raise ValueError("La respuesta TOON debe ser un objeto.")
    if not isinstance(respuesta.get("resumen"), str):
        raise ValueError("La respuesta TOON no contiene un resumen válido.")

    for clave in ("hechos_clave", "coincidencias", "divergencias", "omisiones_relevantes"):
        valor = respuesta.get(clave)
        if isinstance(valor, dict) and all(str(indice).isdigit() for indice in valor):
            valor = [contenido for _, contenido in sorted(valor.items(), key=lambda par: int(par[0]))]
        respuesta[clave] = valor

    for clave in ("hechos_clave", "coincidencias"):
        if not isinstance(respuesta.get(clave), list) or not all(
            isinstance(item, str) for item in respuesta[clave]
        ):
            raise ValueError(f"La respuesta TOON no contiene una lista válida en '{clave}'.")
    if not isinstance(respuesta.get("divergencias"), list):
        raise ValueError("La respuesta TOON no contiene una lista válida en 'divergencias'.")
    if not isinstance(respuesta.get("omisiones_relevantes"), list):
        raise ValueError("La respuesta TOON no contiene una lista válida en 'omisiones_relevantes'.")

    divergencias = []
    for divergencia in respuesta["divergencias"]:
        if not isinstance(divergencia, dict):
            raise ValueError("Cada divergencia debe ser un objeto.")
        perspectivas = divergencia.get("perspectivas")
        if (
            not isinstance(divergencia.get("aspecto"), str)
            or not isinstance(perspectivas, dict)
            or not all(
                isinstance(medio, str) and isinstance(punto, str)
                for medio, punto in perspectivas.items()
            )
        ):
            raise ValueError("Cada divergencia debe incluir 'aspecto' y 'perspectivas' válidos.")
        divergencias.append({"aspecto": divergencia["aspecto"], "perspectivas": perspectivas})

    omisiones = []
    for omision in respuesta["omisiones_relevantes"]:
        if (
            not isinstance(omision, dict)
            or not isinstance(omision.get("medio"), str)
            or not isinstance(omision.get("informacion"), str)
        ):
            raise ValueError("Cada omisión debe incluir 'medio' e 'informacion' de texto.")
        omisiones.append({"medio": omision["medio"], "informacion": omision["informacion"]})

    return respuesta, divergencias, omisiones


def _corregir_respuesta_toon(texto, error):
    return [
        {
            "role": "system",
            "content": (
                "Convierte respuestas a TOON válido. Conserva los datos y devuelve "
                "solo TOON, sin markdown ni explicaciones."
            ),
        },
        {
            "role": "user",
            "content": (
                f"La respuesta no se pudo decodificar: {error}\n"
                "Reescríbela con esta estructura: tema, fecha_analisis y resumen "
                "como texto; hechos_clave, coincidencias, divergencias y "
                "omisiones_relevantes como objetos cuyas claves sean índices "
                "numéricos entre comillas (\"0\", \"1\", ...); medios como objeto "
                "de medio a enfoque; estadisticas con total_articulos y total_medios. "
                "No uses tablas CSV ni listas. Usa TOON, no YAML ni JSON.\n\n"
                f"Respuesta a corregir:\n{texto}"
            ),
        },
    ]


def analizar_con_modelo(noticias, tema, tags, model_name, llamar_modelo, callback_progreso=None):
    medios = sorted({noticia["newspaper"] for noticia in noticias})
    noticias_por_medio = {
        medio: [noticia for noticia in noticias if noticia["newspaper"] == medio]
        for medio in medios
    }

    if callback_progreso:
        callback_progreso(f"Preparando {len(noticias)} noticias en TOON...")

    messages = _crear_mensajes(noticias, tema, tags, medios)

    if callback_progreso:
        callback_progreso(f"Analizando {len(medios)} medios con {model_name}...")

    texto = llamar_modelo(model_name, messages)

    if callback_progreso:
        callback_progreso("Decodificando respuesta TOON...")

    try:
        respuesta, divergencias, omisiones = _decodificar_respuesta(texto)
    except ValueError as error:
        if callback_progreso:
            callback_progreso("Corrigiendo el formato TOON de la respuesta...")

        texto_corregido = llamar_modelo(
            model_name, _corregir_respuesta_toon(texto, error)
        )
        try:
            respuesta, divergencias, omisiones = _decodificar_respuesta(texto_corregido)
        except ValueError as error_corregido:
            raise ValueError(
                "No se pudo interpretar la respuesta TOON incluso después de "
                f"intentar corregirla: {error_corregido}"
            ) from error_corregido
    enfoques = respuesta.get("medios")
    if not isinstance(enfoques, dict):
        raise ValueError("La respuesta TOON no contiene un objeto válido en 'medios'.")

    medios_resultado = {}
    for medio, articulos in noticias_por_medio.items():
        datos_medio = enfoques.get(medio)
        enfoque = datos_medio.get("enfoque") if isinstance(datos_medio, dict) else None
        if not isinstance(enfoque, str):
            raise ValueError(f"Falta un enfoque válido para el medio '{medio}'.")
        medios_resultado[medio] = {
            "articulos": len(articulos),
            "enfoque": enfoque,
            "urls": [noticia["url"] for noticia in articulos],
        }

    analisis = {
        "tema": tema,
        "fecha_analisis": datetime.now().isoformat(),
        "resumen": respuesta["resumen"],
        "hechos_clave": respuesta["hechos_clave"],
        "coincidencias": respuesta["coincidencias"],
        "divergencias": divergencias,
        "omisiones_relevantes": omisiones,
        "medios": medios_resultado,
        "estadisticas": {
            "total_articulos": len(noticias),
            "total_medios": len(medios),
        },
    }

    if callback_progreso:
        callback_progreso(f"✓ Análisis completado ({len(noticias)} noticias, {len(medios)} medios)")
    return analisis
