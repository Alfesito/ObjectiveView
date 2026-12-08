# Architecture — El Panorama

## 1. Resumen

El Panorama es una aplicación local de inteligencia periodística. Cada 60 minutos consulta las fuentes configuradas, incorpora artículos nuevos, agrupa aquellos que tratan el mismo acontecimiento, analiza su contenido, contrasta afirmaciones entre fuentes y genera un resumen objetivo. Después prepara borradores adaptados a redes sociales.

El modo de operación es **supervisado**: el análisis puede ejecutarse sin intervención, pero el resumen y cada publicación deben ser revisados y aprobados por una persona antes de difundirse.

La prioridad funcional del MVP es el **resumen objetivo de actualidad**. El análisis de sesgos editoriales sirve como control auxiliar de lenguaje y encuadre; no se pretende establecer una clasificación universal de la objetividad de los periódicos.

## 2. Objetivos y fuera de alcance

### Objetivos

- Aprovechar la aplicación Streamlit y el feed JSON existentes.
- Detectar novedades sin reprocesar innecesariamente el histórico.
- Agrupar artículos por acontecimiento, no solo por tags.
- Conservar trazabilidad desde el resumen hasta los artículos originales.
- Diferenciar hechos compartidos, afirmaciones de fuente única, discrepancias e información no verificada.
- Ejecutar un pipeline persistente y recuperable cada 60 minutos.
- Preparar borradores para X e Instagram.
- Exigir aprobación humana antes de cualquier publicación.
- Permitir cambiar de proveedor/modelo sin reescribir agentes ni workflows.

### Fuera del MVP

- Publicación completamente autónoma sin aprobación.
- Clasificación global de periódicos como objetivos o sesgados.
- Rastreo ilimitado de toda la web o scraping de fuentes no configuradas.
- Despliegue distribuido, Kubernetes, Kafka o microservicios.
- Entrenamiento o fine-tuning de modelos propios.
- Análisis multimedia avanzado de audio y vídeo.

## 3. Decisiones de arquitectura

| Área | Decisión inicial |
|---|---|
| Lenguaje | Python |
| Interfaz | Streamlit, conservando la aplicación actual |
| Orquestación | LangGraph |
| Scheduler | Un proceso local con intervalo de 60 minutos y protección contra solapamientos |
| Worker | Proceso separado de Streamlit |
| Persistencia de negocio | SQLite |
| Checkpoints de workflow | Persistencia compatible con LangGraph; SQLite en el MVP |
| Validación de datos | Pydantic |
| Modelos | Adaptadores intercambiables para API y proveedores locales |
| Skills | Markdown en `.agents/skills/` |
| MCP | SDK oficial de Python, servidor local controlado |
| Pruebas | pytest y dataset editorial de referencia |

### OpenCode

OpenCode se utiliza como entorno de desarrollo y experimentación: ayuda a implementar, probar y revisar agentes, prompts y skills. No es el orquestador de producción. No se debe asumir que un modelo gratuito de OpenCode Console se puede invocar directamente desde un proceso Python como una API general.

### Uso de modelos gratuitos

El diseño permite usar modelos locales (por ejemplo, mediante Ollama) o niveles gratuitos de proveedores externos cuando sus condiciones lo permitan. La disponibilidad, cuotas, privacidad y condiciones de uso deben verificarse al configurar cada proveedor. El sistema no puede depender de que una oferta gratuita concreta permanezca disponible.

## 4. Vista de componentes

```text
┌──────────────────────────────────────────────────────────┐
│                    Streamlit UI                           │
│ Noticias · Resúmenes · Aprobaciones · Publicaciones       │
└──────────────────────────┬───────────────────────────────┘
                           │ lee/escribe servicios
┌──────────────────────────▼───────────────────────────────┐
│                  Application Services                     │
│ News · Analysis · Approval · Publication · Configuration  │
└───────────────┬──────────────────────────┬───────────────┘
                │                          │
       ┌────────▼────────┐        ┌────────▼────────┐
       │ Scheduler       │        │ Worker         │
       │ cada 60 minutos │───────▶│ LangGraph      │
       └─────────────────┘        └────────┬────────┘
                                          │
                         ┌────────────────▼───────────────┐
                         │ Runtime agents and Python nodes│
                         │ Scout · Classifier · Analyst   │
                         │ Evidence · Editor · Reviewer   │
                         │ Social Media Editor             │
                         └────────────────┬───────────────┘
                                          │
                     ┌────────────────────▼──────────────────┐
                     │ Repositories / SQLite / Checkpointer   │
                     └───────────────────────────────────────┘

                   Approval humana en Streamlit
                               │
                     ┌─────────▼─────────┐
                     │ MCP Social Server │
                     └─────────┬─────────┘
                               │
                   ┌───────────┴────────────┐
                   │                        │
                 X API                Instagram API
```

