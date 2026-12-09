# Especificación 001 — Selección de noticias por tags y flujo editorial de Objective View

## 1. Contexto y objetivo

Objective View permite al usuario seleccionar uno o varios tags de un diccionario externo, localizar noticias relacionadas mediante coincidencias deterministas en `body` y ejecutar un flujo editorial asistido por IA con validaciones humanas obligatorias.

La selección temática no es una búsqueda libre de keywords ni una clasificación automática global. Los tags y sus términos asociados proceden del diccionario. La aplicación no utiliza `article.tags` para decidir qué noticias coinciden.

El usuario selecciona tags, revisa e incluye/excluye noticias candidatas, valida evidencias, revisa el artículo y aprueba expresamente el texto exacto que se enviará a X.

## 2. Fuentes de datos

### 2.1. Noticias

`https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json`

La respuesta debe ser un array JSON de registros. Se conservarán los campos originales disponibles, especialmente `id`, `newspaper`, `date`, `tags`, `title`, `subtitle`, `url`, `author`, `image`, `body`, `hash` y `scraped_at`.

Para participar en el matching, un registro debe tener `body` textual no vacío. La ausencia de otros campos opcionales no lo invalida. Los registros sin `body` válido se descartan con diagnóstico individual.

### 2.2. Diccionario de tags

`https://raw.githubusercontent.com/Alfesito/News_Intelligence/refs/heads/main/data/tag_dictionary.json`

El diccionario es la única fuente de tags seleccionables y de los términos/variantes asociados a cada tag. Antes de implementar el parser, se deberá comprobar la estructura real del JSON y documentar el mapeo exacto entre una entrada del diccionario y sus términos de matching. No se deben inventar nombres de campos ni inferir términos a partir de noticias.

Si el diccionario no se puede obtener o parsear, la operación de selección falla de forma explícita. No se permite sustituirlo por una lista local inventada, por `article.tags` ni por keywords libres.

Si una entrada individual del diccionario es inválida pero la raíz y el resto de
entradas son válidas, se emitirá un diagnóstico para esa entrada, no se ofrecerá
como tag seleccionable y se conservarán las entradas válidas. Una estructura
global inválida detiene la selección completa.

## 3. Reglas de selección y matching

### RF-1. Carga de las fuentes

1. CUANDO el usuario acceda a la selección temática, el sistema DEBERÁ cargar el diccionario externo de tags.
2. CUANDO el usuario solicite consultar noticias, el sistema DEBERÁ cargar la fuente JSON de noticias.
3. SI una fuente no está disponible, devuelve un estado HTTP no satisfactorio o contiene JSON inválido, ENTONCES el sistema DEBERÁ mostrar un error claro en español y no generar resultados basados en datos parciales o inventados.
4. El sistema DEBERÁ validar que las noticias son un array JSON y que el diccionario tiene la estructura esperada una vez verificada contra el recurso real.
5. Los errores de registros individuales deberán diagnosticarse sin descartar el resto de registros válidos.

### RF-2. Selección de tags

1. El sistema DEBERÁ mostrar los tags seleccionables procedentes del diccionario.
2. El usuario DEBERÁ poder seleccionar uno o varios tags.
3. El sistema NO DEBERÁ ofrecer un campo de entrada libre de keywords como mecanismo alternativo de selección.
4. El sistema NO DEBERÁ exigir un título/tema escrito por el usuario para ejecutar el matching.
5. Si el diccionario incluye un campo de disponibilidad o frecuencia (por ejemplo, `total`), solo se aplicarán filtros basados en ese campo si están definidos por el propio contrato del diccionario y comprobados en su implementación. No se inferirán reglas a partir de campos desconocidos.
6. El sistema DEBERÁ conservar la identidad del tag seleccionado y los términos asociados que se utilizarán en la búsqueda.

El usuario puede aportar un título o tema editorial opcional antes de generar el
análisis. Ese texto se incorpora al contexto del agente editorial, pero nunca
participa en el matching ni puede convertir una noticia en candidata.

