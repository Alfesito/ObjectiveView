# AGENTS.md — Objective View

## 1. Descripción del proyecto

Objective View es una aplicación web Python con interfaz Streamlit para seleccionar noticias por tags y producir un artículo periodístico mediante un flujo editorial asistido por Ollama y supervisado por una persona.

El usuario elige tags de un diccionario externo. La aplicación encuentra noticias asociadas buscando únicamente en el campo `body`. Después, el usuario revisa las noticias, valida evidencias, revisa el artículo y confirma el resultado editorial.

El MVP no es una redacción autónoma.

## 2. Alcance del MVP

1. Cargar el diccionario externo de tags.
2. Cargar el JSON externo de noticias.
3. Permitir seleccionar uno o varios tags del diccionario.
4. Buscar los términos asociados a esos tags exclusivamente en `body`.
5. Mostrar la unión de noticias coincidentes, sin duplicarlas en la interfaz y conservando la trazabilidad de cada coincidencia.
6. Permitir incluir/excluir noticias candidatas y confirmar la selección.
7. Ejecutar Article Analyst individualmente para cada noticia confirmada mediante Ollama.
8. Generar el análisis temático consolidado y añadirlo a `data/analisis_historico.json`.
9. Generar el artículo completo mediante News Editor.
10. Revisar el artículo y el análisis mediante una persona, sin agente automático.
11. Exigir confirmación humana del resultado editorial.
12. Guardar únicamente el análisis consolidado en el histórico JSON.

### Fuera del MVP

- News Scout o descubrimiento autónomo de noticias.
- Clasificación global o agrupación automática del dataset.
- Scraping de periódicos.
- Entrada libre de keywords para buscar noticias.
- Búsqueda semántica, embeddings, NER, sinónimos inferidos, stemming o lematización.
- Verificación autónoma de evidencias.
- X, publicación automática/programada o cualquier red social.
- Nuevas bases de datos o servicios sin justificación y aprobación.

## 3. Fuentes de datos

### 3.1. Noticias

`https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json`

El recurso contiene un array JSON. El campo `body` es el único campo permitido para matching. Los metadatos originales se conservan para mostrar las noticias, atribuir fuentes y mantener trazabilidad, pero nunca deciden si una noticia coincide.

Un registro sin `body` textual no participa en el matching y debe generar diagnóstico. La ausencia de otros campos opcionales no debe invalidar el registro.

### 3.2. Diccionario de tags

`https://raw.githubusercontent.com/Alfesito/News_Intelligence/refs/heads/main/data/tag_dictionary.json`

El diccionario define las opciones seleccionables y sus términos asociados. Antes de programar el parser, inspeccionar el JSON real y documentar el mapeo de campos. No asumir una estructura que no se haya verificado y no inventar términos.

El diccionario es obligatorio para la selección. Si falla su descarga o parseo, mostrar error; no usar fallback inventado ni `article.tags`.

En el contrato verificado de esta versión, cada clave del diccionario es un tag
y su único término de matching es la propia clave (`[tag]`). `title`,
`subtitle` y `total` son contadores, no términos. `total == 0` no excluye el
tag. Una futura variante solo podrá utilizarse después de verificar y
documentar explícitamente su estructura.

### 3.3. Reglas de matching

- El usuario selecciona uno o varios tags del diccionario; no introduce keywords libres.
- Los términos de matching proceden del tag seleccionado y de las variantes explícitas del diccionario.
- Buscar exclusivamente en `body`.
- Aplicar AND entre tags: debe coincidir al menos un término de cada tag seleccionado.
- La salida es la unión de los resultados.
- Una noticia se muestra una sola vez aunque coincida con varios tags/términos.
- Conservar para cada noticia todas las coincidencias `tag → término → noticia`.
- Matching literal substring, case-insensitive; no eliminar tildes ni normalizar semánticamente.
- No usar `article.tags`, `title`, `subtitle` ni ningún otro metadato como condición.
- No añadir deduplicación global por `id`, `hash` o similitud sin verificar una regla ya existente y aprobada.
- El título/tema editorial, si el usuario lo aporta, solo aporta contexto al análisis; nunca participa en el matching.

### 3.4. Revisión y congelación

El usuario puede incluir/excluir únicamente noticias candidatas. No puede añadir noticias no coincidentes. Antes del matching se conservan únicamente las noticias con `date` válida y edad menor de 24 horas; fechas ausentes, inválidas, futuras o anteriores no entran. Al confirmar, congelar tags, noticias, campos originales disponibles, coincidencias y diagnósticos para que cambios posteriores en el origen no alteren esa ejecución.