Streamlit no ejecuta trabajos largos dentro del ciclo de renderizado de la interfaz. El worker procesa las ejecuciones en segundo plano y la UI consulta su estado.

## 5. Flujo de datos

1. **Ingesta:** leer el feed JSON y los diccionarios de tags ya utilizados por el proyecto. Añadir conectores nuevos solo cuando se implementen y configuren explícitamente.
2. **Normalización:** normalizar URL, medio, fechas, idioma y cuerpo; conservar el dato original cuando sea necesario para auditoría.
3. **Deduplicación:** detectar el mismo artículo mediante URL canónica, identificadores de origen y huellas de contenido. No confundir artículo duplicado con artículos distintos sobre el mismo acontecimiento.
4. **Agrupación:** formar clusters por acontecimiento usando metadatos, tags, similitud y, para casos ambiguos, un modelo.
5. **Análisis individual:** extraer hechos, afirmaciones, declaraciones, entidades, fechas, cifras, fuentes y fragmentos de evidencia.
6. **Contraste:** comparar las afirmaciones entre los artículos del cluster; registrar qué coincide y qué diverge.
7. **Síntesis:** producir el resumen objetivo con referencias.
8. **Control de calidad:** validar esquema, cifras, fechas, referencias, lenguaje y límites de la evidencia.
9. **Borradores sociales:** generar una variante para cada plataforma habilitada.
10. **Aprobación:** presentar resumen y borradores en Streamlit. La aprobación del resumen no aprueba automáticamente los borradores.
11. **Publicación:** invocar la herramienta MCP solo después de comprobar una aprobación válida.
12. **Registro:** guardar IDs de plataforma, hora, estado, respuesta y errores.

### Alcance de la verificación

El Evidence Checker contrasta las afirmaciones dentro del corpus de artículos disponible. Esto no equivale a una verificación independiente contra documentos primarios, registros oficiales o fuentes externas. El producto debe etiquetar las conclusiones de acuerdo con su evidencia real.

## 6. Agentes de runtime

Los agentes son nodos especializados dentro de un workflow controlado por LangGraph. No se crean agentes con libertad para iniciar procesos arbitrarios ni para publicar directamente.

### 6.1 News Scout

**Objetivo:** detectar artículos nuevos en las fuentes configuradas.

**Entradas:** configuración de fuentes, cursor de última ingesta, fecha de ejecución.

**Responsabilidades:**
- Leer feed JSON y conectores configurados.
- Validar estructura mínima y normalizar metadatos.
- Identificar novedades y duplicados.
- Persistir artículos nuevos.
- Informar de errores por fuente sin invalidar el resto de la ejecución.

**Implementación:** principalmente Python determinista; no necesita LLM para la ingesta.

**Salida:** IDs de artículos nuevos, IDs de duplicados y errores.

### 6.2 Topic Classifier

**Objetivo:** agrupar artículos que describen el mismo acontecimiento.

**Entradas:** metadatos de artículos nuevos y clusters recientes.

**Responsabilidades:**
- Proponer grupos temáticos.
- Evitar mezclar acontecimientos similares pero distintos.
- Reutilizar un cluster existente si el artículo es una actualización del mismo evento.
- Crear un cluster nuevo cuando sea necesario.
- Guardar justificación y confianza de agrupación.

**Implementación:** tags, reglas y embeddings primero; LLM para ambigüedades.

### 6.3 Article Analyst

**Objetivo:** analizar cada artículo individualmente.

**Entradas:** artículo completo o segmentos trazables, metadatos y skill `news-extraction`.

**Responsabilidades:**
- Resumir el contenido del artículo.
- Extraer afirmaciones y hechos reportados.
- Identificar personas, organizaciones y lugares.
- Extraer fechas, cifras y declaraciones.
- Identificar las fuentes que cita el artículo.
- Separar hechos reportados, declaraciones atribuidas, opiniones e hipótesis.
- Conservar evidencia textual y localización cuando sea posible.