En la estructura verificada de esta versión, cada clave del diccionario es un
tag y su único término de matching es la propia clave (`[tag]`). `title`,
`subtitle` y `total` son contadores y no términos. `total == 0` no excluye el
tag. Una variante futura solo podrá utilizarse si aparece explícitamente en una
estructura del diccionario previamente verificada y documentada.

### RF-3. Matching exclusivo sobre `body`

1. El sistema DEBERÁ buscar únicamente en el campo `body` de cada noticia.
2. Los términos de búsqueda DEBERÁN proceder exclusivamente de los tags seleccionados y de sus términos/variantes definidos en el diccionario.
3. El sistema NO DEBERÁ buscar en `article.tags`, `title`, `subtitle`, `author`, `newspaper`, `date`, `url`, `image`, `hash`, `scraped_at` ni ningún otro metadato.
4. El matching será literal por substring y no semántico. No se utilizarán embeddings, NER, sinónimos inferidos, stemming, lematización, fuzzy matching ni corrección ortográfica.
5. La comparación ignorará mayúsculas/minúsculas. No se eliminarán tildes ni se normalizarán puntuación o espacios, salvo que una variante figure explícitamente como término distinto en el diccionario.
6. Una noticia coincidirá con un tag si su `body` contiene al menos uno de los términos asociados a ese tag.
7. Si se seleccionan varios tags, se aplicará semántica AND: una noticia será candidata solo si coincide con al menos un término de cada tag seleccionado.
8. La búsqueda se realizará sobre el `body` completo, sin resumirlo ni modificarlo previamente.
9. Un registro con `body` ausente, no textual o vacío se excluirá del matching y tendrá un diagnóstico. La ausencia de otros campos no impedirá el matching.

Una relación `tag → término → noticia` se conserva una sola vez aunque el mismo
término aparezca varias veces dentro de `body`. Las noticias seleccionadas se
muestran una sola vez por registro de fuente; dos registros distintos no se
fusionan aunque compartan `id`, `hash`, URL o contenido.

### RF-4. Unión, deduplicación de presentación y trazabilidad

1. El resultado global será la unión de las noticias que coincidan con cualquiera de los tags seleccionados.
2. Una misma noticia no aparecerá repetida en la interfaz por coincidir con varios tags o términos.
3. La deduplicación de presentación DEBERÁ conservar todas las coincidencias: tag seleccionado, término que coincidió y referencia al registro de noticia.
4. No se deduplicarán automáticamente registros diferentes de la fuente por similitud de título, `body`, `id`, `hash` o URL. La identidad de noticia y cualquier deduplicación adicional requerirán una regla explícita verificada en el repositorio.
5. El sistema mostrará, como mínimo, el número de noticias coincidentes por tag, el total de noticias únicas mostradas y las coincidencias tag-término de cada noticia.

### RF-5. Revisión humana y confirmación

1. El sistema DEBERÁ mostrar las noticias candidatas y los metadatos disponibles, incluidos titular, medio, fecha, URL y contenido cuando existan.
2. El usuario podrá incluir o excluir noticias de la lista de candidatas.
3. El usuario NO podrá añadir noticias que no hayan resultado del matching.
4. El sistema DEBERÁ conservar las razones de inclusión: tags, términos coincidentes y referencia a la noticia.
5. Si el usuario excluye todas las noticias, no se podrá iniciar el análisis.
6. Al confirmar, el sistema congelará los tags seleccionados, las noticias incluidas, sus datos originales disponibles, las coincidencias y los diagnósticos. Los cambios posteriores en la fuente externa no modificarán esa selección confirmada.

### Selector de noticias recientes

1. El selector incorpora únicamente registros con `date` válida y edad menor de 24 horas. Fechas ausentes, inválidas, futuras o con antigüedad `>=24h` se excluyen.
2. Cada candidata muestra titular, periodico y un botón **Ver noticia**.
3. Al pulsar **Ver noticia**, el panel derecho combina `title + subtitle + body` en un único box y ofrece **Abrir en el periodico**, que abre `url` en una nueva ventana. No se muestra un campo URL ni un encabezado **Noticia seleccionada**.
4. Todos los datos proceden de `noticias_72h`; no se inventan campos ni se exige nada fuera de esa fuente.

