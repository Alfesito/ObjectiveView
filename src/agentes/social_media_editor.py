from src.modelos.articulo import BorradorX


def adaptar(articulo, aprobacion_editorial, limite_caracteres=None):
    if not aprobacion_editorial.aprobacion_explicita:
        raise ValueError("El artículo no tiene aprobación editorial humana.")
    texto = articulo.titular + ": " + articulo.entradilla
    if limite_caracteres is not None and len(texto) > limite_caracteres:
        raise ValueError("El borrador supera el límite configurado para X.")
    return BorradorX(texto, 1, fuente_articulo_version=articulo.version)
