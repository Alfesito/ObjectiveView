#!/usr/bin/env python3
"""Postprocesa un HTML de newsletter generado externamente (Claude Code/OpenCode).

Extrae las noticias desde atributos `data-*` por ítem (incluida la destacada),
valida sus IDs contra el corpus TOON y genera un análisis por noticia.
"""
from __future__ import annotations

import argparse
import html as html_lib
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.analisis_por_ids import generar_analisis_por_ids
from src.instagram import publicar_pendientes_en_instagram
from src.utils import (
    buscar_analisis_por_titulo,
    cargar_noticias_toon,
    cargar_tags,
    eliminar_analisis_antiguos,
    extraer_tags_unicos,
    guardar_analisis,
    seleccionar_noticias_por_ids,
    url_noticia_elpanoramax,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

_TAG_RE = re.compile(r"<(article|section)\b([^>]*)>", re.IGNORECASE)
_ATTR_RE = re.compile(r"""([a-zA-Z0-9_:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_HIDDEN_REFS_RE = re.compile(
    r"""<div[^>]+class=["'][^"']*analysis-news-refs[^"']*["'][^>]*>(.*?)</div>""",
    re.IGNORECASE | re.DOTALL,
)


def _leer_html(ruta: Path) -> str:
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo HTML: {ruta}")
    return ruta.read_text(encoding="utf-8")


def _extraer_titulo(html: str, ruta: Path) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.IGNORECASE | re.DOTALL)
    if m:
        titulo = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip()
        if titulo:
            return titulo
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.IGNORECASE | re.DOTALL)
    if m:
        texto = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip()
        if texto:
            return texto
    return f"Newsletter {ruta.stem}"


def _extraer_fecha_newsletter(ruta: Path) -> str:
    m = re.search(r"(\d{4}-\d{2}-\d{2}-\d{2}-\d{2})", ruta.stem)
    if m:
        return m.group(1)
    m = re.search(r"(\d{4}-\d{2}-\d{2})", ruta.stem)
    if m:
        return m.group(1)
    return ruta.stem


def _slugify_para_attr(texto: str) -> str:
    # Solo para comparar/inyectar de forma segura en atributos HTML.
    return html_lib.escape(texto or "", quote=True)


