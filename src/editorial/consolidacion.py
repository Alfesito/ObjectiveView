from datetime import datetime
from collections import Counter
from src.modelos.consolidado import AnalisisConsolidado
from src.modelos.contratos_llm import AnalisisConsolidadoLLM
from src.agentes.contextos import compactar_analisis_para_consolidacion


def _articulos_analizados(noticias):
    return [{"id": noticia.get("id"), "url": noticia.get("url")} for noticia in noticias]


def _cobertura_por_medio(medios, total):
    return {
        medio: {
            "articulos": cantidad,
        }
        for medio, cantidad in medios.items()
    }


def consolidar(seleccion, analisis, evidencias, modelo_usado=None):
    if not analisis or len(analisis) != len(seleccion.noticias):
        raise ValueError("Falta un análisis individual.")
    medios = Counter(
        n.get("newspaper") for n in seleccion.noticias
        if isinstance(n.get("newspaper"), str) and n.get("newspaper")
    )
    registro = {
        "tema": ", ".join(t.tag for t in seleccion.tags),
        "fecha_analisis": datetime.now().isoformat(),
        "total_articulos": len(analisis),
        "resumen_objetivo": None,
        "analisis_5w1h": None,
        "puntos_comunes": None,
        "divergencias": None,
        "cobertura_por_medio": _cobertura_por_medio(medios, len(analisis)),
        "distribucion_articulos_por_medio": dict(medios),
        "estadisticas": {"total_articulos_analizados": len(analisis)},
        "lista_medios": list(medios),
        "medios_unicos": len(medios),
        "modelo_usado": modelo_usado,
        "metodo": "análisis individual, revisión humana y consolidación estructurada",
        "metadata": {"version": 1},
        "noticias_analizadas": len(analisis),
        "tags_seleccionados": [t.tag for t in seleccion.tags],
        "articulos_analizados": _articulos_analizados(seleccion.noticias),
    }
    return registro


def consolidar_con_proveedor(
    seleccion, analisis, evidencias, proveedor, titulo_editorial=None
):
    contexto = {
        "referencias_articulos": [
            {"id": noticia.get("id")} for noticia in seleccion.noticias
        ],
        "analisis_individuales": compactar_analisis_para_consolidacion(analisis),
        "tags": seleccion.tags,
        "titulo_editorial": titulo_editorial,
    }
    salida = proveedor.generar_json(
        "Consolida únicamente los análisis individuales, incertidumbres, "
        "contradicciones y referencias recibidas. Devuelve JSON editorial "
        "conciso con solo resumen_objetivo, analisis_5w1h, puntos_comunes, "
        "divergencias. Cada lista como máximo 5 elementos. "
        "analisis_5w1h DEBE ser un objeto con exactamente estas seis claves: "
        "que, quien, cuando, donde, por_que y como. No uses nombres de personas, "
        "organizaciones o lugares como claves. En quien indica los actores "
        "relevantes; no confundas quien con por_que. Si un dato no aparece, usa null. "
        "No repitas contenido entre campos; conserva discrepancias relevantes "
        "sin inventar reconciliaciones. No devuelvas URLs, referencias, fechas, "
        "conteos, porcentajes, medios ni metadatos: Python los calculará.",
        contexto,
        AnalisisConsolidadoLLM,
    )
    if hasattr(salida, "model_dump"):
        salida = salida.model_dump()
    elif hasattr(salida, "dict"):
        salida = salida.dict()
    if not isinstance(salida, dict):
        raise ValueError("La consolidación del proveedor no es estructurada.")
    base = consolidar(seleccion, analisis, evidencias, getattr(proveedor, "nombre_modelo", None))
    campos_llm = (
        "resumen_objetivo",
        "analisis_5w1h",
        "puntos_comunes",
        "divergencias",
    )
    base.update({campo: salida[campo] for campo in campos_llm if campo in salida})
    base["articulos_analizados"] = _articulos_analizados(seleccion.noticias)
    return base
