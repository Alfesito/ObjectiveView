# Plan técnico 001 — MVP de Objective View

## 0. Propósito y límites

Este documento describe la arquitectura que implementará `specs/001-x-mvp/spec.md`.
No implementa código ni convierte OpenCode/Codex en proveedor de inferencia.

El MVP es una herramienta editorial supervisada:

1. carga el diccionario externo y las noticias;
2. permite seleccionar tags, buscar exclusivamente en `body` y revisar candidatas;
3. congela una selección confirmada;
4. analiza cada noticia de forma independiente;
5. exige revisión humana de evidencias;
6. consolida y persiste el análisis histórico;
7. redacta, revisa y adapta el artículo;
8. publica en X únicamente después de aprobar el texto exacto.

No incluye scraping, News Scout, clasificación global, búsqueda semántica, verificación
autónoma de evidencias, publicación programada ni redes distintas de X.

## Enmienda vigente: Ollama/Pydantic y ausencia de publicación

Esta enmienda sustituye cualquier referencia posterior a X, Social Media Editor o
X Publisher. El MVP vigente termina en la confirmación humana del artículo y
persiste únicamente el análisis consolidado.

- El proveedor de inferencia local es Ollama mediante la biblioteca oficial.
- Los contratos de entrada y salida se validan con Pydantic.
- El proveedor se abstrae mediante un cliente LLM sustituible y un cliente falso.
- El orquestador vigente es `EditorialOrchestrator` y controla estados explícitos.
- Las pruebas nunca requieren un servidor Ollama, Internet ni publicación.
- La selección conserva la semántica AND acordada: cada noticia debe coincidir
  con todos los tags seleccionados.
- No existe Human Evidence Check ni validación humana por noticia. Consolidación
  usa análisis individuales, incertidumbres y contradicciones; revisión humana
  final sobre análisis y artículo.
- `OLLAMA_HOST`, `OLLAMA_MODEL`, `OLLAMA_TEMPERATURE`, `OLLAMA_TIMEOUT`,
  `OLLAMA_NUM_CTX` y `OLLAMA_NUM_PREDICT` son configurables externamente.

## Plan de rendimiento local

La optimización se realizará después de medir y no mediante cambios arbitrarios
de modelo. El orden será: instrumentación por fase, reutilización en
`st.session_state`, eliminación de contexto duplicado, configuración explícita
de `num_ctx`/`keep_alive`, límite inicial de un ciclo de calidad y comparación
A/B de modelos. El procesamiento seguirá secuencial.

Con aproximadamente 9 GB disponibles no se descargará un modelo mayor hasta
medir `llama3.2:latest`. No se truncará silenciosamente el `body`; la fidelidad
factual prevalece sobre la velocidad. Toda optimización requiere tests de
tiempo/contexto y comprobación de calidad factual.

**RF cubiertos:** RF-1–RF-14.  
**Constitución:** stack mínimo, separación de interfaz, tests deterministas,
persistencia protegida e idioma español.

## 1. Restricciones heredadas y contrato de fuentes

### 1.1. Constitución

- Se reutilizará la estructura existente antes de crear módulos nuevos.
- La lógica de negocio no importará Streamlit.
- No se añadirá una base de datos, cola, microservicio o dependencia sin justificación
  demostrable.
- Los modelos de entrada y salida se validarán antes de pasar de fase.
- Los tests no accederán a Internet, modelos reales ni X.
- Los mensajes de error, nombres públicos, documentación y logs estarán en español.
- Los secretos se leerán únicamente en el adaptador que los necesite y nunca se
  incorporarán a prompts o logs.

**RF cubiertos:** RF-1.3, RF-6.5, RF-8.3–RF-8.5, RF-9.12, RF-10.1–RF-10.8,
RF-14.1–RF-14.7.

### 1.2. Fuentes

