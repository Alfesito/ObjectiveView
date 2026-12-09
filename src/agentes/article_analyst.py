from src.modelos.analisis import AnalisisIndividual, Afirmacion
from src.modelos.contratos_llm import AnalisisIndividualLLM
from src.errores import ErrorProveedor
from src.agentes.prompts_runtime import cargar_skill_runtime
from src.agentes.contextos import compactar_noticia


def analizar_noticia(noticia, proveedor=None):
    indice = noticia.get("_indice_original", 0)
    referencia = {
        "indice_original": indice,
        "id_original": noticia.get("id"),
        "url": noticia.get("url"),
        "newspaper": noticia.get("newspaper"),
        "date": noticia.get("date"),
        "author": noticia.get("author"),
    }
    if proveedor is None:
        return AnalisisIndividual(indice, referencia, resumen=None)
    salida = proveedor.generar_json(
        "Analiza exclusivamente esta noticia. Devuelve un JSON MUY CONCISO con "
        "solo estas claves: resumen, actores, hechos, incertidumbres y "
        "afirmaciones. Incluye como máximo 5 hechos y 5 afirmaciones. Cada "
        "afirmación debe tener claim_id, texto, pasaje_apoyo y tipo. No copies "
        "el artículo completo ni inventes datos.\n"
        "Criterios editoriales autorizados:\n"
        + cargar_skill_runtime("article-analysis"),
        compactar_noticia(noticia),
        AnalisisIndividualLLM,
    )
    if hasattr(salida, "model_dump"):
        salida = salida.model_dump()
    elif hasattr(salida, "dict"):
        salida = salida.dict()
    if isinstance(salida, AnalisisIndividual):
        return salida
    if not isinstance(salida, dict):
        raise ErrorProveedor("La respuesta del Article Analyst no es estructurada.")
    afirmaciones = []
    for posicion, claim in enumerate(salida.get("afirmaciones", [])):
        if not isinstance(claim, dict):
            raise ErrorProveedor("Una afirmación del análisis no es un objeto.")
        afirmaciones.append(
            Afirmacion(
                claim_id=claim.get("claim_id", f"{indice}:claim:{posicion}"),
                texto=claim.get("texto", ""),
                pasaje_apoyo=claim.get("pasaje_apoyo"),
                articulo_id=claim.get("articulo_id", noticia.get("id")),
                url_fuente=claim.get("url_fuente", noticia.get("url")),
                hablante=claim.get("hablante"),
                tipo=claim.get("tipo"),
            )
        )
    valores = {
        campo: salida.get(campo, [])
        for campo in (
            "hechos", "actores", "fechas", "lugares", "cifras",
            "declaraciones", "fuentes_citadas", "opiniones", "incertidumbres",
            "contradicciones", "personas", "organizaciones", "citas",
            "informacion_no_disponible", "contradicciones_internas",
        )
    }
    return AnalisisIndividual(
        indice, referencia, salida.get("resumen"), afirmaciones=afirmaciones,
        hecho_principal=salida.get("hecho_principal"),
        acontecimiento=salida.get("acontecimiento"),
        que=salida.get("que"), quien=salida.get("quien"),
        cuando=salida.get("cuando"), donde=salida.get("donde"),
        por_que=salida.get("por_que"), como=salida.get("como"),
        **valores
    )
