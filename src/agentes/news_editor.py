from src.modelos.articulo import ArticuloEditorial
from src.modelos.contratos_llm import ArticuloLLM
from src.agentes.prompts_runtime import cargar_skill_runtime
from src.errores import ErrorProveedor
from src.agentes.contextos import compactar_consolidado, serializar


def redactar(analisis_consolidado, evidencias, proveedor=None, titulo_editorial=None):
    evidencias = [e for e in evidencias if e.get("estado") != "rechazada"]
    if proveedor:
        salida = proveedor.generar_json(
            "Redacta un artículo periodístico.\n" + cargar_skill_runtime("news-writing"), {
            "analisis": compactar_consolidado(analisis_consolidado),
            "evidencias": serializar(evidencias),
            "titulo_editorial": titulo_editorial,
            }, ArticuloLLM)
        if hasattr(salida, "model_dump"):
            salida = salida.model_dump()
        elif hasattr(salida, "dict"):
            salida = salida.dict()
        if isinstance(salida, ArticuloEditorial):
            return salida
        if isinstance(salida, dict):
            obligatorios = ("titular", "entradilla", "cuerpo", "contexto", "referencias")
            if any(not salida.get(campo) for campo in obligatorios):
                raise ErrorProveedor("El artículo devuelto está incompleto.")
            return ArticuloEditorial(**salida)
        if salida is not None:
            raise ErrorProveedor("News Editor no devolvió un artículo estructurado.")
    referencias = analisis_consolidado.get("articulos_analizados", [])
    return ArticuloEditorial(
        titular=analisis_consolidado.get("tema") or "Artículo sin titular",
        entradilla="La información disponible se presenta con sus atribuciones.",
        cuerpo="El material confirmado no contiene suficiente información para ampliar el artículo.",
        contexto="El texto se limita a las fuentes incluidas en el análisis.",
        atribuciones=[{"fuente": r.get("newspaper"), "url": r.get("url")} for r in referencias],
        referencias=referencias,
        incertidumbres=["La redacción requiere evidencia editorial suficiente."],
    )


def revisar_articulo(articulo, revision, proveedor=None):
    if not revision.required_changes:
        return articulo
    if proveedor and hasattr(proveedor, "generar_revision"):
        nuevo = proveedor.generar_revision(articulo, revision)
        if isinstance(nuevo, ArticuloEditorial):
            nuevo.version = articulo.version + 1
            return nuevo
    # Sin proveedor editorial no se inventa una corrección: se conserva el
    # artículo y la siguiente iteración sigue requiriendo intervención.
    return articulo