- Noticias: `https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json`.
  La raíz debe ser un array. Se conservan los campos originales disponibles:
  `id`, `newspaper`, `date`, `tags`, `title`, `subtitle`, `url`, `author`, `image`,
  `body`, `hash` y `scraped_at`.
- Diccionario:
  `https://raw.githubusercontent.com/Alfesito/News_Intelligence/refs/heads/main/data/tag_dictionary.json`.
  Su estructura real se inspeccionará y documentará antes de implementar el parser.
  En la estructura verificada de esta versión, cada clave es un tag y su único
  término de matching es `[clave]`; `title`, `subtitle` y `total` son contadores
  y `total == 0` no excluye el tag. No se asumirán variantes o filtros no
  definidos por el recurso.
- Histórico de referencia:
  `https://raw.githubusercontent.com/Alfesito/ObjectiveView/refs/heads/main/data/analisis_historico.json`.

Si una fuente global falla, se detiene la operación y se muestra un error claro en
español. Los errores de registros individuales se diagnostican y no invalidan los
registros válidos.

Una entrada individual inválida del diccionario se diagnostica y no se ofrece
como seleccionable; las entradas válidas continúan disponibles. Una relación
`tag → término → noticia` se representa una sola vez aunque el término aparezca
varias veces en `body`. La identidad de presentación de una noticia es el
registro de fuente identificado por `indice_original`.

**RF cubiertos:** RF-1.1–RF-1.5, RF-2.1, RF-2.5, RF-2.6, RF-3.1–RF-3.9.

## 2. Estructura de módulos

La siguiente estructura es lógica y orientativa. Los nombres definitivos deberán
adaptarse a los archivos existentes; no se crearán capas duplicadas.

```text
src/
├── interfaz/
│   └── streamlit_app.py
├── configuracion/
│   └── ajustes.py
├── fuentes/
│   ├── transporte.py
│   ├── noticias.py
│   └── diccionario_tags.py
├── modelos/
│   ├── diagnosticos.py
│   ├── seleccion.py
│   ├── analisis.py
│   ├── articulo.py
│   ├── publicacion_x.py
│   └── flujo.py
├── seleccion/
│   ├── matching.py
│   └── revision_noticias.py
├── agentes/
│   ├── article_analyst.py
│   ├── news_editor.py
│   └── prompts_runtime.py
├── editorial/
│   ├── flujo_editorial.py
│   └── consolidacion.py
├── proveedores/
│   ├── contrato.py
│   └── proveedor_falso.py
├── persistencia/
│   └── analisis_historico.py
├── integraciones/
│   ├── contrato_x.py
│   ├── x_publisher.py
│   └── publicador_x_falso.py
├── tests/
└── docs/
```

### 2.1. Responsabilidades y RF

| Parte | Responsabilidad | RF |
|---|---|---|
| `configuracion` | URLs, ruta histórica, límites y configuración sin exponer secretos | RF-1.1–RF-1.3, RF-12.4, RF-14.2, RF-14.6 |
| `fuentes` | transporte inyectable, HTTP, JSON y validación de fuentes | RF-1.1–RF-1.5 |
| `modelos` | contratos validados, referencias, diagnósticos y estados | RF-1.4–RF-1.5, RF-4.3–RF-4.5, RF-6.2, RF-7.2, RF-8.1–RF-8.5, RF-9, RF-12–RF-14 |
| `seleccion/matching` | tags, términos, matching literal sobre `body`, AND y trazabilidad | RF-2.1–RF-2.6, RF-3.1–RF-3.9, RF-4.1–RF-4.5 |
| `seleccion/revision_noticias` | incluir/excluir y congelar la selección | RF-5.1–RF-5.6 |
| `agentes/article_analyst` | una salida estructurada independiente por noticia | RF-6.1–RF-6.5 |
| `editorial/consolidacion` | generar el único análisis documental a partir de análisis individuales e incertidumbres | RF-8.1–RF-8.6 |
| `persistencia` | validar y añadir de forma append-only al histórico | RF-9.1–RF-9.12, RF-10.1–RF-10.8 |
| `agentes/news_editor` | artículo completo y trazable | RF-11.1–RF-11.5 |
| `agentes/quality_reviewer` | revisión independiente y ciclo limitado | RF-12.1–RF-12.5 |
| `agentes/social_media_editor` | borrador fiel para X, sin publicar | RF-13.1–RF-13.5 |
| `proveedores/ollama_cliente` | inferencia local, JSON Schema y validación Pydantic | RF-6–RF-12 |
| `editorial/flujo_editorial` | gates y transiciones, sin saltar aprobaciones | RF-5.5–RF-5.6, RF-7.3, RF-8.1, RF-10.7, RF-12.3–RF-12.5, RF-13.3–RF-13.4, RF-14.1 |
| `editorial/orquestador` | estados, gates y confirmación humana final | RF-5–RF-13 |
| `interfaz` | presentación Streamlit y captura de decisiones, sin lógica de negocio | RF-1, RF-2, RF-4, RF-5, RF-7, RF-11–RF-13 |