**Restricción:** no analizar un medio en abstracto ni inferir su línea editorial a partir de un solo artículo.

### 6.4 Evidence Checker

**Objetivo:** contrastar afirmaciones de los artículos del cluster.

**Responsabilidades:**
- Normalizar afirmaciones equivalentes.
- Detectar acuerdos y discrepancias.
- Comparar cifras, fechas, actores y cronología.
- Identificar afirmaciones de fuente única.
- Señalar cuando varias publicaciones parecen depender de una misma fuente original.
- Explicar qué no se puede concluir con el corpus disponible.

**Estados de evidencia:**

- `corroborated`: respaldada por artículos múltiples y suficientemente diferenciados dentro del corpus.
- `single_source`: aparece respaldada por un único artículo o una única cadena de fuente identificable.
- `disputed`: existen versiones incompatibles o discrepancias materiales.
- `unverified`: el corpus no proporciona respaldo suficiente.

No utilizar `corroborated` como sinónimo de verificación absoluta.

### 6.5 News Editor

**Objetivo:** redactar un resumen objetivo y comprensible.

**Entradas:** análisis individuales, mapa de evidencias, metadatos del cluster y skills editoriales.

**Responsabilidades:**
- Elegir un titular informativo.
- Redactar un resumen conciso en español de España.
- Presentar los hechos principales y el contexto disponible.
- Separar acuerdos, afirmaciones atribuidas y discrepancias.
- Incluir preguntas pendientes cuando sean relevantes.
- Adjuntar referencias de origen a afirmaciones importantes.

**Restricción:** no añadir hechos que no existan en los análisis y evidencias de entrada.

### 6.6 Quality Reviewer

**Objetivo:** revisar el resultado antes de mostrarlo como listo para aprobación.

**Comprobaciones:**
- Referencias existentes y correctamente asociadas.
- Cifras, fechas, nombres y lugares respaldados.
- Afirmaciones sin evidencia identificadas.
- Diferencias materiales no ocultadas.
- Separación entre hechos y declaraciones.
- Ausencia de tono sensacionalista o conclusiones no justificadas.
- Estructura Pydantic válida.

**Salida:** resultado `pass`, `needs_revision` o `manual_review`, con incidencias concretas.

El score de calidad, si se utiliza, es una señal de control y no una garantía de veracidad.

### 6.7 Social Media Editor

**Objetivo:** producir borradores adaptados a las plataformas habilitadas.

**Responsabilidades:**
- Preparar texto breve para X.
- Preparar descripción y guion de carrusel para Instagram.
- Mantener el significado y las cautelas del resumen aprobado.
- Incluir enlaces o referencias cuando el formato lo permita.
- No añadir cifras, interpretaciones ni hechos nuevos.
- Crear borradores, nunca publicarlos.

## 7. Workflow LangGraph

### Grafo lógico

```mermaid
flowchart TD
    A[Inicio programado] --> B[Ingesta de fuentes]
    B --> C[Normalizar y deduplicar]
    C --> D{¿Hay artículos nuevos?}
    D -->|No| Z[Finalizar]
    D -->|Sí| E[Agrupar por acontecimiento]
    E --> F[Analizar artículos]
    F --> G[Contrastar evidencias]
    G --> H[Redactar resumen]
    H --> I[Revisión de calidad]
    I --> J{¿Resultado válido?}
    J -->|No| K[Corregir o revisión manual]
    K --> L{¿Reintentos disponibles?}
    L -->|Sí| I
    L -->|No| M[Guardar con incidencias]
    J -->|Sí| N[Crear borradores sociales]
    N --> O[Guardar borradores]
    O --> P{{Aprobación humana}}
    P -->|Rechazar| Q[Registrar rechazo]
    P -->|Editar| R[Invalidar aprobación anterior]
    R --> P
    P -->|Aprobar| S[Comprobar hash y permisos]
    S --> T[Publicar mediante MCP]
    T --> U[Guardar resultado remoto]
    M --> Z
    Q --> Z
    U --> Z
```

### Ejecución por cluster

La búsqueda horaria puede descubrir varios acontecimientos. Cada cluster debe tener un identificador de workflow propio para que una aprobación, rechazo o error no bloquee los demás.

### Estado compartido

El estado de LangGraph debe contener identificadores y resultados compactos, no copias innecesarias de todos los artículos completos.

