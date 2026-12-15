"""Publica en Instagram los análisis pendientes de data/analisis_noticias.json.

Uso:
  python -m src.publicar_instagram
  python -m src.publicar_instagram --dry-run
"""

from __future__ import annotations

import argparse
import json
import sys

from src.instagram import publicar_pendientes_en_instagram
from src.utils import cargar_noticias_toon


def _construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Publica automáticamente en Instagram los artículos nuevos pendientes del JSON."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra qué se publicaría sin llamar a Instagram.",
    )
    parser.add_argument(
        "--limite",
        type=int,
        default=None,
        help="Máximo de artículos a procesar (opcional).",
    )
    parser.add_argument(
        "--sin-resolver-imagenes",
        action="store_true",
        help="No carga el TOON para resolver imágenes (usa solo URLs guardadas en el análisis).",
    )
    return parser


def main(argv=None) -> int:
    parser = _construir_parser()
    args = parser.parse_args(argv)

    noticias = None
    if not args.sin_resolver_imagenes:
        try:
            print("Cargando noticias desde TOON para resolver imágenes...")
            noticias = cargar_noticias_toon()
            print(f"Noticias cargadas: {len(noticias)}")
        except Exception as e:
            print(f"AVISO: no se pudo cargar el TOON ({e}). Se intentará sin resolver imágenes.")

    resumen = publicar_pendientes_en_instagram(
        limite=args.limite,
        dry_run=args.dry_run,
        noticias=noticias,
    )
    json.dump(resumen, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if resumen.get("fallidos", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