### 2.2. Dependencias permitidas

La dirección de dependencias será:

```text
interfaz → editorial → selección/modelos
                         ↑
fuentes ─────────────────┘
editorial → agentes → proveedores
editorial → persistencia
integraciones → modelos/configuración
```

`modelos`, `seleccion`, `fuentes`, `persistencia` e `integraciones` no importarán
Streamlit. Los agentes dependerán del contrato de proveedor, no de un SDK concreto.

**RF cubiertos:** RF-1–RF-14; garantiza además la separación exigida por la
constitución.

## 3. Modelo de datos JSON y trazabilidad

Los modelos internos se validarán antes de cruzar una fase. Los nombres de campos
del histórico se mantienen compatibles con la especificación. Los campos ausentes
no se rellenan con valores inventados.

### 3.1. Contratos principales

- `TagSeleccionado`: `tag`, `terminos_matching`.
- `Noticia`: campos originales disponibles, `indice_original` y referencia.
- `Coincidencia`: `tag`, `termino`, `referencia_noticia`.
- `NoticiaCandidata`: noticia y todas sus coincidencias.
- `ResultadoMatching`: candidatas, coincidencias, conteo por tag, total único y
  diagnósticos.
- `SeleccionConfirmada`: tags, noticias incluidas, coincidencias, diagnósticos,
  fecha y snapshot inmutable.
- `AnalisisIndividual`: referencia original, hechos, actores, fechas, lugares,
  cifras, declaraciones, fuentes, opiniones, incertidumbres, contradicciones y
  afirmaciones.
- `Evidencia` y `RevisionHumana`: afirmación, fuentes, pasajes, estado
  `verificada`, `no_verificada`, `rechazada` o `contradictoria`, observaciones y
  confirmación humana explícita.
- `AnalisisConsolidado`: campos históricos comunes, trazabilidad, estadísticas
  verificables, referencias, incertidumbres y diagnósticos.
- `ArticuloEditorial`: titular, subtítulo si procede, entradilla, cuerpo,
  contexto, atribuciones, referencias, afirmaciones trazables e incertidumbres.
- `RevisionCalidad`: `APPROVED` o `REQUIRES_REVISION`, hallazgos, severidad,
  referencias y cambios solicitados.
- `AprobacionEditorial`: aprobación humana explícita de una versión concreta del
  artículo que ya tiene `RevisionCalidad.decision == APPROVED`.
- `BorradorX`: texto, versión, conteo, restricciones, referencias y versión del
  artículo de origen.
- `AprobacionX`: texto exacto, versión, cuenta, hash, fecha y aprobación humana.
- `ResultadoPublicacion`: estado `publicado`, `error` o `indeterminado`, respuesta
  real e identificador solo si X lo devuelve.
- `EstadoFlujoEditorial`: estado y artefactos de la ejecución, con transiciones
  controladas.

