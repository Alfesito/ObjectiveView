"""Genera un análisis de noticias a partir de IDs seleccionados.

Permite usar el mismo flujo de análisis que la interfaz gráfica, pero pasando
los IDs de las noticias como parámetro.
"""

from __future__ import annotations

import argparse
import json
import sys

from src.providers import analizar
from src.topic import Topic
from src.utils import (
    cargar_noticias,
    cargar_noticias_toon,
    cargar_tags,
    extraer_tags_unicos,
    guardar_analisis,
    seleccionar_noticias_por_ids,
)


def generar_analisis_por_ids(
    ids,
    tema,
    modelo,
    tags=None,
    contexto_adicional="",
    noticias=None,
    callback_progreso=None,
    fuente="json",
    tags_permitidos=None,
):
    """Genera un análisis usando solo noticias cuyos IDs se indican.

    El resultado es el mismo diccionario normalizado que produce la interfaz
    gráfica, porque reutiliza `Topic` y la fachada de proveedores.

    `tags_permitidos` limita qué tags de noticias se guardan en `tags_noticias`.
    Si es None, se carga el catálogo oficial de tags.
    """
    if not isinstance(tema, str) or not tema.strip():
        raise ValueError("Debes indicar un tema no vacío.")

    if noticias is None:
        if fuente == "toon":
            noticias_disponibles = cargar_noticias_toon()
        else:
            noticias_disponibles = cargar_noticias()
    else:
        noticias_disponibles = noticias

    if tags_permitidos is None:
        tags_permitidos = cargar_tags()

    noticias_seleccionadas = seleccionar_noticias_por_ids(noticias_disponibles, ids)
    topic = Topic.from_selection(tema, tags or [], noticias_seleccionadas)
    analisis = analizar(
        modelo,
        *topic.to_provider_inputs(),
        callback_progreso=callback_progreso,
        contexto_adicional=contexto_adicional,
    )
    if isinstance(analisis, dict):
        analisis["tags_noticias"] = extraer_tags_unicos(
            noticias_seleccionadas, tags_permitidos=tags_permitidos
        )
    return analisis


def _construir_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Genera el análisis de noticias por IDs (mismo resultado que la GUI). "
            "Solo se admite el campo 'id' de cada noticia."
        )
    )
    parser.add_argument(
        "--ids",
        nargs="+",
        required=True,
        help="IDs de noticias a analizar (solo campo id).",
    )
    parser.add_argument("--tema", required=True, help="Título/tema del análisis.")
    parser.add_argument(
        "--modelo",
        required=True,
        help="Nombre del modelo configurado (ej.: 'Gemini 3.8 Flash').",
    )
    parser.add_argument(
        "--tags",
        nargs="*",
        default=[],
        help="Tags asociados al tema (opcional).",
    )
    parser.add_argument(
        "--contexto-adicional",
        default="",
        help="Contexto adicional para orientar el análisis (opcional).",
    )
    parser.add_argument(
        "--fuente",
        choices=["json", "toon"],
        default="json",
        help="Fuente de datos: json (NEWS_JSON_URL) o toon (NEWS_TOON_URL).",
    )
    parser.add_argument(
        "--guardar",
        action="store_true",
        help="Guarda el análisis en el histórico tras generarlo (acción explícita).",
    )
    return parser


def main(argv=None):
    parser = _construir_parser()
    args = parser.parse_args(argv)

    analisis = generar_analisis_por_ids(
        ids=args.ids,
        tema=args.tema,
        modelo=args.modelo,
        tags=args.tags,
        contexto_adicional=args.contexto_adicional,
        fuente=args.fuente,
    )

    salida = {"analisis": analisis, "guardado": None}
    if args.guardar:
        accion, total = guardar_analisis(analisis)
        salida["guardado"] = {"accion": accion, "total": total}

    json.dump(salida, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
