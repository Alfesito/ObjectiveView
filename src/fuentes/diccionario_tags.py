from collections.abc import Callable
from typing import Any

from src.modelos.seleccion import TagSeleccionado
from src.errores import ErrorEstructura


def cargar_diccionario_tags(transporte: Callable[[str], Any]) -> dict[str, TagSeleccionado]:
    datos = transporte("")
    if not isinstance(datos, dict):
        raise ErrorEstructura("El diccionario de tags debe tener una raíz objeto JSON.")
    resultado = {}
    for tag, valores in datos.items():
        if not isinstance(tag, str) or not tag.strip():
            continue
        if not isinstance(valores, dict):
            continue
        if not all(
            isinstance(valores.get(campo), int)
            and not isinstance(valores.get(campo), bool)
            and valores.get(campo) >= 0
            for campo in ("title", "subtitle", "total")
        ):
            continue
        resultado[tag] = TagSeleccionado(tag, [tag])
    return resultado


def terminos_de_matching(tag: TagSeleccionado):
    termino = getattr(tag, "tag", None)
    if not isinstance(termino, str) or not termino:
        return [], {"codigo": "TAG_SIN_TERMINO", "mensaje": "El tag no tiene término válido."}
    return [termino], None