La semántica de evidencias es: `verificada` permite presentar la afirmación como
hecho respaldado; `no_verificada` solo como incertidumbre o atribución;
`rechazada` no puede presentarse como hecho y puede conservarse como decisión
editorial; `contradictoria` conserva las versiones y sus fuentes sin escoger una
automáticamente.

**RF cubiertos:** RF-4.3–RF-4.5, RF-5.4–RF-5.6, RF-6.1–RF-6.5, RF-7.1–RF-7.5,
RF-8.1–RF-8.6, RF-9.1–RF-9.12, RF-10.1–RF-10.8, RF-11.1–RF-14.7.

### 3.2. Reglas de representación

- `null` significa no disponible o no evaluado, acompañado de diagnóstico.
- `[]` y `{}` significan colección comprobada como vacía.
- `0` solo significa cero medido realmente.
- `modelo_usado` es `null` si el proveedor no identifica el modelo.
- `sesgo_detectado` y métricas de sentimiento/sensacionalismo son `null` si no
  existe un método definido y ejecutado.
- `metadata.version` es `1`; `metadata.guardado_en` se asigna al persistir.
- `fecha_analisis` usa la fecha/hora real en ISO 8601, sin inventar zona horaria.
- `total_articulos`, `noticias_analizadas` y la estadística equivalente cuentan
  solo noticias incluidas, confirmadas y analizadas.
- El histórico no almacena artículos, revisiones, borradores X ni estados
  intermedios.

**RF cubiertos:** RF-8.2–RF-8.5, RF-9.1–RF-9.12, RF-10.7–RF-10.8.

### 3.3. Ejemplo de registro histórico válido

El siguiente ejemplo ilustra el contrato de un nuevo objeto dentro de
`data/analisis_historico.json`. Los textos son datos de ejemplo y no representan
hechos reales; en producción todos deberán proceder de las fuentes y decisiones
humanas de esa ejecución.

```json
{
  "tema": "Gobierno y presupuesto",
  "fecha_analisis": "2026-12-09T10:30:00",
  "total_articulos": 1,
  "resumen_objetivo": "El análisis recoge una afirmación atribuida a una fuente y conserva la incertidumbre pendiente.",
  "analisis_5w1h": {
    "que": "Afirmación descrita en la noticia.",
    "quien": "Actor mencionado en la noticia.",
    "cuando": null,
    "donde": null,
    "por_que": null,
    "como": null
  },
  "puntos_comunes": [],
  "divergencias": [],
  "cobertura_por_medio": {
    "Medio de ejemplo": {
      "referencias": [
        {"indice_original": 0, "id_original": "noticia-ejemplo", "url": "https://ejemplo.invalid/noticia"}
      ]
    }
  },
  "distribucion_articulos_por_medio": {"Medio de ejemplo": 1},
  "estadisticas": {
    "total_articulos_analizados": 1,
    "distribucion_por_medio": {"Medio de ejemplo": 1}
  },
  "lista_medios": ["Medio de ejemplo"],
  "medios_unicos": 1,
  "modelo_usado": null,
  "metodo": "Análisis individual, revisión humana y consolidación estructurada.",
  "metadata": {
    "version": 1,
    "guardado_en": "2026-12-09T10:30:02"
  },
  "noticias_analizadas": 1,
  "sesgo_detectado": null,
  "tags_seleccionados": [
    {"tag": "Gobierno", "terminos_matching": ["Gobierno"]}
  ],
  "articulos_analizados": [
    {
      "indice_original": 0,
      "id": "noticia-ejemplo",
      "newspaper": "Medio de ejemplo",
      "title": "Titular de ejemplo",
      "url": "https://ejemplo.invalid/noticia",
      "body": "Texto original de ejemplo.",
      "coincidencias": [
        {
          "tag": "Gobierno",
          "termino": "Gobierno",
          "referencia_noticia": {
            "indice_original": 0,
            "id_original": "noticia-ejemplo",
            "url": "https://ejemplo.invalid/noticia"
          }
        }
      ]
    }
  ],
  "analisis_individuales": [
    {
      "indice_original": 0,
      "referencia_original": {
        "indice_original": 0,
        "id_original": "noticia-ejemplo",
        "url": "https://ejemplo.invalid/noticia"
      },
      "resumen": "Resumen basado únicamente en el texto original.",
      "afirmaciones": [
        {
          "claim_id": "claim-1",
          "texto": "Afirmación atribuida a la fuente.",
          "pasaje_apoyo": "Pasaje original de apoyo.",
          "tipo": "atribuida",
          "estado_humano": "verificada"
        }
      ],
      "incertidumbres": ["No consta una fecha en la noticia."]
    }
  ],
  "evidencias_validadas": [
    {
      "claim_id": "claim-1",
      "referencias_articulos": [
        {"indice_original": 0, "id_original": "noticia-ejemplo"}
      ],
      "estado": "verificada",
      "observaciones": "Confirmada por revisión humana.",
      "revisado_en": "2026-12-09T10:29:00"
    }
  ],
  "diagnosticos": [
    {
      "codigo": "MODELO_NO_IDENTIFICADO",
      "mensaje": "El proveedor no identificó el modelo utilizado.",
      "fase": "consolidacion"
    }
  ]
}
```

