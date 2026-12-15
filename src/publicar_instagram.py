"""Shim de compatibilidad.

La funcionalidad de Instagram vive en src/instagram/.
"""

from src.instagram.publicar_instagram import main


if __name__ == "__main__":
    raise SystemExit(main())
