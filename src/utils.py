# Shared application utilities.
import json
import requests
from collections import Counter
from datetime import datetime
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()
load_dotenv(Path(__file__).resolve().parent.parent / "config" / ".env")

NEWS_JSON_URL = os.getenv("NEWS_JSON_URL")
TAGS_JSON_URL = os.getenv("TAGS_JSON_URL") or (
    "https://raw.githubusercontent.com/Alfesito/News_Intelligence/"
    "refs/heads/main/data/tag_dictionary.json"
)

ANALISIS_FILE = Path(__file__).resolve().parent.parent / "data" / "analisis_historico.json"

def inicializar_almacenamiento():
    ANALISIS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not ANALISIS_FILE.exists():
        with open(ANALISIS_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f, ensure_ascii=False, indent=2)

def cargar_analisis_historico():
    inicializar_almacenamiento()
    try:
        with open(ANALISIS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []

def guardar_analisis(nuevo_analisis):
    inicializar_almacenamiento()
    analisis_existentes = cargar_analisis_historico()
    titulo_nuevo = nuevo_analisis.get('tema', '').strip().lower()
    indice_existente = None

    for i, analisis in enumerate(analisis_existentes):
        titulo_existente = analisis.get('tema', '').strip().lower()
        if titulo_existente == titulo_nuevo:
            indice_existente = i
            break

    if indice_existente is not None:
        analisis_existentes[indice_existente] = nuevo_analisis
        accion = "actualizado"
    else:
        analisis_existentes.append(nuevo_analisis)
        accion = "añadido"

    with open(ANALISIS_FILE, 'w', encoding='utf-8') as f:
        json.dump(analisis_existentes, f, ensure_ascii=False, indent=2)

    return accion, len(analisis_existentes)

def buscar_analisis_por_titulo(titulo):
    analisis_existentes = cargar_analisis_historico()
    titulo_buscar = titulo.strip().lower()
    for analisis in analisis_existentes:
        if analisis.get('tema', '').strip().lower() == titulo_buscar:
            return analisis
    return None

def eliminar_analisis(titulo):
    analisis_existentes = cargar_analisis_historico()
    titulo_eliminar = titulo.strip().lower()
    analisis_filtrados = [
        a for a in analisis_existentes 
        if a.get('tema', '').strip().lower() != titulo_eliminar
    ]
    eliminados = len(analisis_existentes) - len(analisis_filtrados)
    if eliminados > 0:
        with open(ANALISIS_FILE, 'w', encoding='utf-8') as f:
            json.dump(analisis_filtrados, f, ensure_ascii=False, indent=2)
    return eliminados

def exportar_analisis_individual(analisis, directorio="exports"):
    Path(directorio).mkdir(exist_ok=True)
    titulo_safe = "".join(
        c if c.isalnum() or c in (' ', '_', '-') else '_' 
        for c in analisis['tema']
    )
    titulo_safe = titulo_safe[:50]
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"{directorio}/{titulo_safe}_{timestamp}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(analisis, f, ensure_ascii=False, indent=2)
    return filename

def cargar_noticias():
    """Carga noticias desde el feed JSON publicado en GitHub."""
    if not NEWS_JSON_URL or not NEWS_JSON_URL.strip():
        raise ValueError(
            "Falta configurar NEWS_JSON_URL. Añade a config/.env la URL "
            "pública del feed JSON de noticias."
        )

    response = requests.get(NEWS_JSON_URL, timeout=30)
    response.raise_for_status()
    noticias = response.json()

    if not isinstance(noticias, list):
        raise ValueError("La respuesta del feed de noticias debe ser una lista JSON.")
    if not noticias:
        raise ValueError("El feed de noticias está vacío.")

    return noticias

def cargar_tags():
    """Carga las etiquetas disponibles desde el diccionario publicado en GitHub."""
    response = requests.get(TAGS_JSON_URL, timeout=30)
    response.raise_for_status()
    diccionario_tags = response.json()

    if not isinstance(diccionario_tags, dict):
        raise ValueError("El diccionario de tags debe ser un objeto JSON.")

    tags = sorted(tag for tag in diccionario_tags if isinstance(tag, str) and tag.strip())
    if not tags:
        raise ValueError("El diccionario de tags está vacío.")

    return tags

def extraer_tags_unicos(noticias):
    todos_tags = set()
    for noticia in noticias:
        todos_tags.update(noticia.get('tags', []))
    return sorted(list(todos_tags))

def filtrar_noticias(noticias, tags_seleccionados, limite=30):
    noticias_filtradas = []
    for noticia in noticias:
        if tags_seleccionados and all(
            tag in noticia.get('tags', []) for tag in tags_seleccionados
        ):
            noticias_filtradas.append(noticia)

    try:
        noticias_filtradas_ordenadas = sorted(
            noticias_filtradas,
            key=lambda x: datetime.fromisoformat(x.get('date', '').replace('Z', '+00:00')),
            reverse=True
        )
    except:
        noticias_filtradas_ordenadas = noticias_filtradas

    if limite is not None and len(noticias_filtradas_ordenadas) > limite:
        return noticias_filtradas_ordenadas[:limite]

    return noticias_filtradas_ordenadas

def generar_estadisticas(noticias_filtradas):
    """Genera estadísticas de cobertura"""
    if not noticias_filtradas:
        return {}

    total = len(noticias_filtradas)
    medios = Counter([n['newspaper'] for n in noticias_filtradas])

    estadisticas = {
        "total_articulos_analizados": total,
        "distribucion_por_medio": {}
    }

    for medio, count in medios.items():
        articulos_medio = [n for n in noticias_filtradas if n['newspaper'] == medio]

        fechas = []
        for n in articulos_medio:
            try:
                fecha = datetime.fromisoformat(n['date'].replace('Z', '+00:00'))
                fechas.append(fecha)
            except:
                continue

        estadisticas["distribucion_por_medio"][medio] = {
            "num_articulos": count,
            "porcentaje_cobertura": round((count / total) * 100, 2),
            "primera_publicacion": min(fechas).isoformat() if fechas else None,
            "ultima_publicacion": max(fechas).isoformat() if fechas else None,
            "urls": [n['url'] for n in articulos_medio]
        }

    estadisticas["distribucion_por_medio"] = dict(
        sorted(
            estadisticas["distribucion_por_medio"].items(),
            key=lambda x: x[1]["num_articulos"],
            reverse=True
        )
    )

    return estadisticas