El ejemplo no autoriza a usar los dominios, ids o textos de ejemplo. Un registro
nuevo solo se guarda después de validar sus valores reales y su trazabilidad.

**RF cubiertos:** RF-8.1–RF-10.8.

## 4. Flujo y estados

El orquestador mantendrá, como mínimo, estos estados:

```text
seleccion_pendiente
seleccion_confirmada
analisis_en_proceso
analisis_completado
redaccion_en_proceso
articulo_borrador
articulo_aprobado_humano
borrador_x
aprobacion_x_pendiente
x_aprobado
publicando
publicado
error
```

Las transiciones serán explícitas:

- no hay análisis sin selección confirmada;
- no hay consolidación sin todos los análisis individuales válidos;
- no hay redacción sin consolidación válida;
- no existe validación humana por evidencia; la confirmación humana final revisa
  análisis consolidado y artículo;
- no hay borrador X sin artículo aprobado por calidad y editorialmente aprobado;
- no hay publicación sin aprobación humana del texto exacto;
- una edición invalida la aprobación X;
- un resultado ambiguo conduce a `error`/`indeterminado`, nunca a `publicado`.

**RF cubiertos:** RF-5.5–RF-5.6, RF-6.1, RF-7.3, RF-8.1, RF-10.7,
RF-11.1–RF-14.7.

## 5. Decisiones técnicas justificadas

### D-01. Matching literal, case-insensitive y solo en `body`

**Decisión:** usar substring literal sobre el `body` completo, ignorando solo
mayúsculas/minúsculas; AND entre tags; conservar cada relación tag-término-noticia.

**Justificación:** es determinista, auditable y coincide exactamente con la
especificación. Impide que un título, `article.tags` u otro metadato altere la
selección.

**Alternativa descartada:** embeddings, sinónimos, stemming, lematización,
fuzzy matching o buscar en título/tags. Añadiría resultados no reproducibles,
rompería la trazabilidad y está expresamente fuera de alcance.

**RF:** RF-2.6, RF-3.1–RF-3.9, RF-4.1–RF-4.5.

### D-02. Identidad por posición original en la fuente

**Decisión:** usar `indice_original` como referencia interna de la ejecución y
conservar `id`, `hash` y `url` solo como datos originales cuando existan.

**Justificación:** permite distinguir registros diferentes aunque compartan id,
hash, URL o contenido y permite congelar una selección sin inventar identidad.

**Alternativa descartada:** deduplicar globalmente por id, hash, URL, título o
similitud. Podría eliminar noticias legítimamente distintas y no está autorizado
por la especificación.

**RF:** RF-1.5, RF-4.2–RF-4.4, RF-5.4–RF-5.6, RF-6.2, RF-9.6.

