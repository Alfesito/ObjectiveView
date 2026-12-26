# Shared application utilities.
import hashlib
import json
import requests
from collections import Counter
from datetime import datetime
import os
import re
import tempfile
import unicodedata
from dotenv import load_dotenv
from pathlib import Path

import toon_format

load_dotenv()
load_dotenv(Path(__file__).resolve().parent.parent / "config" / ".env")

NEWS_JSON_URL = os.getenv("NEWS_JSON_URL")
NEWS_TOON_URL = os.getenv("NEWS_TOON_URL")
TAGS_JSON_URL = os.getenv("TAGS_JSON_URL") or (
    "https://raw.githubusercontent.com/Alfesito/News_Intelligence/"
    "refs/heads/main/data/tag_dictionary.json"
)

ANALISIS_FILE = Path(__file__).resolve().parent.parent / "data" / "analisis_noticias.json"


ELPANORAMAX_BASE_URL = "https://elpanoramax.com"


def _normalizar_tema(tema):
    """Normaliza el nombre de un tema para comparar registros sin duplicarlos."""
    return tema.strip().casefold() if isinstance(tema, str) else ""


def slugify_titulo(titulo):
    """Convierte un título en un slug URL-safe (minúsculas, sin tildes, guiones)."""
    texto = unicodedata.normalize("NFKD", titulo or "")
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return texto.strip("-")


def url_noticia_elpanoramax(titulo, base_url=ELPANORAMAX_BASE_URL):
    """Devuelve el permalink de la noticia en El Panoramax a partir del título."""
    slug = slugify_titulo(titulo)
    base = (base_url or ELPANORAMAX_BASE_URL).rstrip("/")
    if not slug:
        return base
    return f"{base}/analisis/{slug}/"


def _parse_fecha_analisis(valor):
    """Convierte fecha_analisis ISO a datetime naive local para ordenar; None si no es válida."""
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except Exception:
        return None
    if fecha.tzinfo is not None:
        fecha = fecha.astimezone().replace(tzinfo=None)
    return fecha


def _clave_orden_historico(item):
    """Ordena por fecha_analisis descendente (más reciente primero)."""
    fecha = _parse_fecha_analisis(item.get("fecha_analisis") if isinstance(item, dict) else None)
    if fecha is None:
        return (1, 0.0)
    # Naive local datetime: timestamp() da un orden cronológico total.
    return (0, -fecha.timestamp())


def _leer_archivo_analisis(ruta):
    """Lee y valida un histórico. Un archivo corrupto nunca se interpreta como vacío."""
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except json.JSONDecodeError as error:
        raise ValueError(f"El archivo de análisis contiene JSON inválido: {ruta}") from error

    if not isinstance(datos, list):
        raise ValueError(f"El histórico debe contener una lista JSON: {ruta}")
    if not all(isinstance(item, dict) for item in datos):
        raise ValueError(f"Todos los elementos del histórico deben ser objetos JSON: {ruta}")
    return datos