def _inyectar_urls_elpanoramax_en_html(html: str, items: List[Dict[str, Any]]) -> Tuple[str, int]:
    """Inyecta data-elpanoramax-url y un enlace visible por noticia (idempotente).

    Devuelve (html_actualizado, numero_de_cambios).
    """
    if not items:
        return html, 0

    urls_por_clave: Dict[Tuple[str, str], str] = {}
    for item in items:
        clave = (str(item.get("section") or ""), str(item.get("news_id") or ""))
        urls_por_clave[clave] = url_noticia_elpanoramax(str(item.get("news_title") or ""))

    cambios = 0

    # 1) Inyectar atributo data-elpanoramax-url en la etiqueta del ítem.
    tag_replacements: List[Tuple[int, int, str]] = []
    for match in _TAG_RE.finditer(html):
        attrs = _parse_attrs(match.group(2))
        source_ids = _extraer_ids_csv(attrs.get("data-source-ids", ""))
        if not source_ids:
            continue
        section = (attrs.get("data-section") or "").strip().lower()
        news_id = (attrs.get("data-news-id") or source_ids[0]).strip()
        clave = (section, news_id)
        url = urls_por_clave.get(clave)
        if not url:
            # Fallback por news_id sin sección (defensivo).
            for (sec, nid), candidate in urls_por_clave.items():
                if nid == news_id:
                    url = candidate
                    break
        if not url:
            continue
        if (attrs.get("data-elpanoramax-url") or "").strip() == url:
            continue
        if "data-elpanoramax-url" in attrs:
            # Actualizar valor existente distinto.
            nuevo_tag = re.sub(
                r"""(data-elpanoramax-url\s*=\s*)(?:"[^"]*"|'[^']*')""",
                rf'\1"{_slugify_para_attr(url)}"',
                match.group(0),
                count=1,
                flags=re.IGNORECASE,
            )
        else:
            # Insertar antes del cierre de la etiqueta de apertura.
            nuevo_tag = match.group(0)[:-1] + f' data-elpanoramax-url="{_slugify_para_attr(url)}"' + match.group(0)[-1]
        if nuevo_tag != match.group(0):
            tag_replacements.append((match.start(), match.end(), nuevo_tag))

    for start, end, nuevo in reversed(tag_replacements):
        html = html[:start] + nuevo + html[end:]
        cambios += 1

    # 2) Inyectar enlace visible en la línea de fuentes de cada tarjeta (best-effort).
    #    Buscamos por data-news-id para acotar la tarjeta y luego su párrafo de fuentes.
    for item in items:
        news_id = str(item.get("news_id") or "").strip()
        section = str(item.get("section") or "").strip().lower()
        if not news_id:
            continue
        url = url_noticia_elpanoramax(str(item.get("news_title") or ""))
        escaped_url = _slugify_para_attr(url)
        # Localizar la etiqueta del ítem.
        tag_pattern = re.compile(
            r"""<(article|section)\b[^>]*\bdata-news-id\s*=\s*["']""" + re.escape(news_id) + r"""["'][^>]*>""",
            re.IGNORECASE,
        )
        tag_match = tag_pattern.search(html)
        if not tag_match:
            continue
        # Si hay varias noticias con mismo id (no debería), preferimos la de la sección.
        if section:
            tag_pattern_sec = re.compile(
                r"""<(article|section)\b[^>]*\bdata-section\s*=\s*["']""" + re.escape(section) + r"""["'][^>]*\bdata-news-id\s*=\s*["']""" + re.escape(news_id) + r"""["'][^>]*>""",
                re.IGNORECASE,
            )
            m2 = tag_pattern_sec.search(html)
            if not m2:
                # intentar orden inverso de atributos
                tag_pattern_sec2 = re.compile(
                    r"""<(article|section)\b[^>]*\bdata-news-id\s*=\s*["']""" + re.escape(news_id) + r"""["'][^>]*\bdata-section\s*=\s*["']""" + re.escape(section) + r"""["'][^>]*>""",
                    re.IGNORECASE,
                )
                m2 = tag_pattern_sec2.search(html)
            if m2:
                tag_match = m2

        tag_name = tag_match.group(1).lower()
        # Limitar búsqueda al interior de la tarjeta.
        close_match = re.search(rf"</{tag_name}\s*>", html[tag_match.end():], re.IGNORECASE)
        if not close_match:
            continue
        card_end = tag_match.end() + close_match.start()
        card_html = html[tag_match.start():card_end]

        if escaped_url in card_html and ">El Panoramax</a>" in card_html:
            # Ya hay enlace visible en la tarjeta.
            continue

        # Buscar el párrafo de fuentes dentro de la tarjeta.
        sources_match = None
        for m in re.finditer(r"""<p\b[^>]*\bclass\s*=\s*["'][^"']*\bsources\b[^"']*["'][^>]*>.*?</p>""", card_html, re.IGNORECASE | re.DOTALL):
            sources_match = m
        if not sources_match:
            continue

        link_html = f' · <a href="{escaped_url}" style="color:#167D68;text-decoration:underline;">El Panoramax</a>'
        old_p = sources_match.group(0)
        if old_p.rstrip().lower().endswith("</p>"):
            # Insertar antes del </p> final.
            insert_at = old_p.lower().rfind("</p>")
            new_p = old_p[:insert_at] + link_html + old_p[insert_at:]
        else:
            continue
        if new_p == old_p:
            continue

        abs_start = tag_match.start() + sources_match.start()
        abs_end = tag_match.start() + sources_match.end()
        html = html[:abs_start] + new_p + html[abs_end:]
        cambios += 1

    return html, cambios


def _parse_attrs(attr_text: str) -> Dict[str, str]:
    attrs: Dict[str, str] = {}
    for match in _ATTR_RE.finditer(attr_text):
        name = match.group(1).lower()
        value = match.group(2) if match.group(2) is not None else match.group(3)
        attrs[name] = html_lib.unescape(value or "")
    return attrs