### D-03. Snapshot inmutable al confirmar

**Decisión:** copiar tags, noticias originales disponibles, coincidencias y
diagnósticos en `SeleccionConfirmada`.

**Justificación:** evita que una descarga posterior cambie una ejecución ya
revisada y conserva la trazabilidad de la decisión humana.

**Alternativa descartada:** volver a consultar las URLs en cada fase. Haría el
flujo mutable y podría analizar noticias distintas de las aprobadas.

**RF:** RF-5.1–RF-5.6, RF-6.1–RF-6.2, RF-8.1, RF-9.6.

### D-04. Proveedor de IA mediante contrato inyectable

**Decisión:** agentes contra una abstracción de proveedor con salida estructurada
validada; transporte y proveedor falso inyectables en tests.

**Justificación:** mantiene intercambiabilidad, permite diagnosticar respuestas
incompletas y no confunde herramientas de desarrollo con inferencia de producción.

**Alternativa descartada:** llamar directamente a Groq, OpenCode, Codex o un SDK
desde cada agente. Acoplaría el dominio a un proveedor, dificultaría las pruebas
y podría exponer secretos.

**RF:** RF-6.3–RF-6.5, RF-8.1–RF-8.5, RF-11.1–RF-12.5, RF-13.1–RF-13.2.

### D-05. Revisión de evidencias exclusivamente humana

**Decisión:** el sistema presenta afirmaciones, pasajes y fuentes; solo la acción
explícita del usuario fija el estado de cada evidencia y desbloquea la siguiente
fase.

**Justificación:** la especificación prohíbe convertir publicación en verificación
automática y exige conservar contradicciones.

**Alternativa descartada:** que un agente marque evidencias como verificadas o
que la concordancia entre medios se considere validación. No satisface el control
humano y puede producir hechos falsamente confirmados.

**RF:** RF-7.1–RF-7.5, RF-8.1, RF-11.4–RF-11.5.

### D-06. Histórico JSON append-only con escritura atómica

**Decisión:** `data/analisis_historico.json` tiene raíz array; se valida el
histórico existente y el nuevo objeto, se escribe un temporal en el mismo
directorio y se sustituye atómicamente cuando sea posible.

**Justificación:** conserva compatibilidad con el formato existente, campos
desconocidos y registros anteriores, y evita truncados.

**Alternativa descartada:** SQLite, reescritura destructiva, migración automática
de registros antiguos o usar el histórico para borradores. La constitución exige
persistencia protegida y la especificación limita este fichero al análisis
consolidado.

**RF:** RF-8.1–RF-8.5, RF-9.1–RF-9.12, RF-10.1–RF-10.8.

### D-07. Calidad independiente con límite explícito

**Decisión:** Quality Reviewer recibe el artículo y el material fuente, devuelve
`APPROVED` o `REQUIRES_REVISION`, y los ciclos completos
`News Editor → Quality Reviewer` tienen un máximo configurable. Con
`max_iteraciones = 0` no se ejecuta ningún ciclo.

**Justificación:** evita autoaprobación, hace visible el respaldo factual y evita
ciclos infinitos.

**Alternativa descartada:** aprobar por una puntuación automática, por formato
válido o repetir indefinidamente. Ninguna demuestra respaldo y la última viola el
límite requerido.

**RF:** RF-11.1–RF-12.5.

### D-08. Aprobación editorial separada

**Decisión:** después de `APPROVED`, el usuario debe aprobar explícitamente la
versión concreta del artículo antes de generar el borrador para X. La aprobación
de X es una segunda decisión, sobre el texto exacto.

**Justificación:** separa la validación técnica de calidad de la responsabilidad
editorial humana y evita inferir una aprobación no expresada.

**Alternativa descartada:** permitir que `APPROVED` genere directamente el
borrador X. La especificación establece que Quality Reviewer no sustituye la
aprobación editorial humana.

**RF:** RF-11.1–RF-13.3.

