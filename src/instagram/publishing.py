"""Publicación automática de análisis en Instagram (Graph API).

Usa las URLs de imagen originales de las noticias como fuente de la imagen.
La API de Instagram requiere que image_url sea pública y accesible por HTTPS.
"""

from __future__ import annotations

import os
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

import requests
from dotenv import load_dotenv
from pathlib import Path

from src.utils import (
    ANALISIS_FILE,
    ELPANORAMAX_BASE_URL,
    _escribir_json_atomico,
    _leer_archivo_analisis,
    cargar_noticias_toon,
    inicializar_almacenamiento,
    obtener_id_noticia,
    url_noticia_elpanoramax,
)
from .hashtags import formatear_hashtags, obtener_hashtags_noticia

load_dotenv()
load_dotenv(Path(__file__).resolve().parents[2] / "config" / ".env")

GRAPH_API_VERSION = os.getenv("INSTAGRAM_GRAPH_API_VERSION", "v21.0")
GRAPH_API_HOST = os.getenv("INSTAGRAM_GRAPH_API_HOST", "https://graph.instagram.com")
ELPANORAMAX_URL = ELPANORAMAX_BASE_URL
MAX_CAPTION_LENGTH = 2200
MAX_RESUMEN_CHARS = 700


def _config_instagram() -> Dict[str, str]:
    access_token = (os.getenv("INSTAGRAM_ACCESS_TOKEN") or "").strip()
    user_id = (os.getenv("INSTAGRAM_USER_ID") or "").strip()
    faltantes = []
    if not access_token:
        faltantes.append("INSTAGRAM_ACCESS_TOKEN")
    if not user_id:
        faltantes.append("INSTAGRAM_USER_ID")
    if faltantes:
        raise ValueError(
            "Faltan variables de entorno para Instagram: " + ", ".join(faltantes)
        )
    return {"access_token": access_token, "user_id": user_id}


def _normalizar_espacios(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "")).strip()


def _extraer_parrafo_resumen(analisis: Dict[str, Any]) -> str:
    """Devuelve un párrafo breve para el pie de foto."""
    secciones = analisis.get("secciones")
    candidatos: List[str] = []
    if isinstance(secciones, dict):
        for clave in ("contexto", "desarrollo", "situacion_actual", "cronologia"):
            valor = secciones.get(clave)
            if isinstance(valor, str) and valor.strip():
                candidatos.append(valor)
    resumen = analisis.get("resumen")
    if isinstance(resumen, str) and resumen.strip():
        candidatos.append(resumen)

    texto = ""
    for candidato in candidatos:
        # primer párrafo no vacío
        bloques = [b.strip() for b in re.split(r"\n\s*\n+", candidato) if b.strip()]
        if bloques:
            texto = bloques[0]
            break
        texto = candidato.strip()
        if texto:
            break

    texto = _normalizar_espacios(texto)
    if not texto:
        texto = "Resumen informativo disponible en El Panoramax."
    if len(texto) > MAX_RESUMEN_CHARS:
        recorte = texto[:MAX_RESUMEN_CHARS].rsplit(" ", 1)[0].strip()
        texto = (recorte or texto[:MAX_RESUMEN_CHARS]).rstrip(".,;: ") + "..."
    return texto


def construir_caption(analisis: Dict[str, Any], hashtags: Optional[List[str]] = None) -> str:
    tema = _normalizar_espacios(str(analisis.get("tema") or "Noticia"))
    resumen = _extraer_parrafo_resumen(analisis)
    enlace_noticia = url_noticia_elpanoramax(tema)
    pie = f"Más información: {enlace_noticia}"
    bloque_hashtags = formatear_hashtags(hashtags or [])

    partes = [tema, "", resumen, "", pie]
    if bloque_hashtags:
        partes.extend(["", bloque_hashtags])
    caption = "\n".join(partes)

    if len(caption) <= MAX_CAPTION_LENGTH:
        return caption

    # Recortar resumen para respetar el límite de Instagram.
    base = f"{tema}\n\n"
    suffix = f"\n\n{pie}"
    if bloque_hashtags:
        suffix = f"{suffix}\n\n{bloque_hashtags}"
    disponible = MAX_CAPTION_LENGTH - len(base) - len(suffix) - 3
    if disponible < 40:
        # caso extremo: priorizar tema + enlace (+ hashtags si caben)
        corto = f"{tema}\n\n{pie}"
        if bloque_hashtags:
            corto_con_tags = f"{corto}\n\n{bloque_hashtags}"
            if len(corto_con_tags) <= MAX_CAPTION_LENGTH:
                return corto_con_tags
        return corto[:MAX_CAPTION_LENGTH]
    resumen_recortado = resumen[:disponible].rsplit(" ", 1)[0].strip() or resumen[:disponible]
    return f"{base}{resumen_recortado}...{suffix}"