def _extraer_ids_csv(valor: str) -> List[str]:
    ids = [x.strip() for x in (valor or "").split(",")]
    ids = [x for x in ids if x]
    vistos: set[str] = set()
    resultado: List[str] = []
    for item in ids:
        if item not in vistos:
            vistos.add(item)
            resultado.append(item)
    return resultado


def _extraer_items_noticias(html: str) -> List[Dict[str, Any]]:
    """Extrae ítems de noticia en orden de aparición.

    Soporta elementos `<article>` y `<section>` con atributos `data-source-ids`.
    La destacada debe incluir también sus atributos (se recomienda `data-section="destacada"`).
    """
    items: List[Dict[str, Any]] = []
    vistos: set[Tuple[str, str]] = set()

    for match in _TAG_RE.finditer(html):
        attrs = _parse_attrs(match.group(2))
        source_ids_raw = attrs.get("data-source-ids", "")
        source_ids = _extraer_ids_csv(source_ids_raw)
        if not source_ids:
            continue

        news_id = (attrs.get("data-news-id") or "").strip()
        news_title = (attrs.get("data-news-title") or "").strip()
        news_url = (attrs.get("data-news-url") or "").strip()
        section = (attrs.get("data-section") or "").strip().lower()

        if not news_id:
            # Compatibilidad: si no hay data-news-id, usa el primer ID de referencia.
            news_id = source_ids[0]
        if not news_title:
            raise ValueError(
                f"El ítem con data-news-id='{news_id}' no tiene 'data-news-title'."
            )
        if not section:
            raise ValueError(
                f"El ítem '{news_title}' ({news_id}) no tiene 'data-section'."
            )

        clave = (section, news_id)
        if clave in vistos:
            raise ValueError(
                f"Noticia duplicada en el HTML: section='{section}', data-news-id='{news_id}'."
            )
        vistos.add(clave)

        items.append(
            {
                "section": section,
                "news_id": news_id,
                "news_title": news_title,
                "news_url": news_url,
                "source_ids": source_ids,
            }
        )

    # Fallback: si no hay atributos nuevos, intenta el formato antiguo de 3 bloques globales
    # para dar un error explícito y accionable.
    if not items:
        legacy_blocks = [
            "analysis-news-ids-important",
            "analysis-news-ids-espana",
            "analysis-news-ids-international",
        ]
        if any(re.search(rf'id=["\']{re.escape(b)}["\']', html, re.IGNORECASE) for b in legacy_blocks):
            raise ValueError(
                "El HTML usa el formato antiguo de bloques globales analysis-news-ids-*. "
                "Actualiza el newsletter para incluir trazabilidad por noticia: "
                "data-section, data-news-id, data-news-title, data-news-url, data-source-ids."
            )
        raise ValueError(
            "No se encontraron noticias con 'data-source-ids'. Cada noticia (incluida la destacada) "
            "debe incluir data-section, data-news-id, data-news-title, data-news-url y data-source-ids."
        )

    return items


def _seleccionar_y_etiquetar(
    ids: List[str],
    noticias: List[Dict[str, Any]],
    tags_permitidos: Optional[List[str]] = None,
) -> Tuple[List[str], List[Dict[str, Any]], List[str]]:
    """Valida IDs contra el corpus y devuelve IDs, noticias seleccionadas y tags."""
    noticias_seleccionadas = seleccionar_noticias_por_ids(noticias, ids)
    ids_validos = [str(n.get("id")).strip() for n in noticias_seleccionadas]
    return (
        ids_validos,
        noticias_seleccionadas,
        extraer_tags_unicos(noticias_seleccionadas, tags_permitidos=tags_permitidos),
    )


def _git(*args: str) -> None:
    subprocess.run(["git", *args], cwd=REPO_ROOT, check=True)


def _tema_item(newsletter_label: str, item: Dict[str, Any]) -> str:
    # Usar únicamente el titular de la noticia (sin prefijos ni IDs añadidos).
    news_title = re.sub(r"\s+", " ", str(item["news_title"])).strip()
    return news_title