### D-09. Aprobaciones versionadas y publicador determinista

**Decisión:** asociar aprobación X a texto exacto, versión, cuenta y un hash
canónico de `texto_exacto + version + cuenta_destino`; validar integridad,
permisos, restricciones y duplicados antes de enviar el texto sin transformarlo.
La prevención de duplicados es en memoria durante la sesión. Un resultado
incierto requiere comprobación humana y no activa reintentos automáticos.

**Justificación:** separa la decisión humana de la ejecución técnica y evita
publicar una edición distinta o declarar éxito ante una respuesta ambigua.

**Alternativa descartada:** publicar el último borrador, inferir aprobación por
Quality Reviewer, truncar automáticamente, reintentar ante timeout o permitir que
un agente publique. Todas podrían publicar contenido no aprobado o duplicado.

**RF:** RF-13.1–RF-13.5, RF-14.1–RF-14.7.

## 6. Persistencia y seguridad

- La configuración obtiene URLs y límites de un mecanismo de configuración; nunca
  se escriben claves en código, prompts ni logs.
- El adaptador X es el único componente que maneja credenciales y devuelve
  resultados sanitizados.
- Un fallo de fuente no genera resultados parciales.
- Un histórico corrupto o un fallo de escritura no sobrescribe el original.
- El histórico solo recibe un objeto después de completar y validar consolidación y
  revisión humana.
- No se persistirán estados intermedios en una base nueva.
- El estado intermedio vivirá solo en `st.session_state`; cerrar o reiniciar
  Streamlit pierde la ejecución incompleta en este MVP.
- Cada ejecución humana completada añade un nuevo registro histórico; no se
  deduplican ejecuciones distintas.
- En respuestas de X se conservará la respuesta real necesaria para auditar, sin
  tokens ni secretos.

**RF cubiertos:** RF-1.3, RF-8.3–RF-8.5, RF-9.6–RF-9.12, RF-10.1–RF-10.8,
RF-14.2–RF-14.7.

## 7. Estrategia de tests

Todos los tests serán deterministas, locales y ejecutables sin red, proveedor
real, API de X ni credenciales reales. Se usarán fixtures JSON, transporte falso,
proveedor falso, publicador falso, reloj controlado y directorios temporales.

### 7.1. Tests unitarios por módulo

1. **Fuentes:** raíz incorrecta, JSON inválido, HTTP no satisfactorio, timeout,
   diccionario vacío, estructura inválida, noticia no objeto, `body` ausente,
   nulo, no textual o vacío, y campos opcionales ausentes.
   **RF:** RF-1.1–RF-1.5.
2. **Diccionario y matching:** uno/varios tags, AND, intersección, case-insensitive sin
   plegar tildes, substring literal, solo `body`, exclusión de todos los
   metadatos, términos válidos, tag sin términos y todas las coincidencias.
   **RF:** RF-2.1–RF-4.5.
3. **Revisión:** incluir/excluir, imposibilidad de añadir no candidatas,
   confirmación no vacía, razones de inclusión y snapshot frente a mutaciones.
   **RF:** RF-5.1–RF-5.6.
4. **Article Analyst:** una llamada por noticia, aislamiento de contextos,
   referencias originales, información desconocida, ausencia de invención y
   fallo parcial bloqueante.
   **RF:** RF-6.1–RF-6.5.
5. **Evidence Check:** cuatro estados de evidencia, observaciones, contradicciones,
   confirmación humana obligatoria y bloqueo previo a consolidación.
   **RF:** RF-7.1–RF-7.5.
6. **Consolidación:** una salida única, 5W1H, divergencias, referencias,
   estadísticas reales, `null` con diagnóstico y ausencia de scores inventados.
   **RF:** RF-8.1–RF-8.6.
7. **Persistencia:** creación de `[]`, append de un objeto, preservación exacta de
   registros y campos desconocidos, raíz inválida, corrupción, error de escritura,
   validación previa, temporal y sustitución atómica.
   **RF:** RF-9.1–RF-10.8.