def _es_url_imagen_valida(valor: Any) -> bool:
    if not isinstance(valor, str):
        return False
    url = valor.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return False
    return True


def _extraer_imagen_de_noticia(noticia: Dict[str, Any]) -> Optional[str]:
    # Campos comunes en feeds/corpus.
    claves = (
        "image",
        "image_url",
        "urlToImage",
        "thumbnail",
        "media",
        "imageUrl",
        "img",
        "picture",
    )
    for clave in claves:
        valor = noticia.get(clave)
        if _es_url_imagen_valida(valor):
            return str(valor).strip()
        # A veces viene como objeto {url: ...}
        if isinstance(valor, dict):
            for subclave in ("url", "src", "href"):
                subvalor = valor.get(subclave)
                if _es_url_imagen_valida(subvalor):
                    return str(subvalor).strip()
    # Búsqueda defensiva superficial por si el campo tiene nombre distinto.
    for clave, valor in noticia.items():
        if not isinstance(clave, str):
            continue
        if "image" in clave.lower() or "thumbnail" in clave.lower() or clave.lower() in {"img", "media"}:
            if _es_url_imagen_valida(valor):
                return str(valor).strip()
            if isinstance(valor, dict):
                for subclave in ("url", "src", "href"):
                    subvalor = valor.get(subclave)
                    if _es_url_imagen_valida(subvalor):
                        return str(subvalor).strip()
    return None