Campos previstos:

- `run_id`
- `cluster_id`
- `article_ids`
- `article_analysis_ids`
- `evidence_map_id`
- `summary_id`
- `quality_report_id`
- `social_draft_ids`
- `approval_status`
- `publication_results`
- `errors`

Los resultados detallados se recuperan desde repositorios SQLite.

### Checkpoint y aprobación

- Guardar checkpoints persistentes.
- Interrumpir el workflow antes de la publicación para esperar aprobación.
- Reanudar con el mismo identificador de ejecución.
- Validar en el servicio de aprobación que la decisión corresponde al resumen o borrador concreto.
- Una edición posterior debe generar una nueva versión y requerir otra aprobación.

## 8. Scheduler y worker

- Frecuencia objetivo: cada 60 minutos.
- Un único scheduler debe coordinar los ciclos.
- Antes de iniciar una nueva ejecución, comprobar si existe una ejecución activa.
- Registrar hora prevista, hora real, resultado y duración.
- Aplicar timeout a cada fuente.
- No iniciar una segunda ejecución completa si la anterior sigue activa; registrar el ciclo omitido o pendiente según política.
- Los reintentos deben ser acotados y con backoff.
- El worker debe poder ejecutarse aunque Streamlit esté cerrado.
- La disponibilidad depende de que el ordenador esté encendido, conectado y con el worker activo.

## 9. Proveedores de modelos

Definir una interfaz común, independiente de cada proveedor. Como mínimo debe soportar:

- generación de texto;
- salida estructurada validable;
- timeout;
- reintentos;
- metadatos de modelo y proveedor;
- consumo de tokens o estimación de uso cuando esté disponible;
- errores normalizados.

Clases conceptuales:

- `BaseModelProvider`
- `OpenAIProvider`
- `GeminiProvider`
- `GroqProvider`
- `OllamaProvider`

La lista es extensible y la configuración debe permitir elegir un modelo por tarea.

OpenCode se mantiene como herramienta de desarrollo. No crear un adaptador de runtime basado en la CLI de OpenCode como camino principal de producción.

### Enrutamiento sugerido

| Tarea | Criterio de selección |
|---|---|
| Clasificación | Modelo pequeño/rápido o reglas |
| Extracción | Buen seguimiento de esquemas y precisión |
| Comparación de evidencias | Mayor capacidad de razonamiento |
| Resumen | Buena calidad de síntesis en español |
| Revisión | Modelo o evaluación independiente, más validaciones Python |
| Redes sociales | Modelo económico con controles de fidelidad |

La oferta gratuita, las cuotas y las políticas de datos son variables de configuración que deben verificarse. No fijar un proveedor gratuito como requisito arquitectónico.

## 10. Skills

Directorio común: `.agents/skills/`.

Cada skill contiene `SKILL.md` y puede incluir referencias adicionales.

| Skill | Agentes consumidores | Función |
|---|---|---|
| `news-extraction` | Article Analyst | Extraer hechos, entidades, cifras y declaraciones |
| `evidence-verification` | Evidence Checker | Contrastar afirmaciones y clasificar evidencia |
| `objective-summary` | News Editor | Construir resúmenes sin añadir información |
| `editorial-style-es` | News Editor, Social Media Editor | Estilo natural en español de España |
| `bias-indicators` | Article Analyst, Quality Reviewer | Detectar indicadores textuales y de encuadre observables |
| `quality-review` | Quality Reviewer | Lista de control previa a aprobación |
| `social-x` | Social Media Editor | Adaptación a X |
| `social-instagram` | Social Media Editor | Adaptación a Instagram |

Las skills son instrucciones. No conceden permisos ni sustituyen validaciones de código. Python debe cargarlas mediante un `SkillLoader` con lista permitida y registrar su versión/hash.

## 11. Contratos de datos

Los contratos iniciales se implementarán con Pydantic. Modelos conceptuales:

### Article

- `id`
- `source_id`
- `newspaper`
- `url`
- `canonical_url`
- `title`
- `subtitle`
- `published_at`
- `ingested_at`
- `body`
- `tags`
- `content_hash`

### ArticleAnalysis

- `article_id`
- `summary`
- `claims[]`
- `entities[]`
- `dates[]`
- `figures[]`
- `statements[]`
- `cited_sources[]`
- `evidence_spans[]`
- `uncertainties[]`
- `provider_metadata`
- `skill_versions`