def _escribir_json_atomico(ruta, datos):
    """Escribe en un temporal y sustituye el destino solo cuando termina correctamente."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=ruta.parent,
            prefix=f".{ruta.name}.",
            suffix=".tmp",
            delete=False,
        ) as archivo:
            temporal = Path(archivo.name)
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    except Exception:
        if temporal is not None:
            temporal.unlink(missing_ok=True)
        raise


def inicializar_almacenamiento():
    """Inicializa el histórico activo si todavía no existe."""
    ANALISIS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not ANALISIS_FILE.exists():
        _escribir_json_atomico(ANALISIS_FILE, [])


def cargar_analisis_historico():
    inicializar_almacenamiento()
    analisis = _leer_archivo_analisis(ANALISIS_FILE)
    return sorted(analisis, key=_clave_orden_historico)


def guardar_analisis(nuevo_analisis):
    """Añade o actualiza un análisis y mantiene el histórico ordenado por fecha_analisis (más reciente primero)."""
    if not isinstance(nuevo_analisis, dict):
        raise ValueError("El análisis que se va a guardar debe ser un objeto JSON.")

    titulo_nuevo = _normalizar_tema(nuevo_analisis.get("tema"))
    if not titulo_nuevo:
        raise ValueError("El análisis debe incluir un tema no vacío.")

    inicializar_almacenamiento()
    analisis_existentes = _leer_archivo_analisis(ANALISIS_FILE)
    coincidencias = [
        item for item in analisis_existentes
        if _normalizar_tema(item.get("tema")) == titulo_nuevo
    ]
    analisis_filtrados = [
        item for item in analisis_existentes
        if _normalizar_tema(item.get("tema")) != titulo_nuevo
    ]

    accion = "actualizado" if coincidencias else "añadido"
    fecha_analisis = nuevo_analisis.get("fecha_analisis")
    if not isinstance(fecha_analisis, str) or not fecha_analisis:
        raise ValueError("El análisis debe incluir una fecha para generar su id.")
    identificador = hashlib.md5(fecha_analisis.encode("utf-8")).hexdigest()
    analisis_guardado = {**nuevo_analisis, "id": identificador}
    resultado = sorted([analisis_guardado] + analisis_filtrados, key=_clave_orden_historico)
    _escribir_json_atomico(ANALISIS_FILE, resultado)
    return accion, len(resultado)


def buscar_analisis_por_titulo(titulo):
    titulo_buscar = _normalizar_tema(titulo)
    if not titulo_buscar:
        return None
    for analisis in cargar_analisis_historico():
        if _normalizar_tema(analisis.get("tema")) == titulo_buscar:
            return analisis
    return None

def eliminar_analisis(titulo):
    analisis_existentes = cargar_analisis_historico()
    titulo_eliminar = _normalizar_tema(titulo)
    analisis_filtrados = [
        item for item in analisis_existentes
        if _normalizar_tema(item.get("tema")) != titulo_eliminar
    ]
    eliminados = len(analisis_existentes) - len(analisis_filtrados)
    if eliminados > 0:
        _escribir_json_atomico(ANALISIS_FILE, analisis_filtrados)
    return eliminados


def eliminar_analisis_antiguos(dias=7):
    """Elimina análisis cuyo fecha_analisis tenga más de `dias` de antigüedad."""
    from datetime import timedelta, timezone

    analisis_existentes = cargar_analisis_historico()
    ahora = datetime.now(timezone.utc)
    analisis_filtrados = []
    for item in analisis_existentes:
        fecha_str = item.get("fecha_analisis")
        if not isinstance(fecha_str, str) or not fecha_str.strip():
            raise ValueError("Existe un análisis sin 'fecha_analisis' válida; no se puede aplicar la limpieza automática.")
        try:
            # Handle both naive and aware ISO strings
            fecha = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
        except Exception as error:
            raise ValueError(f"Fecha de análisis inválida: {fecha_str!r}") from error
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=timezone.utc)
        edad = ahora - fecha.astimezone(timezone.utc)
        if edad <= timedelta(days=dias):
            analisis_filtrados.append(item)
        # else: drop (older than dias)
    eliminados = len(analisis_existentes) - len(analisis_filtrados)
    if eliminados > 0:
        _escribir_json_atomico(ANALISIS_FILE, analisis_filtrados)
    return eliminados

def cargar_noticias():
    """Carga noticias desde el feed JSON publicado en GitHub."""
    if not NEWS_JSON_URL or not NEWS_JSON_URL.strip():
        raise ValueError(
            "Falta configurar NEWS_JSON_URL. Añade a config/.env la URL "
            "pública del feed JSON de noticias."
        )

    response = requests.get(NEWS_JSON_URL, timeout=60)
    response.raise_for_status()
    noticias = response.json()

    if not isinstance(noticias, list):
        raise ValueError("La respuesta del feed de noticias debe ser una lista JSON.")
    if not noticias:
        raise ValueError("El feed de noticias está vacío.")

    return noticias


def cargar_noticias_toon():
    """Carga noticias desde un corpus TOON (recomendado para reducir tokens)."""
    if not NEWS_TOON_URL or not NEWS_TOON_URL.strip():
        raise ValueError(
            "Falta configurar NEWS_TOON_URL. Añade a config/.env la URL "
            "pública del corpus TOON de noticias."
        )

    response = requests.get(NEWS_TOON_URL, timeout=60)
    response.raise_for_status()
    texto = response.text

    try:
        noticias = toon_format.loads(texto)
    except Exception as error:
        raise ValueError(f"No se pudo decodificar el corpus TOON: {error}") from error

    if not isinstance(noticias, list):
        raise ValueError("El corpus TOON debe decodificarse a una lista JSON de noticias.")
    if not noticias:
        raise ValueError("El corpus TOON está vacío.")

    # Validate required fields for downstream usage
    for i, noticia in enumerate(noticias):
        if not isinstance(noticia, dict):
            raise ValueError(f"La noticia en la posición {i} no es un objeto válido.")
        if not obtener_id_noticia(noticia):
            raise ValueError(f"La noticia en la posición {i} no tiene un 'id' válido.")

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

def extraer_tags_unicos(noticias, tags_permitidos=None):
    """Extrae la unión deduplicada de tags de una colección de noticias.

    Solo se consideran tags que sean cadenas no vacías. La deduplicación
    ignora mayúsculas/minúsculas y espacios exteriores, pero conserva la
    primera forma vista para no perder la grafía original.

    Si ``tags_permitidos`` se proporciona, solo se incluyen tags cuya forma
    normalizada exista en ese catálogo y se usa el nombre canónico del catálogo.
    """
    catalogo = None
    if tags_permitidos is not None:
        catalogo = {}
        for tag_catalogo in tags_permitidos:
            if not isinstance(tag_catalogo, str):
                continue
            tag_catalogo_limpio = tag_catalogo.strip()
            if not tag_catalogo_limpio:
                continue
            clave_catalogo = _normalizar_texto_busqueda(tag_catalogo_limpio) or tag_catalogo_limpio.casefold()
            # Conserva la primera forma canónica vista en el catálogo.
            catalogo.setdefault(clave_catalogo, tag_catalogo_limpio)

    tags_unicos = []
    vistos = set()
    for noticia in noticias or []:
        if not isinstance(noticia, dict):
            continue
        tags_noticia = noticia.get("tags", [])
        if isinstance(tags_noticia, str):
            tags_noticia = [tags_noticia]
        elif not isinstance(tags_noticia, (list, tuple, set)):
            continue
        for tag in tags_noticia:
            if not isinstance(tag, str):
                continue
            tag_limpio = tag.strip()
            if not tag_limpio:
                continue
            clave = _normalizar_texto_busqueda(tag_limpio) or tag_limpio.casefold()
            if clave in vistos:
                continue
            if catalogo is not None:
                tag_canonico = catalogo.get(clave)
                if tag_canonico is None:
                    continue
                tag_limpio = tag_canonico
            vistos.add(clave)
            tags_unicos.append(tag_limpio)
    return sorted(tags_unicos, key=lambda valor: (_normalizar_texto_busqueda(valor), valor.casefold(), valor))

def _normalizar_texto_busqueda(valor):
    """Normaliza texto para búsquedas sin distinguir mayúsculas, tildes o puntuación."""
    if not isinstance(valor, str):
        return ""

    texto = unicodedata.normalize("NFKD", valor).casefold()
    texto = "".join(caracter for caracter in texto if not unicodedata.combining(caracter))
    texto = "".join(caracter if caracter.isalnum() else " " for caracter in texto)
    return " ".join(texto.split())


def _noticia_contiene_tag(noticia, tag_normalizado):
    """Comprueba un tag en metadatos o como término/frase en el texto de la noticia."""
    tags_noticia = noticia.get("tags", [])
    if isinstance(tags_noticia, str):
        tags_noticia = [tags_noticia]
    elif not isinstance(tags_noticia, (list, tuple, set)):
        tags_noticia = []

    if any(_normalizar_texto_busqueda(tag) == tag_normalizado for tag in tags_noticia):
        return True

    campos_texto = (
        noticia.get("title"),
        noticia.get("subtitle"),
        noticia.get("body"),
        noticia.get("content"),
    )

    # Buscar cada campo por separado evita crear coincidencias entre el final de un
    # campo y el principio de otro. Los espacios evitan coincidencias parciales.
    return any(
        f" {tag_normalizado} " in f" {_normalizar_texto_busqueda(campo)} "
        for campo in campos_texto
        if isinstance(campo, str) and campo.strip()
    )


def filtrar_noticias(noticias, tags_seleccionados, limite=30):
    """Filtra por todos los tags seleccionados, buscando en tags y texto normalizado.

    Cada tag puede coincidir con una etiqueta estructurada de la noticia o aparecer
    como palabra/frase en su título, subtítulo, body o content. Se eliminan diferencias
    de mayúsculas, tildes, puntuación y espacios antes de comparar.
    """
    tags_normalizados = [
        tag_normalizado
        for tag_normalizado in (
            _normalizar_texto_busqueda(tag) for tag in (tags_seleccionados or [])
        )
        if tag_normalizado
    ]

    if not tags_normalizados:
        return []

    noticias_filtradas = [
        noticia
        for noticia in noticias
        if isinstance(noticia, dict)
        and all(_noticia_contiene_tag(noticia, tag) for tag in tags_normalizados)
    ]

    try:
        noticias_filtradas_ordenadas = sorted(
            noticias_filtradas,
            key=lambda x: datetime.fromisoformat(x.get('date', '').replace('Z', '+00:00')),
            reverse=True
        )
    except (TypeError, ValueError):
        noticias_filtradas_ordenadas = noticias_filtradas

    if limite is not None and len(noticias_filtradas_ordenadas) > limite:
        return noticias_filtradas_ordenadas[:limite]

    return noticias_filtradas_ordenadas


def buscar_noticias_por_titulo(noticias, consulta, limite=30):
    """Busca una palabra o frase normalizada únicamente en el título."""
    consulta_normalizada = _normalizar_texto_busqueda(consulta)
    if not consulta_normalizada:
        return []

    resultados = [
        noticia
        for noticia in noticias
        if isinstance(noticia, dict)
        and consulta_normalizada
        in f" {_normalizar_texto_busqueda(noticia.get('title'))} "
    ]
    try:
        resultados.sort(
            key=lambda noticia: datetime.fromisoformat(
                noticia.get("date", "").replace("Z", "+00:00")
            ),
            reverse=True,
        )
    except (TypeError, ValueError):
        pass

    return resultados if limite is None else resultados[:limite]


def _normalizar_id_noticia(valor):
    """Normaliza un ID de noticia para comparaciones exactas de identidad."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return ""
    if isinstance(valor, int):
        return str(valor)
    if isinstance(valor, str):
        return valor.strip()
    return ""


