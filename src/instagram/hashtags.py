"""Utilidades para generar y mostrar hashtags de noticias.

Funcionalidad de Instagram: añade hashtags al final de una noticia sin
modificar su contenido original.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional

import requests

from src.utils import TAGS_JSON_URL

# Cache en memoria para evitar peticiones repetidas al diccionario.
_TAG_DICTIONARY_CACHE: Optional[List[str]] = None


def _normalizar_texto_busqueda(valor: Any) -> str:
    """Normaliza texto para comparar sin mayúsculas, tildes ni puntuación."""
    if not isinstance(valor, str):
        return ""

    texto = unicodedata.normalize("NFKD", valor).casefold()
    texto = "".join(caracter for caracter in texto if not unicodedata.combining(caracter))
    texto = "".join(caracter if caracter.isalnum() else " " for caracter in texto)
    return " ".join(texto.split())


def _texto_contiene_termino(texto: Any, termino_normalizado: str) -> bool:
    """Comprueba coincidencia de palabra/frase completa dentro de un texto."""
    if not termino_normalizado or not isinstance(texto, str) or not texto.strip():
        return False
    return f" {termino_normalizado} " in f" {_normalizar_texto_busqueda(texto)} "


def cargar_diccionario_tags(url: str = TAGS_JSON_URL, timeout: int = 30) -> List[str]:
    """Carga y cachea las claves del diccionario de tags.

    Devuelve una lista vacía si el diccionario no está disponible.
    """
    global _TAG_DICTIONARY_CACHE
    if _TAG_DICTIONARY_CACHE is not None:
        return list(_TAG_DICTIONARY_CACHE)

    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        datos = response.json()
    except Exception:
        return []

    if not isinstance(datos, dict):
        return []

    claves = [clave for clave in datos.keys() if isinstance(clave, str) and clave.strip()]
    _TAG_DICTIONARY_CACHE = claves
    return list(_TAG_DICTIONARY_CACHE)


def limpiar_cache_diccionario_tags() -> None:
    """Limpia la caché del diccionario (útil para tests)."""
    global _TAG_DICTIONARY_CACHE
    _TAG_DICTIONARY_CACHE = None


def normalizar_hashtag(tag: Any) -> str:
    """Convierte un tag en hashtag (#PascalCase/compacto) sin tildes ni puntuación."""
    if not isinstance(tag, str):
        return ""

    texto = unicodedata.normalize("NFKD", tag).casefold()
    texto = "".join(caracter for caracter in texto if not unicodedata.combining(caracter))
    # Separar por cualquier cosa que no sea alfanumérica.
    partes = [parte for parte in re.split(r"[^a-zA-Z0-9]+", texto) if parte]
    if not partes:
        return ""

    # Mantener legibilidad: capitalizar palabras y unir.
    cuerpo = "".join(parte[:1].upper() + parte[1:] for parte in partes)
    if not cuerpo:
        return ""
    # Los hashtags no deben empezar por dígito únicamente; si empieza por dígito, prefijar.
    if cuerpo[0].isdigit():
        cuerpo = f"Tag{cuerpo}"
    return f"#{cuerpo}"


def _deduplicar_por_normalizado(tags: Iterable[Any]) -> List[str]:
    """Elimina duplicados conservando el primer texto original."""
    vistos = set()
    resultado: List[str] = []
    for tag in tags or []:
        if not isinstance(tag, str):
            continue
        limpio = tag.strip()
        if not limpio:
            continue
        clave = _normalizar_texto_busqueda(limpio)
        if not clave or clave in vistos:
            continue
        vistos.add(clave)
        resultado.append(limpio)
    return resultado


def extraer_hashtags_de_tags(tags: Any, max_hashtags: int = 8) -> List[str]:
    """Convierte una lista de tags de noticia en hashtags."""
    tags_lista: List[str] = []
    if isinstance(tags, str):
        tags_lista = [tags]
    elif isinstance(tags, (list, tuple, set)):
        tags_lista = [t for t in tags if isinstance(t, str)]

    hashtags: List[str] = []
    vistos = set()
    for tag in _deduplicar_por_normalizado(tags_lista):
        hashtag = normalizar_hashtag(tag)
        if not hashtag:
            continue
        clave = hashtag.casefold()
        if clave in vistos:
            continue
        vistos.add(clave)
        hashtags.append(hashtag)
        if len(hashtags) >= max_hashtags:
            break
    return hashtags


def extraer_hashtags_de_body(
    body: Any,
    diccionario_tags: Optional[Iterable[str]] = None,
    max_hashtags: int = 8,
) -> List[str]:
    """Busca tags del diccionario dentro del body y devuelve hashtags."""
    if not isinstance(body, str) or not body.strip():
        return []

    if diccionario_tags is None:
        diccionario_tags = cargar_diccionario_tags()

    candidatos: List[tuple[int, int, str]] = []
    for indice, tag in enumerate(diccionario_tags or []):
        if not isinstance(tag, str) or not tag.strip():
            continue
        termino_normalizado = _normalizar_texto_busqueda(tag)
        if not termino_normalizado:
            continue
        if _texto_contiene_termino(body, termino_normalizado):
            # Priorizar términos más específicos (más palabras/caracteres).
            especificidad = len(termino_normalizado.split())
            longitud = len(termino_normalizado)
            candidatos.append((especificidad, longitud, indice, tag))

    # Más específicos primero; en empate, aparición más temprana en diccionario.
    candidatos.sort(key=lambda item: (-item[0], -item[1], item[2]))

    hashtags: List[str] = []
    vistos = set()
    for _, _, _, tag in candidatos:
        hashtag = normalizar_hashtag(tag)
        if not hashtag:
            continue
        clave = hashtag.casefold()
        if clave in vistos:
            continue
        vistos.add(clave)
        hashtags.append(hashtag)
        if len(hashtags) >= max_hashtags:
            break
    return hashtags


def obtener_hashtags_noticia(
    noticia: Any,
    diccionario_tags: Optional[Iterable[str]] = None,
    max_hashtags: int = 8,
) -> List[str]:
    """Obtiene hashtags de una noticia.

    - Si la noticia tiene tags, los usa.
    - Si no tiene tags, busca coincidencias del diccionario en el body.
    """
    if not isinstance(noticia, dict):
        return []

    tags = noticia.get("tags")
    hashtags = extraer_hashtags_de_tags(tags, max_hashtags=max_hashtags)
    if hashtags:
        return hashtags

    body = noticia.get("body") or noticia.get("content") or ""
    return extraer_hashtags_de_body(
        body,
        diccionario_tags=diccionario_tags,
        max_hashtags=max_hashtags,
    )


def formatear_hashtags(hashtags: Iterable[str]) -> str:
    """Formatea hashtags como una línea separada por espacios."""
    lista = [h for h in (hashtags or []) if isinstance(h, str) and h.strip()]
    return " ".join(lista)


def texto_con_hashtags(
    texto: Any,
    noticia: Any,
    diccionario_tags: Optional[Iterable[str]] = None,
    max_hashtags: int = 8,
) -> str:
    """Devuelve el texto original con hashtags al final (sin mutar la noticia)."""
    base = texto if isinstance(texto, str) and texto.strip() else ""
    if not base:
        base = "Sin cuerpo disponible."

    hashtags = obtener_hashtags_noticia(
        noticia,
        diccionario_tags=diccionario_tags,
        max_hashtags=max_hashtags,
    )
    if not hashtags:
        return base

    return f"{base.rstrip()}\n\n{formatear_hashtags(hashtags)}"