## 4. Flujo de análisis y edición

### RF-6. Article Analyst: análisis individual

1. Tras confirmar la selección, el sistema DEBERÁ ejecutar un análisis independiente por cada noticia incluida.
2. Cada análisis individual DEBERÁ mantener una referencia inequívoca al registro original.
3. El análisis podrá extraer hechos, actores, fechas, lugares, cifras, declaraciones, fuentes citadas, opiniones, incertidumbres y posibles contradicciones internas, siempre que estén presentes en el artículo.
4. El agente NO DEBERÁ mezclar prematuramente contenidos de noticias distintas ni presentar una afirmación como verificada solo por aparecer publicada en un medio.
5. La información ausente se representará como desconocida, no se completará mediante suposiciones.

### RF-7. Validación por noticia no aplica

No existe una fase separada de validación de evidencias. La confirmación humana
final revisa análisis y artículo; no se solicitan marcas por claim.

### RF-8. Análisis temático consolidado

1. Después de los análisis individuales, el sistema DEBERÁ generar un único análisis temático consolidado a partir de las noticias confirmadas, los análisis individuales, incertidumbres y contradicciones. No se requiere validación humana por noticia; la revisión editorial humana final cubre análisis y artículo. No se marcará información automáticamente como independientemente verificada. Las discrepancias entre noticias deberán conservarse; no se inventará una reconciliación.
2. El análisis consolidado DEBERÁ incluir resumen objetivo, 5W1H, puntos comunes, divergencias, cobertura por medio, estadísticas verificables y referencias mínimas. Python calculará cobertura, estadísticas, referencias, URLs, conteos, fechas y metadatos. El histórico no guardará análisis individuales, evidencias, diagnósticos, sesgo, sentimiento ni incertidumbres.
3. El sistema NO DEBERÁ generar puntuaciones arbitrarias ni completar campos no evaluados como si fueran resultados.
4. El campo `sesgo_detectado` y cualquier métrica de sentimiento/sensacionalismo solo se rellenarán si existe un método definido y realmente ejecutado. En caso contrario se emitirá `null` con diagnóstico de no evaluado.
5. Las listas y objetos vacíos (`[]`, `{}`) solo se utilizarán cuando se haya comprobado que están realmente vacíos. Los datos no disponibles o no evaluados se representarán como `null` con diagnóstico.
6. El análisis consolidado será la entrada documental del News Editor. No es el artículo periodístico final.

## 5. Contrato de salida y persistencia

### RF-9. Compatibilidad con el JSON histórico de Objective View

El fichero de salida será `data/analisis_historico.json`.

La estructura de referencia es:

`https://raw.githubusercontent.com/Alfesito/ObjectiveView/refs/heads/main/data/analisis_historico.json`

1. El fichero tendrá como raíz un array JSON de análisis temáticos.
2. Cada análisis consolidado completado se añadirá como un nuevo objeto del array.
3. Los registros existentes no se sobrescribirán, eliminarán, fusionarán ni reescribirán semánticamente.
4. El objeto nuevo conservará, cuando sean aplicables, los campos comunes del formato de referencia: `tema`, `fecha_analisis`, `total_articulos`, `resumen_objetivo`, `analisis_5w1h` (`que`, `quien`, `cuando`, `donde`, `por_que`, `como`), `puntos_comunes`, `divergencias`, `cobertura_por_medio`, `distribucion_articulos_por_medio`, `estadisticas`, `lista_medios`, `medios_unicos`, `modelo_usado`, `metodo`, `metadata`, `noticias_analizadas`.
5. Se añaden campos de trazabilidad `tags_seleccionados` y `articulos_analizados`; no se guardan análisis individuales, evidencias validadas, diagnósticos, sesgo, sentimiento ni incertidumbres.
6. `articulos_analizados` solo contendrá, para cada noticia incluida y analizada, `id` y `url`. No se inventarán valores ausentes.
7. `total_articulos`, `noticias_analizadas` y `estadisticas.total_articulos_analizados` deberán representar el número real de noticias efectivamente analizadas, no el número de candidatos iniciales.
8. `metadata.version` será `1` para los nuevos registros de esta versión del contrato. `metadata.guardado_en` contendrá la fecha/hora real de persistencia.
9. `fecha_analisis` contendrá la fecha/hora real del análisis en formato ISO 8601. No se inventará la zona horaria si el runtime no la proporciona.
10. `modelo_usado` identificará el modelo real si se conoce; de lo contrario será `null` y se añadirá un diagnóstico. `metodo` describirá el proceso realmente ejecutado.
11. Los campos opcionales de la muestra que no formen parte del análisis implementado no se fabricarán para aparentar compatibilidad.
12. La salida deberá validarse antes de persistirse.