### Evidence

- `id`
- `cluster_id`
- `claim`
- `status`
- `supporting_article_ids[]`
- `contradicting_article_ids[]`
- `evidence_spans[]`
- `source_dependencies[]`
- `limitations`

### Summary

- `id`
- `cluster_id`
- `headline`
- `body`
- `key_facts[]`
- `discrepancies[]`
- `unverified_information[]`
- `article_references[]`
- `quality_status`
- `version`

### SocialDraft

- `id`
- `summary_id`
- `platform`
- `account_id`
- `text`
- `media_assets[]`
- `content_hash`
- `status`
- `version`

### Approval

- `id`
- `draft_id` o `summary_id`
- `content_hash`
- `destination_account_id`
- `decision`
- `approved_by`
- `approved_at`

### Publication

- `id`
- `draft_id`
- `platform`
- `account_id`
- `remote_post_id`
- `status`
- `published_at`
- `idempotency_key`
- `safe_error`

## 12. Persistencia SQLite

Tablas iniciales:

- `sources`
- `articles`
- `topics`
- `clusters`
- `cluster_articles`
- `article_analyses`
- `evidence`
- `summaries`
- `quality_reports`
- `social_drafts`
- `approvals`
- `publications`
- `pipeline_runs`
- `model_usage`
- `skill_versions`

Guardar el histórico actual JSON mediante una migración controlada. Mantener exportación JSON para portabilidad y depuración.

Separar el almacenamiento de negocio del checkpointer de LangGraph, aunque ambos usen SQLite inicialmente. No utilizar el estado del grafo como única fuente de verdad de artículos o publicaciones.

## 13. MCP y publicación en redes

### Servidor

Un servidor MCP local `panorama-social-publisher` expondrá un conjunto pequeño y controlado de herramientas.

### Herramientas previstas

**Solo lectura:**
- `list_accounts`
- `get_account_info`
- `get_draft`
- `preview_post`
- `validate_post`
- `get_post_status`

**Escritura controlada:**
- `publish_approved_post`
- `schedule_approved_post`

No exponer una herramienta genérica que permita publicar cualquier texto arbitrario.

### Comprobaciones obligatorias en servidor

1. El borrador existe y pertenece a la cuenta indicada.
2. Existe aprobación humana registrada en SQLite.
3. El hash del contenido coincide con el aprobado.
4. Los medios adjuntos coinciden con los aprobados.
5. La cuenta y la plataforma están habilitadas.
6. La publicación no se ha realizado antes.
7. Se cumplen límites de longitud, formato y permisos.
8. La credencial se obtiene desde un almacén seguro y nunca se entrega al modelo.

### X

Usar la API oficial y verificar tarifas, permisos, OAuth y límites vigentes antes de implementar. Registrar el ID remoto devuelto y gestionar los timeouts sin duplicar operaciones.

### Instagram

Usar la API oficial de publicación y verificar los requisitos vigentes de cuenta profesional, permisos y formato. Los recursos multimedia deben estar disponibles según los requisitos de Meta; los archivos locales por sí solos no son una URL de publicación.

### Transporte MCP

- Local: `stdio` como opción inicial.
- Remoto: Streamable HTTP con autenticación y controles adicionales si en el futuro se despliega fuera del ordenador local.

## 14. Seguridad, privacidad y derechos

- Tratar todos los artículos y páginas web como contenido no confiable y susceptible de prompt injection.
- Aislar el contexto de la noticia de las instrucciones del sistema.
- No permitir shell, acceso libre al sistema de archivos ni red arbitraria desde los agentes.
- Guardar credenciales en variables de entorno para desarrollo y preferiblemente en un almacén de credenciales del sistema para uso local estable.
- No guardar secretos en SQLite ni en el repositorio.
- Redactar logs para excluir tokens, cabeceras de autenticación y datos sensibles.
- Evaluar las políticas de privacidad de proveedores de IA antes de enviar artículos o datos.
- Respetar términos de uso, copyright y restricciones de acceso de las fuentes. Publicar resúmenes originales, atribución y enlaces, no reproducciones extensas de artículos.

## 15. Observabilidad y gestión de errores

Registrar por ejecución:

- ID y hora del ciclo.
- Fuentes consultadas.
- Artículos descubiertos, nuevos y duplicados.
- Clusters creados y actualizados.
- Agentes/nodos ejecutados.
- Proveedor, modelo y versión de skill.
- Tokens/coste estimado cuando el proveedor lo proporcione.
- Duración y número de reintentos.
- Estado final y error normalizado.

Clasificar errores como transitorios, permanentes, validación, cuota, autenticación o intervención requerida.

Una caída de una fuente no debe descartar datos correctos de otras fuentes. Un fallo de publicación en una red no debe repetir las publicaciones que ya se realizaron correctamente en otras.

## 16. Pruebas y evaluación

### Pruebas unitarias

- Normalización de URL y fechas.
- Deduplicación exacta y aproximada.
- Agrupación y separación de acontecimientos.
- Validación Pydantic.
- Referencias a artículos.
- Cálculo de hashes de contenido.
- Validación de aprobaciones.
- Idempotencia de publicación.

### Pruebas de integración

- Feed de noticias de prueba.
- Proveedor LLM simulado.
- Checkpoint y reanudación.
- Pausa y aprobación.
- Adaptadores sociales simulados.
- Recuperación tras timeout.

### Evaluación editorial

Crear un conjunto versionado de noticias con resultados revisados por una persona. Evaluar:

- Fidelidad factual.
- Cobertura de hechos importantes.
- Precisión de atribución.
- Detección de contradicciones.
- Ausencia de afirmaciones inventadas.
- Neutralidad lingüística.
- Calidad y claridad del resumen.
- Coste y latencia por tema.

No seleccionar un modelo solo por fluidez o naturalidad de redacción.

## 17. Diseño de interfaz

Secciones previstas de Streamlit:

- **Panel:** estado del scheduler, worker, última ejecución y errores.
- **Noticias:** artículos ingeridos y filtros por medio, fecha y tag.
- **Temas:** clusters y artículos relacionados.
- **Resúmenes:** texto, hechos, evidencias, discrepancias y fuentes.
- **Aprobaciones:** revisión y edición del resumen y de cada borrador social.
- **Publicaciones:** estado, cuenta, ID remoto y fecha.
- **Configuración:** fuentes, intervalo, proveedores, modelos, límites y cuentas.
- **Histórico:** ejecuciones y versiones anteriores.

La aprobación del resumen y la aprobación de cada borrador/plataforma son acciones separadas.

## 18. Plan de implementación

### Fase 1 — Fundación

- Inspeccionar y conservar la aplicación actual.
- Definir modelos Pydantic y repositorios.
- Introducir SQLite y migrar el histórico JSON.
- Separar el proveedor Groq de la lógica de negocio.
- Corregir el truncamiento fijo de contenido y el relleno artificial de campos.
- Añadir pruebas unitarias.

### Fase 2 — Pipeline periodístico

- Ingesta incremental.
- Deduplicación y agrupación por acontecimiento.
- Análisis individual.
- Contraste de evidencias.
- Síntesis objetiva.
- Revisión de calidad.

### Fase 3 — Orquestación y supervisión

- LangGraph con checkpoints.
- Scheduler y worker separados.
- Aprobación humana en Streamlit.
- Reanudación y manejo de errores.

### Fase 4 — MCP y redes sociales

- Social Media Editor.
- Borradores y previsualización.
- Servidor MCP.
- Adaptador X.
- Adaptador Instagram.
- Validación de aprobación, hashes e idempotencia.

### Fase 5 — Evaluación y optimización

- Dataset de referencia.
- Comparación de modelos y proveedores.
- Métricas de coste y calidad.
- Mejoras de skills y prompts.

## 19. Criterios de aceptación del MVP

El MVP se considera funcional cuando:

- Ejecuta el ciclo de ingestión cada 60 minutos si el ordenador está activo.
- No inicia ciclos simultáneos.
- Detecta novedades y evita duplicados.
- Agrupa artículos por acontecimiento.
- Conserva contenido y metadatos de origen.
- Produce análisis por artículo con evidencia trazable.
- Distingue coincidencias, fuentes únicas, discrepancias y afirmaciones no verificadas.
- Genera un resumen natural sin añadir hechos.
- Permite revisar, editar, aprobar y rechazar desde Streamlit.
- No existe ninguna ruta de publicación sin aprobación válida.
- Registra el resultado remoto y evita duplicados al reanudar.
- Se puede cambiar de modelo sin alterar los workflows.
- Sus operaciones esenciales están cubiertas por pruebas.