def _indexar_noticias_por_id(noticias: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    indice: Dict[str, Dict[str, Any]] = {}
    for noticia in noticias or []:
        if not isinstance(noticia, dict):
            continue
        nid = obtener_id_noticia(noticia)
        if nid and nid not in indice:
            indice[nid] = noticia
    return indice


def obtener_imagen_para_analisis(
    analisis: Dict[str, Any],
    indice_noticias: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Optional[str]:
    """Obtiene URL de imagen del periódico para el análisis."""
    # Permitir override explícito en el registro.
    for clave in ("imagen_url", "image_url"):
        valor = analisis.get(clave)
        if _es_url_imagen_valida(valor):
            return str(valor).strip()
    instagram = analisis.get("instagram")
    if isinstance(instagram, dict):
        for clave in ("imagen_url", "image_url"):
            valor = instagram.get(clave)
            if _es_url_imagen_valida(valor):
                return str(valor).strip()

    if indice_noticias is None:
        return None

    # Priorizar IDs del artículo principal / referencias.
    candidatos_ids: List[str] = []
    newsletter = analisis.get("newsletter")
    if isinstance(newsletter, dict):
        nid = newsletter.get("news_id")
        if isinstance(nid, str) and nid.strip():
            candidatos_ids.append(nid.strip())
    ids = analisis.get("ids_noticias")
    if isinstance(ids, list):
        for item in ids:
            if isinstance(item, str) and item.strip() and item.strip() not in candidatos_ids:
                candidatos_ids.append(item.strip())
    refs = analisis.get("articulos_referenciados")
    if isinstance(refs, list):
        for ref in refs:
            if isinstance(ref, dict):
                rid = ref.get("id")
                if isinstance(rid, str) and rid.strip() and rid.strip() not in candidatos_ids:
                    candidatos_ids.append(rid.strip())

    for nid in candidatos_ids:
        noticia = indice_noticias.get(nid)
        if isinstance(noticia, dict):
            imagen = _extraer_imagen_de_noticia(noticia)
            if imagen:
                return imagen
    return None


def _graph_post(path: str, payload: Dict[str, Any], timeout: int = 60) -> Dict[str, Any]:
    url = f"{GRAPH_API_HOST.rstrip('/')}/{GRAPH_API_VERSION}/{path.lstrip('/')}"
    response = requests.post(url, data=payload, timeout=timeout)
    try:
        data = response.json()
    except ValueError:
        data = {"raw": response.text[:500]}
    if not response.ok:
        raise RuntimeError(f"Error Instagram API HTTP {response.status_code}: {data}")
    if not isinstance(data, dict):
        raise RuntimeError("Respuesta inesperada de Instagram API.")
    return data


def _graph_get(path: str, params: Dict[str, Any], timeout: int = 60) -> Dict[str, Any]:
    url = f"{GRAPH_API_HOST.rstrip('/')}/{GRAPH_API_VERSION}/{path.lstrip('/')}"
    response = requests.get(url, params=params, timeout=timeout)
    try:
        data = response.json()
    except ValueError:
        data = {"raw": response.text[:500]}
    if not response.ok:
        raise RuntimeError(f"Error Instagram API HTTP {response.status_code}: {data}")
    if not isinstance(data, dict):
        raise RuntimeError("Respuesta inesperada de Instagram API.")
    return data


def _esperar_contenedor_listo(creation_id: str, access_token: str, max_intentos: int = 12, espera_s: int = 5) -> None:
    for intento in range(1, max_intentos + 1):
        data = _graph_get(
            creation_id,
            {"fields": "status_code,status", "access_token": access_token},
            timeout=60,
        )
        status = str(data.get("status_code") or data.get("status") or "").upper()
        if status in {"FINISHED", "PUBLISHED"}:
            return
        if status in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"El contenedor de Instagram falló (status={status}): {data}")
        if intento < max_intentos:
            time.sleep(espera_s)
    # Si no hay status claro, intentamos publicar igualmente (algunos casos devuelven vacío).


def publicar_imagen_en_instagram(image_url: str, caption: str) -> Dict[str, str]:
    config = _config_instagram()
    user_id = config["user_id"]
    access_token = config["access_token"]

    creacion = _graph_post(
        f"{user_id}/media",
        {
            "image_url": image_url,
            "caption": caption,
            "access_token": access_token,
        },
        timeout=90,
    )
    creation_id = creacion.get("id")
    if not isinstance(creation_id, str) or not creation_id:
        raise RuntimeError(f"Instagram no devolvió creation_id: {creacion}")

    _esperar_contenedor_listo(creation_id, access_token)

    publicacion = _graph_post(
        f"{user_id}/media_publish",
        {
            "creation_id": creation_id,
            "access_token": access_token,
        },
        timeout=90,
    )
    media_id = publicacion.get("id")
    if not isinstance(media_id, str) or not media_id:
        raise RuntimeError(f"Instagram no devolvió media_id: {publicacion}")

    return {"creation_id": creation_id, "media_id": media_id}


def _instagram_ya_publicado(analisis: Dict[str, Any]) -> bool:
    instagram = analisis.get("instagram")
    if not isinstance(instagram, dict):
        return False
    estado = str(instagram.get("estado") or "").strip().lower()
    media_id = instagram.get("media_id")
    return estado == "publicado" and isinstance(media_id, str) and bool(media_id.strip())


def _instagram_ya_intentado(analisis: Dict[str, Any]) -> bool:
    """True si ya hubo un intento/publicación previa (no reintentar)."""
    instagram = analisis.get("instagram")
    if not isinstance(instagram, dict):
        return False
    estado = str(instagram.get("estado") or "").strip()
    return bool(estado)


def _fecha_analisis_dia(analisis: Dict[str, Any]) -> str:
    """Devuelve YYYY-MM-DD de la fecha de análisis (o newsletter) si existe."""
    fecha = analisis.get("fecha_analisis")
    if isinstance(fecha, str) and len(fecha) >= 10:
        return fecha[:10]
    newsletter = analisis.get("newsletter")
    if isinstance(newsletter, dict):
        fn = newsletter.get("fecha_newsletter")
        if isinstance(fn, str) and len(fn) >= 10:
            return fn[:10]
    return ""


def _clave_analisis(analisis: Dict[str, Any]) -> str:
    """Clave estable para emparejar registros al guardar estado."""
    # Preferir id; si no existe, usar fecha_analisis+tema.
    aid = analisis.get("id")
    if isinstance(aid, str) and aid.strip():
        return f"id:{aid.strip()}"
    fecha = analisis.get("fecha_analisis")
    tema = analisis.get("tema")
    return f"ft:{fecha}|{tema}"


def publicar_pendientes_en_instagram(
    limite: Optional[int] = None,
    dry_run: bool = False,
    noticias: Optional[List[Dict[str, Any]]] = None,
    solo_fecha: Optional[str] = None,
) -> Dict[str, int]:
    """Publica en Instagram análisis nuevos del histórico JSON.

    - Una publicación por artículo/análisis.
    - Solo publica registros nunca intentados (sin estado de Instagram).
    - No republica ni reintenta registros ya procesados (publicado/error/sin_imagen).
    - Si `solo_fecha` (YYYY-MM-DD) se indica, solo considera análisis de ese día.
    - Registra errores por registro y continúa.
    """
    inicializar_almacenamiento()
    analisis_existentes = _leer_archivo_analisis(ANALISIS_FILE)

    indice_noticias = None
    if noticias is None:
        try:
            noticias = cargar_noticias_toon()
        except Exception:
            noticias = None
    if noticias is not None:
        indice_noticias = _indexar_noticias_por_id(noticias)

    publicados = 0
    omitidos = 0
    fallidos = 0
    sin_imagen = 0
    procesados = 0

    # Publicar en orden cronológico inverso del archivo? El archivo guarda más reciente primero.
    # Para "nuevos" tiene más sentido publicar de más antiguo a más reciente.
    indices_pendientes: List[int] = []
    for idx in range(len(analisis_existentes) - 1, -1, -1):
        item = analisis_existentes[idx]
        if not isinstance(item, dict):
            continue
        if _instagram_ya_publicado(item) or _instagram_ya_intentado(item):
            continue
        if solo_fecha and _fecha_analisis_dia(item) != solo_fecha[:10]:
            continue
        indices_pendientes.append(idx)

    if limite is not None:
        indices_pendientes = indices_pendientes[: max(0, int(limite))]

    if not dry_run and indices_pendientes:
        try:
            _config_instagram()
        except Exception as e:
            print(f"   [instagram] AVISO: publicación desactivada ({e})")
            return {
                "procesados": 0,
                "publicados": 0,
                "fallidos": 0,
                "sin_imagen": 0,
                "omitidos_dry_run": 0,
                "error_config": str(e),
            }

    for idx in indices_pendientes:
        analisis = analisis_existentes[idx]
        procesados += 1
        tema = str(analisis.get("tema") or "(sin tema)")
        image_url = obtener_imagen_para_analisis(analisis, indice_noticias=indice_noticias)
        if not image_url:
            sin_imagen += 1
            analisis["instagram"] = {
                **(analisis.get("instagram") if isinstance(analisis.get("instagram"), dict) else {}),
                "estado": "sin_imagen",
                "error": "No se encontró URL de imagen pública para este artículo.",
                "fecha_intento": datetime.now(timezone.utc).isoformat(),
            }
            analisis_existentes[idx] = analisis
            print(f"   [instagram] OMITIDO sin imagen: {tema}")
            continue

        noticia_principal = None
        if indice_noticias:
            candidatos_ids: List[str] = []
            newsletter = analisis.get("newsletter")
            if isinstance(newsletter, dict):
                nid = newsletter.get("news_id")
                if isinstance(nid, str) and nid.strip():
                    candidatos_ids.append(nid.strip())
            ids = analisis.get("ids_noticias")
            if isinstance(ids, list):
                for item in ids:
                    if isinstance(item, str) and item.strip() and item.strip() not in candidatos_ids:
                        candidatos_ids.append(item.strip())
            for nid in candidatos_ids:
                noticia_principal = indice_noticias.get(nid)
                if isinstance(noticia_principal, dict):
                    break
            else:
                noticia_principal = None

        hashtags = obtener_hashtags_noticia(noticia_principal) if isinstance(noticia_principal, dict) else []
        caption = construir_caption(analisis, hashtags=hashtags)
        if dry_run:
            omitidos += 1
            print(f"   [instagram] DRY-RUN publicaría: {tema}")
            print(f"               imagen: {image_url}")
            continue

        try:
            resultado = publicar_imagen_en_instagram(image_url=image_url, caption=caption)
            analisis["instagram"] = {
                "estado": "publicado",
                "media_id": resultado["media_id"],
                "creation_id": resultado["creation_id"],
                "imagen_url": image_url,
                "elpanoramax_url": url_noticia_elpanoramax(tema),
                "fecha_publicacion": datetime.now(timezone.utc).isoformat(),
                "caption_preview": caption[:280],
            }
            analisis_existentes[idx] = analisis
            publicados += 1
            print(f"   [instagram] PUBLICADO: {tema} (media_id={resultado['media_id']})")
        except Exception as error:
            fallidos += 1
            analisis["instagram"] = {
                **(analisis.get("instagram") if isinstance(analisis.get("instagram"), dict) else {}),
                "estado": "error",
                "error": str(error)[:500],
                "imagen_url": image_url,
                "fecha_intento": datetime.now(timezone.utc).isoformat(),
            }
            analisis_existentes[idx] = analisis
            print(f"   [instagram] ERROR: {tema}: {error}")

    if not dry_run and (publicados > 0 or fallidos > 0 or sin_imagen > 0):
        _escribir_json_atomico(ANALISIS_FILE, analisis_existentes)

    return {
        "procesados": procesados,
        "publicados": publicados,
        "fallidos": fallidos,
        "sin_imagen": sin_imagen,
        "omitidos_dry_run": omitidos,
    }