Cada ejecución humana completada añade un objeto nuevo. Dos ejecuciones
distintas no se deduplican entre sí. La repetición técnica de una misma llamada
no se interpreta como una ejecución distinta dentro del flujo controlado.

### RF-10. Escritura append-only segura

1. Si `data/analisis_historico.json` no existe, el sistema lo creará con contenido `[]`.
2. Antes de añadir un registro, deberá comprobar que el fichero existente contiene un array JSON válido.
3. El sistema añadirá exactamente un objeto por análisis temático consolidado completado.
4. La escritura deberá realizarse de forma segura, preferiblemente escribiendo un fichero temporal validado y sustituyendo el original de forma atómica.
5. Si el fichero existente no es válido o no se puede escribir, el sistema mostrará un error y no sobrescribirá ni eliminará el contenido previo.
6. El proceso no deberá modificar los registros históricos existentes ni descartar campos que no conozca.
7. No se añadirá un registro si la generación o validación del análisis consolidado ha fallado.
8. El JSON histórico no será el mecanismo implícito para persistir borradores editoriales, revisiones de calidad o estados intermedios.

El estado intermedio se conserva únicamente durante la sesión de Streamlit. Al
cerrar o reiniciar la aplicación no se reanuda una ejecución incompleta.

## 6. Artículo y confirmación editorial

### RF-11. News Editor

1. El News Editor redactará un artículo periodístico completo a partir del análisis consolidado, las fuentes disponibles e incertidumbres.
2. El artículo incluirá titular, subtítulo cuando proceda, entradilla, cuerpo estructurado, contexto relevante, atribuciones, referencias e incertidumbres.
3. No será una concatenación de resúmenes ni una salida limitada a 5W1H.
4. No introducirá afirmaciones, cifras, citas ni fuentes que no estén respaldadas por las noticias y evidencias disponibles.
5. Las discrepancias relevantes y las limitaciones de las fuentes se mantendrán visibles.

### RF-12. Quality Reviewer

1. Un revisor independiente evaluará respaldo factual, fidelidad a fuentes, atribuciones, contradicciones, neutralidad, estructura y calidad lingüística.
2. La salida indicará `APPROVED` o `REQUIRES_REVISION`, con hallazgos, severidad y cambios solicitados.
3. Si requiere cambios, el artículo volverá al News Editor.
4. El número de ciclos completos `News Editor → Quality Reviewer` estará limitado por una configuración explícita. `max_iteraciones = 0` no ejecuta ciclos. Al alcanzar el límite sin aprobación, el flujo se detendrá y requerirá intervención humana.
5. La aprobación del Quality Reviewer no sustituye la aprobación editorial humana.

### RF-13. Confirmación humana final

1. La interfaz mostrará el análisis consolidado y el artículo redactado.
2. El usuario podrá confirmar explícitamente el resultado editorial.
3. La confirmación será necesaria antes de persistir el análisis consolidado.

### RF-14. Fuera de alcance

No se implementan X, Social Media Editor, redes sociales, publicación,
credenciales de publicación ni envío automático de noticias en este MVP.