def obtener_id_noticia(noticia):
    """Devuelve el identificador canónico de una noticia.

    Solo se admite el campo `id` de la noticia.
    """
    if not isinstance(noticia, dict):
        return ""
    return _normalizar_id_noticia(noticia.get("id"))


def seleccionar_noticias_por_ids(noticias, ids, limite=30):
    """Selecciona noticias por su campo `id`.

    Solo se considera el campo `id`. Los IDs vacíos se rechazan; los IDs no
    encontrados en el corpus se omiten con aviso (p. ej. si ya salieron de la
    ventana rolling del TOON). Si no queda ningún ID válido, se lanza error.
    """
    if ids is None:
        raise ValueError("Debes indicar al menos un ID de noticia.")

    ids_solicitados = []
    vistos = set()
    for valor in ids:
        identificador = _normalizar_id_noticia(valor)
        if not identificador:
            raise ValueError("Todos los IDs de noticias deben ser valores no vacíos.")
        if identificador not in vistos:
            vistos.add(identificador)
            ids_solicitados.append(identificador)

    if not ids_solicitados:
        raise ValueError("Debes indicar al menos un ID de noticia.")

    if limite is not None and len(ids_solicitados) > limite:
        raise ValueError(
            f"Puedes seleccionar como máximo {limite} noticias para el análisis."
        )

    indice_por_id = {}
    for noticia in noticias or []:
        if not isinstance(noticia, dict):
            continue
        identificador = obtener_id_noticia(noticia)
        if identificador and identificador not in indice_por_id:
            indice_por_id[identificador] = noticia

    faltantes = [identificador for identificador in ids_solicitados if identificador not in indice_por_id]
    if faltantes:
        import sys
        faltantes_texto = ", ".join(faltantes)
        print(
            f"AVISO: se omiten IDs no encontrados en el corpus: {faltantes_texto}.",
            file=sys.stderr,
        )
        ids_encontrados = [identificador for identificador in ids_solicitados if identificador in indice_por_id]
        if not ids_encontrados:
            raise ValueError(f"No se encontraron noticias para los IDs: {faltantes_texto}.")
        return [indice_por_id[identificador] for identificador in ids_encontrados]

    return [indice_por_id[identificador] for identificador in ids_solicitados]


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