El selector muestra titular, periodico y un botón **Ver noticia**. Al pulsarlo, el panel derecho combina `title + subtitle + body` en un único box y ofrece **Abrir en el periodico**, que abre `url` en una nueva ventana. No se muestra un campo URL ni un título **Noticia seleccionada**. No se inventan campos; la fuente `noticias_72h` contiene `id`, `newspaper`, `date`, `title`, `subtitle`, `url`, `author`, `image`, `body`, `hash`, `scraped_at`, `tags` y referencias internas.

Interfaz responsiva: en pantallas anchas, lista y panel derecho comparten fila; en tablet/móvil se apilan. Contenedores, textos, botones, URLs y campos de lectura usan ancho adaptable, `clamp`, saltos de línea y alturas `vh`; Streamlit `layout="wide"`.

## 4. Flujo editorial y responsabilidades

### 4.1. Article Analyst

Analiza cada noticia confirmada de forma independiente. Extrae hechos, actores, fechas, lugares, cifras, declaraciones, fuentes citadas, opiniones e incertidumbres cuando estén presentes. Conserva la referencia a la noticia. No mezcla artículos ni inventa información.

Skill: `.agents/skills/article-analysis/SKILL.md`.

### 4.2. Análisis temático consolidado

Después de los análisis individuales, generar un único análisis conjunto a
partir de noticias confirmadas, análisis individuales e incertidumbres. No se
requiere validación humana de evidencias por noticia. Guardarlo en
`data/analisis_historico.json`. La revisión editorial humana final revisa el
análisis consolidado y el artículo. No marcar automáticamente información como
independientemente verificada.

El fichero debe ser un array JSON compatible con el formato de referencia:

`https://raw.githubusercontent.com/Alfesito/ObjectiveView/refs/heads/main/data/analisis_historico.json`

Añadir un nuevo objeto por análisis temático; no sobrescribir registros anteriores.
El histórico mínimo conserva `tags_seleccionados` y `articulos_analizados` con
solo `id` y `url`. No guardar `analisis_individuales`,
`evidencias_validadas`, `diagnosticos`, `sesgo_detectado`,
`analisis_sentimiento` ni `incertidumbres`. `metadata.version = 1` y
`metadata.guardado_en` real para cada nuevo registro.

Este fichero almacena el análisis temático consolidado, no el artículo final de News Editor ni estados intermedios. No introducir otro almacén o base de datos sin inspeccionar el repositorio y justificarlo.

### 4.3. News Editor

Redacta un artículo periodístico completo a partir del análisis consolidado: titular, subtítulo cuando proceda, entradilla, cuerpo, contexto, atribuciones, referencias e incertidumbres. No inventa ni oculta contradicciones.

Skill: `.agents/skills/news-writing/SKILL.md`.

### 4.4. Revisión humana del artículo

La persona revisa de forma independiente el respaldo factual, fuentes,
atribuciones, contradicciones, neutralidad, estructura y lenguaje. La
confirmación humana final es obligatoria antes de persistir. No existe un agente
automático de Quality Reviewer ni una skill asociada.

### 4.5. Confirmación humana final

La revisión automática no sustituye la confirmación humana del resultado final.
La persona revisa el análisis consolidado y el artículo y confirma
explícitamente antes de persistir el análisis. No existe ninguna etapa
de publicación ni integración con redes sociales.

## 5. Skills

Ubicación compartida:

```text
.agents/
└── skills/
    ├── article-analysis/SKILL.md
    └── news-writing/SKILL.md
```

Las skills son instrucciones reutilizables, no agentes ni código ejecutable. Codex/OpenCode pueden utilizarlas durante el desarrollo según su soporte. La aplicación Python incorpora explícitamente versiones sintetizadas y en caché de las skills autorizadas; no las carga automáticamente en cada herramienta ni ejecuta su contenido. Los documentos completos permanecen como referencia. Para reducir tokens con modelos pequeños se puede usar una skill runtime sintetizada que conserve accuracy, neutralidad, atribución, contradicciones, incertidumbres, estructura y contrato de salida. No acoplar la lógica de negocio a Codex u OpenCode.

## 6. Principios técnicos