## 7. Requisitos no funcionales

- La interfaz existente seguirá siendo Streamlit.
- La lógica de negocio será independiente de Streamlit.
- Se mantendrá una abstracción de proveedor LLM con Ollama como implementación local.
- Los modelos de datos deberán validarse con Pydantic y las respuestas incompletas o inválidas deberán diagnosticarse.
- Los tests de lógica de negocio serán deterministas y no dependerán de Internet, modelos reales ni publicaciones reales.
- Las credenciales y secretos no se incluirán en prompts ni logs.
- No se introducirán bases de datos, colas, microservicios ni dependencias nuevas sin necesidad demostrada en el repositorio.
- No se realizarán tareas fuera del alcance descrito.

## 8. Casos límite y pruebas de aceptación

### Selección

- Un tag seleccionado devuelve noticias cuyo `body` coincide con cualquiera de sus términos asociados.
- Varios tags aplican AND y solo conservan noticias que coinciden con todos los tags.
- Una noticia coincidente con varios tags aparece una sola vez, conservando todas las coincidencias.
- Una noticia que coincide solo en `title`, `subtitle` o `article.tags` no aparece.
- Una noticia que coincide solo en otro metadato no aparece.
- La ausencia de `body` válido produce descarte con diagnóstico.
- Los campos opcionales ausentes no invalidan un artículo con `body` válido.
- Se comprueba la comparación case-insensitive y que no se pliegan tildes.
- No hay matching semántico, por sinónimos, stemming o lematización.
- Un tag sin términos válidos no genera coincidencias ni términos inventados.
- Diccionario o fuente de noticias no disponible produce error explícito.
- El usuario puede excluir candidatos y confirmar una selección no vacía.
- No se permite añadir una noticia que no sea candidata.
- La selección confirmada permanece inalterada aunque cambie la fuente remota.

### Análisis y evidencias

- Se produce un análisis individual por cada noticia confirmada.
- Cada análisis conserva referencia a la noticia original.
- La revisión humana bloquea el avance hasta su confirmación.
- Las evidencias no verificadas no se presentan como hechos.
- Las contradicciones no se ocultan ni se resuelven mediante suposiciones.

### Salida JSON

- El fichero se crea como `[]` si no existe.
- El documento nuevo cumple el contrato y se añade al array.
- Los registros históricos se conservan exactamente.
- Se pueden preservar campos adicionales de registros históricos.
- El fichero corrupto o un error de escritura no provoca sobrescritura destructiva.
- No se añaden registros si el análisis consolidado no ha sido validado.
- No se generan scores arbitrarios ni campos no evaluados.

### Artículo y confirmación

- News Editor genera un artículo completo con referencias.
- Quality Reviewer detecta afirmaciones no respaldadas y respeta el límite de iteraciones.
- El usuario puede revisar y confirmar el análisis y el artículo.

## 9. Fuera de alcance

- News Scout y descubrimiento autónomo de noticias.
- News scraping.
- Clasificación global automática o agrupación automática de todo el dataset.
- Entrada libre de keywords como alternativa a seleccionar tags del diccionario.
- Búsqueda semántica, embeddings, NER, sinónimos inferidos, stemming o lematización para el matching.
- Verificación automática de evidencias sin intervención humana.
- X, redes sociales, publicación automática o programada.
- Migración a una base de datos sin justificación y aprobación.

## 10. Criterios de finalización

El MVP estará completo cuando se pueda seleccionar uno o varios tags del diccionario, recuperar la unión de noticias coincidentes exclusivamente en `body`, revisar y congelar la selección, analizar cada noticia individualmente, validar evidencias manualmente, generar y guardar el análisis consolidado en `data/analisis_historico.json` de forma append-only, redactar un artículo completo, someterlo a revisión independiente, preparar un texto para X y publicarlo únicamente tras aprobación humana explícita.

Las dudas sobre la estructura real del diccionario deberán resolverse inspeccionando el JSON antes de implementar el parser. No se deben sustituir por supuestos.
