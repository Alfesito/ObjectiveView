# Esquemas verificados de las fuentes externas

## Diccionario de tags

URL:

`https://raw.githubusercontent.com/Alfesito/News_Intelligence/refs/heads/main/data/tag_dictionary.json`

La raíz es un objeto JSON. Cada clave es un tag y cada valor contiene
`title`, `subtitle` y `total`. `title` y `subtitle` son contadores, no términos.
`total` representa `title + subtitle` y tampoco es término de matching.
`total == 0` no invalida el tag.

no hay variantes explícitas. En esta versión:

`terminos_de_matching(tag) == [tag]`

El `dictionary {}` es válido, aunque no ofrece tags seleccionables. no se usa fallback,
`article.tags` ni entrada libre de keywords. Una entrada individual
inválida se diagnostica y se omite; una raíz inválida detiene la operación.

El matching de Objective View busca solo en `body`, con substring literal e
insensibilidad a mayúsculas/minúsculas. No elimina tildes ni usa otros
metadatos, sinónimos, stemming, lematización o búsqueda semántica.

## Verificación reproducible

El comando siguiente consulta el recurso real únicamente para verificar su
estructura y no genera una copia local:

```sh
python3 -c 'import json, urllib.request; u="https://raw.githubusercontent.com/Alfesito/News_Intelligence/refs/heads/main/data/tag_dictionary.json"; d=json.load(urllib.request.urlopen(u)); assert isinstance(d, dict); k, v = next(iter(d.items()), (None, None)); assert k is None or (isinstance(k, str) and isinstance(v, dict) and set(v) == {"title", "subtitle", "total"}); print({"raiz": type(d).__name__, "entradas": len(d), "primera_entrada": k, "campos": sorted(v) if v else []})'
```

**RF cubiertos:** RF-1.4, RF-2.1, RF-2.5, RF-2.6, RF-3.2, RF-3.4, RF-3.5
y RF-3.6. También cubre trazabilidad del contrato de fuente.

## Fuente de noticias

URL:

`https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json`

La raíz es un array JSON. Cada registro conserva los campos originales
disponibles (`id`, `newspaper`, `date`, `tags`, `title`, `subtitle`, `url`,
`author`, `image`, `body`, `hash` y `scraped_at`) y añade la referencia interna
`indice_original`. `image` puede ser un objeto. `body` debe ser texto no vacío
para participar en matching; los demás campos ausentes no invalidan la noticia.
Los registros no objeto o con `body` inválido se diagnostican individualmente.
No se fusionan registros distintos por `id`, hash, URL, título o contenido.

El selector solo incorpora noticias con `date` ISO 8601 válida y edad **menor
de 24 horas**. Fechas ausentes, inválidas, futuras o con antigüedad `>=24h` se
excluyen. La fuente `noticias_72h` no pierde esos registros; solo no pasan al
matching. Las noticias candidatas muestran titular, periodico y un botón
**Ver noticia**; el panel derecho combina `title + subtitle + body` en un único
box y ofrece **Abrir en el periodico**, que abre `url` en una nueva ventana. No
hay campo URL ni encabezado **Noticia seleccionada**.

## Histórico

La salida es `data/analisis_historico.json`, con raíz array JSON. Se conserva
todo el contenido histórico y se añade un objeto por análisis consolidado
completado mediante operación append-only. El objeto nuevo se valida antes de
escribir y la escritura usa un temporal y escritura atómica mediante sustitución
cuando es posible.
Los registros antiguos no se migran ni se validan contra el esquema nuevo.
`metadata.version` vale `1` en los objetos nuevos y
`metadata.guardado_en` contiene la hora real de guardado.

El `titulo_editorial` es opcional y solo se conserva como contexto de la
ejecución editorial; no interviene en la selección ni en el matching.

Los campos comunes aplicables son `tema`, `fecha_analisis`,
`total_articulos`, `resumen_objetivo`, `analisis_5w1h`, `puntos_comunes`,
`divergencias`, `cobertura_por_medio`,
`distribucion_articulos_por_medio`, `estadisticas`, `lista_medios`,
`medios_unicos`, `modelo_usado`, `metodo`, `metadata`,
`noticias_analizadas`. La trazabilidad mínima contiene `tags_seleccionados` y
`articulos_analizados`, cuyos elementos solo conservan `id` y `url`.
No se guardan análisis individuales, evidencias validadas, diagnósticos,
sesgo, sentimiento ni incertidumbres en el histórico.

Los campos no evaluados se representan como `null` con diagnóstico; `[]` y `{}`
solo representan colecciones comprobadas como vacías. No se guardan aquí
borradores, revisiones de calidad, publicaciones ni estados intermedios.