- Python y Streamlit, reutilizando la estructura actual del repositorio.
- Separar interfaz, lógica de negocio, modelos, proveedores IA y persistencia.
- Usar modelos estructurados y validados con Pydantic.
- Abstraer Ollama mediante un cliente LLM sustituible.
- No introducir dependencias, servicios o bases de datos innecesarios.
- Mantener trazabilidad desde la noticia original hasta análisis, evidencia y artículo.
- Cada afirmación del artículo debe enlazar con una o más evidencias.
- No implementar X, redes sociales ni publicación en este MVP.
- No inventar campos, datos, referencias, métricas o estados.
- Gestionar errores HTTP, JSON, modelos y publicación de forma explícita.
- No exponer secretos en código, prompts ni logs.

## 7. Persistencia del análisis

Ruta obligatoria del análisis temático histórico: `data/analisis_historico.json`.

- Raíz array JSON; crear como `[]` si no existe.
- Añadir un objeto nuevo por análisis consolidado completado.
- Preservar todos los objetos existentes y sus campos, incluso si hay campos adicionales.
- Validar JSON existente y objeto nuevo antes de escribir.
- Escritura segura/atómica cuando sea posible.
- Si el fichero está corrupto o no se puede escribir, detener el guardado y no sobrescribir destructivamente.
- No guardar como análisis completo un resultado parcial o fallido.
- No confundir este fichero con borradores editoriales ni estado de publicación.
- El estado intermedio de una ejecución vive únicamente en `st.session_state`.
  Si se cierra o reinicia la aplicación, la ejecución no se reanuda en este MVP.
- Cada ejecución humana completada genera un nuevo objeto histórico; repetir una
  ejecución distinta no se deduplica como si fuera la misma.

## 8. Calidad y pruebas

Las pruebas de lógica de negocio serán deterministas y no dependerán de red, APIs reales de IA ni publicaciones reales.

Cubrir, como mínimo:

- Diccionario válido, vacío, no disponible y con estructura inválida.
- Uno y varios tags.
- Semántica AND.
- Matching solo en `body`.
- Exclusión de coincidencias en `title`, `subtitle`, `article.tags` y otros metadatos.
- Case-insensitive sin eliminación de tildes.
- Unión de resultados y deduplicación de presentación.
- Trazabilidad de todos los tags/términos coincidentes.
- `body` ausente o inválido y otros campos opcionales ausentes.
- Inclusión/exclusión manual y congelación.
- Análisis individual y trazabilidad.
- Bloqueo hasta validación humana.
- Persistencia append-only, preservación de registros y manejo de fichero corrupto.
- Revisión de calidad con límite de iteraciones.
- Confirmación humana final, persistencia append-only y errores del proveedor Ollama.

### 8.1. Rendimiento local de Ollama

El rendimiento se optimiza sin reducir la trazabilidad ni introducir
concurrencia prematura. En equipos con aproximadamente 9 GB de memoria
disponible:

- Medir por separado Article Analyst, Consolidator y News Editor.
- Reutilizar los análisis individuales durante los rerenders de Streamlit.
- No reenviar registros, análisis o evidencias duplicadas al modelo.
- No truncar `body` sin una decisión editorial explícita.
- Mantener inicialmente el procesamiento secuencial.
- Probar primero el modelo ya instalado antes de descargar otro.
- La revisión humana no consume llamadas al LLM.
- Configurar explícitamente `num_ctx`, `temperature` y `keep_alive`.
- Cada optimización debe incluir una comparación de tiempo, memoria y calidad
  factual con fixtures deterministas.

### 8.2. Contrato mínimo LLM y composición Python

- Enviar al LLM únicamente `title`, `subtitle` y `body`.
- No enviar URLs ni metadatos innecesarios.
- El LLM devuelve solo síntesis, 5W+1H, puntos comunes, divergencias e
  incertidumbres.
- Python construye fechas, conteos, cobertura por medio (solo conteos),
  referencias, URLs,
  tags, diagnósticos y metadatos.
- No pedir al LLM que genere el JSON histórico completo.

## 9. Instrucciones de trabajo para agentes de desarrollo

Antes de modificar código:

1. Inspeccionar la estructura real del repositorio y los archivos existentes.
2. Leer `docs/constitution.md`, la especificación vigente y documentación relacionada si existen.
3. Verificar el esquema real del diccionario de tags y de la fuente de noticias.
4. Identificar qué componentes pueden reutilizarse.
5. Proponer cambios pequeños, alineados con este MVP.

Durante la implementación:

- No crear módulos duplicados ni reestructurar el proyecto sin necesidad.
- No implementar funcionalidades fuera del alcance.
- Añadir tests para cada comportamiento.
- Mantener actualizados estos documentos si cambia un contrato aprobado.
- Si una decisión no está definida o los datos externos no la permiten comprobar, documentar la duda en lugar de inventar una solución.