8. **News Editor y Quality Reviewer:** artículo completo, atribuciones, claims no
   verificadas, contradicciones, decisión estructurada, vuelta al editor y límite
   de iteraciones.
   **RF:** RF-11.1–RF-12.5.
9. **X:** fidelidad del borrador, longitud inyectada, aprobación exacta,
   invalidación al editar, cuenta/permisos, texto byte a byte, duplicados,
   respuestas ambiguas y ausencia de secretos.
   **RF:** RF-13.1–RF-14.7.

### 7.2. Tests de flujo e interfaz

- Test de transiciones que intenta saltar cada gate obligatorio.
- Test de integración con el flujo completo:
  `fuentes → tags → matching → revisión → snapshot → análisis individuales →
  evidencia humana → consolidación → histórico → News Editor → Quality Reviewer
  → aprobación editorial humana → X → aprobación exacta → publicación simulada`.
- Test de Streamlit centrado en estado de sesión y renderizado: no se probará la
  lógica duplicándola en la interfaz.
- Test de que no existe entrada libre de keywords ni requisito de título/tema para
  hacer matching.
- Test de que Quality Reviewer aprobado no equivale a aprobación humana.

**RF cubiertos:** RF-1–RF-14; especialmente RF-5.5, RF-7.3, RF-10.7,
RF-12.4–RF-12.5, RF-13.3–RF-14.7.

### 7.3. Matriz de cobertura

| Grupo de RF | Componentes | Evidencia de test |
|---|---|---|
| RF-1 | `fuentes`, configuración, interfaz | fixtures de carga y errores globales/individuales |
| RF-2 | `diccionario_tags`, `matching`, interfaz | tags reales del diccionario, sin keywords libres |
| RF-3 | `matching` | casos body-only, literal, AND, tildes y metadatos |
| RF-4 | `matching`, modelos, interfaz | unión, no duplicación visual y trazabilidad completa |
| RF-5 | `revision_noticias`, flujo, interfaz | inclusión/exclusión, rechazo de no candidatas y snapshot |
| RF-6 | Article Analyst, proveedor falso | aislamiento y referencia por noticia |
| RF-7 | revisión humana, flujo, interfaz | estados, observaciones y gate explícito |
| RF-8 | consolidación, modelos | evidencia filtrada, divergencias y métricas verificables |
| RF-9 | modelos, persistencia | compatibilidad, campos, fechas y trazabilidad |
| RF-10 | persistencia | append-only, atomicidad, corrupción y no destrucción |
| RF-11 | News Editor, modelos | artículo completo y referencias |
| RF-12 | Quality Reviewer, flujo | hallazgos, decisión y límite |
| RF-13 | Social Media Editor, interfaz | fidelidad, longitud y aprobación exacta |
| RF-14 | X Publisher, publicador falso | preflight, exactitud, duplicados, errores y secretos |

Un cambio funcional no se considerará terminado si no añade o actualiza el test
determinista correspondiente y su entrada en esta matriz.

## 8. Criterios de finalización

El plan se considera ejecutado cuando:

- cada RF-1.1 a RF-14.7 tiene módulo responsable y test;
- la selección se hace solo con tags del diccionario y matching exclusivo en
  `body`;
- la selección confirmada es inmutable y trazable;
- la revisión humana bloquea el avance cuando corresponde;
- el histórico se añade sin perder registros;
- el artículo y la publicación conservan trazabilidad y aprobación;
- Quality Reviewer tiene límite;
- X recibe exactamente el texto aprobado, o se informa `error`/`indeterminado`;
- todos los tests pasan sin red, IA real, X real ni secretos;
- no se han añadido funciones fuera del alcance.

**RF cubiertos:** RF-1–RF-14.  
**Constitución cubierta:** los criterios verifican las cinco reglas operativas de
la constitución: documentación, separación, tests, persistencia protegida y
español.