def _esperar_entre_llamadas(segundos: int) -> None:
    if segundos > 0:
        print(f"   Esperando {segundos}s antes de la siguiente llamada...")
        time.sleep(segundos)


def _escribir_texto_atomico(ruta: Path, contenido: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    try:
        tmp.write_text(contenido, encoding="utf-8")
        tmp.replace(ruta)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


def ejecutar(
    html_path: str,
    modelo: str,
    hacer_push: bool = False,
    delay_seconds: int = 60,
    force: bool = False,
    publicar_instagram: bool = False,
    instagram_dry_run: bool = False,
) -> int:
    ruta_html = Path(html_path)
    if not ruta_html.is_absolute():
        ruta_html = (REPO_ROOT / ruta_html).resolve()

    print(f"1) Leyendo HTML: {ruta_html}")
    html = _leer_html(ruta_html)
    titulo = _extraer_titulo(html, ruta_html)
    newsletter_fecha = _extraer_fecha_newsletter(ruta_html)
    newsletter_label = f"{newsletter_fecha} - {titulo}"
    print(f"   Título detectado: {titulo}")
    print(f"   Fecha newsletter: {newsletter_fecha}")

    items = _extraer_items_noticias(html)
    html_actualizado, cambios_html = _inyectar_urls_elpanoramax_en_html(html, items)
    if cambios_html > 0:
        _escribir_texto_atomico(ruta_html, html_actualizado)
        html = html_actualizado
        print(f"   HTML actualizado con URLs de El Panoramax ({cambios_html} cambios).")
    else:
        print("   HTML ya contiene URLs de El Panoramax.")

    print(f"2) Noticias detectadas: {len(items)}")
    for idx, item in enumerate(items, start=1):
        print(
            f"   {idx}. [{item['section']}] {item['news_title']} "
            f"(id={item['news_id']}, refs={len(item['source_ids'])})"
        )

    print("3) Cargando noticias desde TOON...")
    noticias = cargar_noticias_toon()
    print(f"   Cargadas {len(noticias)} noticias.")
    print("3b) Cargando catálogo oficial de tags...")
    tags_permitidos = cargar_tags()
    print(f"   Tags permitidos: {len(tags_permitidos)}.")

    # Procesar de abajo hacia arriba del HTML para que las noticias del inicio
    # (más importantes/destacadas) se analicen al final, queden con fecha más
    # reciente y se publiquen las últimas en Instagram (aparecen arriba).
    items_a_procesar = list(reversed(items))

    total = len(items_a_procesar)
    generados = 0
    omitidos = 0
    descartados = 0
    llamadas_realizadas = 0

    for idx, item in enumerate(items_a_procesar, start=1):
        tema = _tema_item(newsletter_label, item)
        ids = item["source_ids"]
        if len(ids) > 30:
            raise ValueError(
                f"La noticia '{item['news_title']}' ({item['news_id']}) tiene {len(ids)} IDs; el límite es 30."
            )

        existente = None if force else buscar_analisis_por_titulo(tema)
        if existente is not None:
            omitidos += 1
            print(f"4.{idx}/{total}) Omitida (ya existe): {tema}")
            continue

        if llamadas_realizadas > 0:
            _esperar_entre_llamadas(delay_seconds)

        ids_validos, noticias_seleccionadas, tags_noticias = _seleccionar_y_etiquetar(
            ids, noticias, tags_permitidos=tags_permitidos
        )
        medios_distintos = {
            str(noticia.get("newspaper", "")).strip()
            for noticia in noticias_seleccionadas
            if isinstance(noticia, dict) and str(noticia.get("newspaper", "")).strip()
        }
        if len(medios_distintos) < 2:
            descartados += 1
            print(
                f"4.{idx}/{total}) Descartada (menos de 2 periódicos distintos): {tema}"
            )
            continue

        print(f"4.{idx}/{total}) Generando análisis por noticia ({len(ids_validos)} refs): {tema}")
        analisis = generar_analisis_por_ids(
            ids=ids_validos,
            tema=tema,
            modelo=modelo,
            noticias=noticias_seleccionadas,
            tags_permitidos=tags_permitidos,
        )
        llamadas_realizadas += 1

        analisis["ids_noticias"] = ids_validos
        analisis["tags_noticias"] = tags_noticias
        analisis["newsletter"] = {
            "archivo_html": str(ruta_html.relative_to(REPO_ROOT)) if ruta_html.is_relative_to(REPO_ROOT) else str(ruta_html),
            "fecha_newsletter": newsletter_fecha,
            "titulo_newsletter": titulo,
            "section": item["section"],
            "news_id": item["news_id"],
            "news_title": item["news_title"],
            "news_url": item["news_url"],
            "elpanoramax_url": url_noticia_elpanoramax(item["news_title"]),
        }

        accion, total_historico = guardar_analisis(analisis)
        generados += 1
        print(f"   Análisis {accion}. Total en histórico: {total_historico}")

    print(
        f"5) Resumen: detectadas={total}, generadas={generados}, omitidas={omitidos}, "
        f"descartadas={descartados}, llamadas_modelo={llamadas_realizadas}"
    )

    print("6) Eliminando análisis con más de 7 días...")
    eliminados = eliminar_analisis_antiguos(dias=7)
    print(f"   Eliminados: {eliminados}")

    if publicar_instagram:
        modo = " (dry-run)" if instagram_dry_run else ""
        print(f"7) Publicando artículos nuevos en Instagram{modo}...")
        try:
            resumen_ig = publicar_pendientes_en_instagram(
                noticias=noticias,
                dry_run=instagram_dry_run,
                solo_fecha=newsletter_fecha[:10],
            )
            print(
                "   Instagram: "
                f"procesados={resumen_ig['procesados']}, "
                f"publicados={resumen_ig['publicados']}, "
                f"fallidos={resumen_ig['fallidos']}, "
                f"sin_imagen={resumen_ig['sin_imagen']}, "
                f"omitidos_dry_run={resumen_ig.get('omitidos_dry_run', 0)}"
            )
        except Exception as e:
            print(f"   AVISO: no se pudo completar la publicación en Instagram: {e}")
    else:
        print("7) Publicación en Instagram omitida (usa --instagram para activarla).")

    print("8) Preparando commit/push de artefactos...")
    target = "data/analisis_noticias.json"
    _git("add", "--", target)

    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--", target],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    if not staged.stdout.strip():
        print(f"   No hay cambios para commit en {target}.")
        return 0

    msg = f"chore(newsletter): actualizar {target} ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
    _git("commit", "-m", msg, "--", target)
    print("   Commit realizado.")

    if hacer_push:
        _git("push")
        print("   Push realizado.")
    else:
        print("   Push omitido (usa --push para hacerlo).")

    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Postprocesa HTML de newsletter: extrae noticias por ítem y genera un análisis por noticia."
    )
    parser.add_argument(
        "--html",
        required=True,
        help="Ruta al archivo HTML generado (ej.: Newsletters/data/2026-12-14-13-28.html).",
    )
    parser.add_argument(
        "--modelo",
        required=True,
        help="Nombre del modelo para analisis_por_ids (ej.: 'Openai GPT oss 120b').",
    )
    parser.add_argument(
        "--delay-seconds",
        type=int,
        default=60,
        help="Segundos de espera entre llamadas al modelo (por defecto: 60).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenera aunque ya exista un análisis con el mismo tema.",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Hace git push tras el commit (opcional).",
    )
    parser.add_argument(
        "--instagram",
        action="store_true",
        help="Publica en Instagram los análisis pendientes después de guardar el histórico.",
    )
    parser.add_argument(
        "--instagram-dry-run",
        action="store_true",
        help="Muestra qué se publicaría en Instagram sin publicar (implica --instagram).",
    )
    args = parser.parse_args(argv)

    try:
        return ejecutar(
            html_path=args.html,
            modelo=args.modelo,
            hacer_push=args.push,
            delay_seconds=args.delay_seconds,
            force=args.force,
            publicar_instagram=args.instagram or args.instagram_dry_run,
            instagram_dry_run=args.instagram_dry_run,
        )
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
