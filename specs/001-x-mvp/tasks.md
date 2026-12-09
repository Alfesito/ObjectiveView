# Tareas 001 — MVP de Objective View

Fuente: [`spec.md`](./spec.md) + [`plan.md`](./plan.md) + `AGENTS.md` + `docs/constitution.md` + skills autorizadas en `.agents/skills/`.

## Alcance vigente

Las tareas históricas de X, Social Media Editor y publicación quedan fuera del
MVP vigente. Se sustituyen por Ollama local, contratos Pydantic,
`EditorialOrchestrator`, confirmación humana final y persistencia exclusiva del
análisis consolidado. La selección mantiene AND entre tags. Human Evidence
Check queda eliminado; solo permanece la confirmación humana final.

### Implementación vigente

- [x] Cliente Ollama local con JSON Schema y validación Pydantic.
- [x] Contratos Pydantic para análisis individual, consolidación y artículo.
- [x] `EditorialOrchestrator` con estados y confirmación humana final.
- [x] Flujo Streamlit sin publicación ni integración con redes sociales.
- [x] Pruebas con cliente falso sin Ollama real ni Internet.
- [x] Prueba de integración real con Ollama como opción explícita.

### Plan de rendimiento

- [ ] Instrumentar duración, contexto y diagnósticos por fase.
- [ ] Evitar ejecuciones duplicadas durante rerenders de Streamlit.
- [ ] Reducir contexto duplicado sin truncar silenciosamente `body`.
- [ ] Configurar `OLLAMA_NUM_CTX`, `OLLAMA_KEEP_ALIVE` y un ciclo inicial de calidad.
- [ ] Comparar modelos solo con fixtures, tiempo, memoria y calidad factual.
- [x] Separar la salida editorial mínima del LLM de los metadatos y estadísticas calculados por Python.

## Reglas de ejecución

- Cada tarea es pequeña y puede completarse en **máximo 30 minutos**.
- Las tareas están en **orden de dependencia**; no se salta una fase obligatoria.
- Usar checkboxes `- [ ]`; al completar, marcar `- [x]` solo con la verificación indicada en **Hecho cuando**.
- `RF que cubre` referencia requisitos funcionales de `spec.md`. `RNF` referencia requisitos no funcionales. `RF-X.Y` indica subpunto concreto.
- Toda lógica nueva incluye tests deterministas, sin Internet, modelos reales ni publicaciones reales.
- Código, nombres públicos, documentación, logs y mensajes de error en español.
- No inventar hechos, fuentes, citas, cifras, referencias, ids, URLs, métricas, campos, tags, variantes, aliases ni credenciales.
- No introducir base de datos, colas, microservicios, dependencias ni funcionalidades fuera de alcance.
- Las credenciales no se pasan a agentes, prompts ni logs; permanecen fuera del contexto de IA.
- No añadir reintentos ciegos; no sobrescribir datos históricos; no declarar éxito sin respuesta real confirmada.

## Contrato real verificado (no supuesto)

Antes de generar este plan se inspeccionó el recurso real del diccionario, la fuente JSON de noticias y la referencia `data/analisis_historico.json` de Objective View. Las tareas siguientes obligan a dejar ese contrato por escrito.

### Diccionario `tag_dictionary.json`

```json
{
  "Gobierno": {"title": 0, "subtitle": 0, "total": 0}
}
```

El ejemplo muestra **forma**, no valores reales. Mapeo verificado:

- Raíz: objeto JSON; clave = tag canónico seleccionable, no vacía; valor = objeto.
- `title`: recuento agregado en títulos en la fuente que genera el diccionario; **no** es término de matching.
- `subtitle`: recuento agregado en subtítulos; **no** es término de matching.
- `total`: recuento agregado `title + subtitle`; **no** es término de matching.
- Existen entradas con `total == 0`; eso **no** invalida el tag ni permite inferir que está filtrado como no disponible.
- No hay lista explícita de variantes/sinónimos por tag. Los términos de matching por tag son `[clave_tag]`. Una futura variante solo podrá usarse después de verificar y documentar explícitamente su estructura.
- Los aliases internos usados aguas arriba para construir el diccionario no forman parte de este JSON exportado; no se inventan. Esta verificación del diccionario no añade matching extra: en Objective View el matching lee solo `body`, y nunca `article.tags`, `title`, `subtitle`, `url`, `hash`, `newspaper`, `author`, `date`, `image`, `scraped_at`.
- No se aplica filtro `total == 0`, ni filtro por `title`, `subtitle`, `total`, ni `total == 1`, salvo regla explícita en el contrato real; aquí no existe.
- Un tag sin términos válidos no produce coincidencias ni términos inventados; se emite diagnóstico.
- Una entrada individual inválida del diccionario se diagnostica y no se ofrece
  como seleccionable; las entradas válidas continúan disponibles.
- Diccionario vacío `{}` es válido pero no permite seleccionar tags.
- Diccionario no disponible, JSON inválido, raíz inválida o estructura inesperada produce error claro; no fallback local.

### Fuente `noticias_72h.json`

- Raíz: array JSON. Registros no objeto se diagnostican sin descartar registros válidos; raíz no array es error global.
- Campos originales verificados: `id`, `newspaper`, `date`, `tags`, `title`, `subtitle`, `url`, `author`, `image`, `body`, `hash`, `scraped_at`.
- `image`, cuando existe, puede ser objeto; no se inventan subcampos.
- Campos opcionales ausentes no invalidan un registro con `body` válido.
- `body` debe ser texto no vacío para participar; ausente, no textual o vacío excluye del matching con diagnóstico individual.
- `body` se busca completo, sin resumir, recortar, normalizar tildes, normalizar puntuación, normalizar espacios, stemming, lematización ni transformación previa; solo se compara sin distinguir mayúsculas/minúsculas.
- Una relación `tag → término → noticia` se conserva una sola vez aunque el
  término aparezca varias veces en `body`.
- `id`, `hash`, `url`, título, medio, fecha y otros metadatos se conservan cuando existen pero **no** son condición de matching.
- No se deduplica entre registros distintos por `id`, `hash`, `url`, título, `body`, similitud o metadatos. Identidad interna = `indice_original`; `id_original`, `hash`, `url` se conservan cuando existen; no se inventan.
- `article.tags` / `tags` del artículo no se utilizan para matching ni como fuente de tags seleccionables.

### Salida histórica `data/analisis_historico.json`

- Raíz array JSON; crear `[]` si no existe.
- Añadir exactamente un objeto por análisis temático consolidado completado; no sobrescribir, eliminar, fusionar, reescribir semánticamente ni descartar campos adicionales de registros históricos.
- Campos comunes aplicables: `tema`, `fecha_analisis`, `total_articulos`, `resumen_objetivo`, `analisis_5w1h`, `puntos_comunes`, `divergencias`, `cobertura_por_medio`, `distribucion_articulos_por_medio`, `estadisticas`, `lista_medios`, `medios_unicos`, `modelo_usado`, `metodo`, `metadata`, `noticias_analizadas`, `sesgo_detectado`.
- `analisis_5w1h`: `que`, `quien`, `cuando`, `donde`, `por_que`, `como`.
- Trazabilidad mínima: `tags_seleccionados` y `articulos_analizados` con solo `id` y `url`.
- Campos aplicables de referencia no implementados no se fabrican; campos conocidos no verificados no se rellenan como resultados.
- `articulos_analizados`: solo noticias incluidas/confirmadas realmente analizadas; campos originales disponibles preservados; ausentes no inventados.
- `total_articulos`, `noticias_analizadas`, `estadisticas.total_articulos_analizados`: número real efectivamente analizado, no candidatos iniciales.
- `metadata.version = 1`; `metadata.guardado_en`: fecha/hora real de persistencia; `fecha_analisis`: fecha/hora real ISO 8601; no inventar zona horaria.
- `modelo_usado`: modelo real si se conoce; si no, `null` + diagnóstico.
- `metodo`: proceso realmente ejecutado.
- Cada ejecución humana completada añade un objeto nuevo. Dos ejecuciones
  distintas no se deduplican entre sí.
- `sesgo_detectado`, métricas de sentimiento/sensacionalismo y cualquier puntuación arbitraria: `null` + diagnóstico `no evaluado`, salvo método definido y realmente ejecutado.
- `[]`/`{}` solo si se comprobó que están realmente vacíos; `null` + diagnóstico si no disponible/no evaluado; `0` solo si se midió cero real.
- No se guardan borradores editoriales, revisiones de calidad, borradores X, estados intermedios ni análisis parciales/fallidos.
- El estado intermedio vive únicamente en `st.session_state`; al cerrar o
  reiniciar la aplicación no se reanuda una ejecución incompleta.
- `tema`: sugerido a partir de tags seleccionados; puede confirmarse/editarse en fase editorial; no condiciona matching.

### Skills reutilizadas

Cargar explícitamente en runtime, sin acoplar lógica a Codex/OpenCode:

- `.agents/skills/article-analysis/SKILL.md` → Article Analyst; versión runtime sintetizada.
- `.agents/skills/news-writing/SKILL.md` → News Editor; versión runtime sintetizada.

No existe Human Evidence Check ni skill `evidence-review`. Los contratos internos
pueden usar nombres en español; la confirmación humana final revisa análisis y
artículo, no valida evidencia por noticia.

---

## Fase 0 — Infraestructura mínima y contratos documentados

- [x] **T-001. Documentar mapeo verificado del diccionario de tags.**
  - RF que cubre: RF-1.4, RF-2.1, RF-2.5, RF-2.6, RF-3.2, RF-3.4, RF-3.5, RF-3.6; RNF trazabilidad.
  - Hecho cuando: `docs/esquemas-fuentes.md` registra URL real, raíz objeto, clave→`title/subtitle/total`, `title/subtitle` no son términos, `total == title + subtitle`, `total == 0` no invalida, `terminos_de_matching(tag) == [tag]`, no hay variantes explícitas, dictionary `{}` válido, no fallback; incluye comando local reproducible contra el recurso real usado solo para verificar estructura.

- [x] **T-002. Documentar esquema verificado de noticias.**
  - RF que cubre: RF-1.4, RF-1.5, RF-3.1, RF-3.3, RF-3.9, RF-4.4, RF-5.1, RF-5.4, RF-9.6.
  - Hecho cuando: `docs/esquemas-fuentes.md` registra URL real, root array, campos originales verificados, `image` como objeto cuando existe, `body` válido, campos opcionales, diagnóstico por registro, `indice_original`, `id_original` opcional, no matching por metadatos y no deduplicación por `id/hash/url/title/body`.

- [x] **T-003. Documentar contrato verificado de `analisis_historico.json`.**
  - RF que cubre: RF-9.1–RF-9.12, RF-10.1–RF-10.8.
  - Hecho cuando: `docs/esquemas-fuentes.md` lista root array, campos comunes `RF-9.4`, campos de trazabilidad, `metadata.version=1`, `metadata.guardado_en`, `fecha_analisis`, `modelo_usado`, `metodo`, campos `null` vs `[]` vs `{}`, append-only, preservación total, atomicidad y referencia real inspeccionada.

- [x] **T-004. Crear scaffolding mínimo del paquete `src` + pytest.**
  - RF que cubre: RNF interfaz Streamlit, lógica separada, stack mínimo, tests; habilita RF-1..RF-14.
  - Hecho cuando: existe `src/`, `tests/`, `pyproject.toml` o `pytest.ini`, test trivial, `python -m pytest -q` pasa en `.venv`, no se añaden dependencias salvo `streamlit`, `pydantic`, `pytest`; sin `SQLite`, colas ni servicios.

- [x] **T-005. Centralizar configuración sin exponer secretos.**
  - RF que cubre: RF-1.1, RF-1.2, RF-1.3, RF-14.6, RF-14.7; RNF secretos.
  - Hecho cuando: `Config` lee `NEWS_JSON_URL`, `TAGS_JSON_URL`, `MAX_ITERACIONES_CALIDAD`, `PROVEEDOR_MODELO`, `MODELO`, `X_CUENTA_DESTINO`, `X_LIMITE_CARACTERES`; URLs por defecto son las de spec; ruta obligatoria `data/analisis_historico.json`; tests inyectan `tmp_path` sin cambiar contrato de producción; test inyecta env; `repr/log/prompt` no incluye `GROQ_API_KEY`, `X_BEARER_TOKEN`, `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_TOKEN_SECRET`; sin secretos inventados.

- [x] **T-006. Errores claros en español y diagnósticos estructurados.**
  - RF que cubre: RF-1.3, RF-1.5, RF-8.4, RF-8.5, RF-9.10, RNF validación.
  - Hecho cuando: `Diagnostico(codigo, mensaje, referencia, detalle, fase)` validado; `ErrorFuente`, `ErrorEstructura`, `ErrorProveedor`, `ErrorPersistencia`, `ErrorPublicacion` en español; test verifica que no se producen resultados parciales ni `[]`/`{}` por defecto.

## Fase 1 — Modelos de datos y trazabilidad

- [x] **T-007. Modelar `Noticia` + `ReferenciaNoticia` sin perder campos originales.**
  - RF que cubre: RF-1.5, RF-3.1, RF-3.3, RF-4.3, RF-4.4, RF-5.1, RF-5.4, RF-5.6, RF-6.2, RF-9.6.
  - Hecho cuando: `Noticia` conserva campos verificados y extras, `body`, `id`, `newspaper`, `date`, `title`, `subtitle`, `url`, `author`, `image`, `tags`, `hash`, `scraped_at`, `indice_original`; `ReferenciaNoticia` contiene `indice_original`, `id_original` opcional, `hash` opcional, `url` opcional; test con campos ausentes/nulos/no textuales no inventa valores.

- [x] **T-008. Modelar tag seleccionado y términos de matching verificados.**
  - RF que cubre: RF-2.1, RF-2.2, RF-2.6, RF-3.2, RF-3.4, RF-3.5, RF-3.6.
  - Hecho cuando: `TagSeleccionado(tag, terminos_matching)`; `terminos_matching` contiene exactamente `[tag]`; no sinónimos, stemming, variantes inferidas ni `article.tags`; entrada `title/subtitle/total` se valida separadamente; test tag vacío / sin términos válidos no inventa términos; `total==0` no filtra.

- [x] **T-009. Modelar resultado de matching, coincidencias y diagnósticos.**
  - RF que cubre: RF-1.5, RF-3.9, RF-4.1–RF-4.5, RF-5.4.
  - Hecho cuando: `Coincidencia(tag, termino, referencia_noticia)`, `ResultadoMatching(noticias_candidatas, coincidencias, por_tag, total_unicos, diagnosticos)`, `NoticiaCandidata`; por-tag usa todos los tags seleccionados con `0` verificado; per-noticia conserva lista completa; `Coincidencia.termino` preserva término original que coincidió.

- [x] **T-010. Modelar revisión de candidatas y `SeleccionConfirmada`.**
  - RF que cubre: RF-5.1–RF-5.6, RF-6.1.
  - Hecho cuando: `NoticiaIncluida` contiene noticia original, inclusion reasons (`tags`, `terminos_coincidentes`, `referencia`, `coincidencias`); `SeleccionConfirmada` contiene `tags_seleccionados`, `noticias`, `coincidencias`, `diagnosticos`, `confirmado_en`, snapshot profundo inmutable; test excluye, incluye, rechaza añadidos, rechaza confirmación vacía.

- [x] **T-011. Modelar `AnalisisIndividual`, afirmaciones, cifras, citas, fuentes e incertidumbres.**
  - RF que cubre: RF-6.1–RF-6.5, RF-7.2, RF-8.1.
  - Hecho cuando: `AnalisisIndividual` contiene `referencia_original`, `articulo_id_original` opcional, `indice_original`, `resumen`, `hecho_principal`, `acontecimiento`, `actores`, `personas`, `organizaciones`, `fechas`, `lugares`, `cifras`, `declaraciones`, `citas`, `fuentes_citadas`, `opiniones`, `informacion_no_disponible`, `incertidumbres`, `contradicciones_internas`, `afirmaciones`; `Afirmacion` contiene `claim_id`, `texto`, `pasaje_apoyo`, `articulo_id`, `url_fuente`, `hablante`, `tipo`, `referencia_original`, `desconocido`; ids internos no se confunden con ids originales; campos ausentes `null`/`desconocido`, no inventados.

- [x] **T-012. Modelar `Evidencia`, `RevisionHumana` y estados humanos.**
  - RF que cubre: RF-7.1–RF-7.5.
  - Hecho cuando: `EstadoEvidencia = verificada|no_verificada|rechazada|contradictoria`; `Evidencia` contiene `claim_id`, `referencias_articulos`, `estado`, `observaciones`, `pasajes_apoyo`, `contradicciones`, `contexto_adicional`, `revisado_en`; `RevisionHumana` contiene `revision_confirmada`, `evidencias`, `observaciones_editoriales`, `revisado_por_humano`, `revisado_en`; no hay transición automática a `verificada`.

- [x] **T-013. Modelar `AnalisisConsolidado` completo.**
  - RF que cubre: RF-8.1–RF-8.6, RF-9.1–RF-9.12, RF-11.1.
  - Hecho cuando: `AnalisisConsolidado` incluye campos comunes `RF-9.4`, trazabilidad, `resumen_objetivo`, `analisis_5w1h`, `puntos_comunes`, `divergencias`, `cobertura_por_medio`, `distribucion_articulos_por_medio`, `estadisticas`, `lista_medios`, `medios_unicos`, `referencias`, `incertidumbres`, `diagnosticos`, `modelo_usado`, `metodo`, `metadata`, `noticias_analizadas`, `total_articulos`, `sesgo_detectado`, `analisis_sentimiento`; `metadata.version == 1`; `metadata.guardado_en`; `tema`; `fecha_analisis` ISO 8601.

- [x] **T-014. Modelar artefactos editoriales, calidad, aprobación humana, X y resultado.**
  - RF que cubre: RF-11, RF-12, RF-13, RF-14.
  - Hecho cuando: `ArticuloEditorial`, `RevisionCalidad`, `AprobacionEditorial`, `HallazgoCalidad`, `BorradorX`, `AprobacionX`, `ResultadoPublicacion` validados; decisión `APPROVED|REQUIRES_REVISION`; severidades `critica|alta|media|baja`; `AprobacionEditorial` referencia una versión de artículo con `APPROVED` y acción humana explícita; `BorradorX` contiene `texto`, `alternativa`, `hashtags`, `enlace`, `num_caracteres`, `version`, `fuente_articulo_version`, `referencias`, `incertidumbres`; `AprobacionX` contiene `texto_aprobado`, `hash_aprobado`, `version`, `cuenta_destino`, `aprobado_por_humano`, `aprobado_en`, `aprobacion_explicita`; `ResultadoPublicacion` contiene `estado=publicado|error|indeterminado`, `mensaje`, `id_publicacion`, `respuesta_real`, `cuenta`, `hash_aprobado`, `publicado_en`, `diagnostico`; `id_publicacion=null` salvo X lo devuelva.

- [x] **T-015. Modelar `EstadoFlujoEditorial`.**
  - RF que cubre: RF-5.5, RF-5.6, RF-6.1, RF-7.3, RF-8.1, RF-11.1, RF-12.4, RF-13.3, RF-14.2; plan §4.
  - Hecho cuando: existen estados mínimos `seleccion_pendiente`, `seleccion_confirmada`, `analisis_en_proceso`, `analisis_completado`, `revision_evidencias_pendiente`, `evidencias_confirmadas`, `redaccion_en_proceso`, `articulo_borrador`, `revision_calidad_pendiente`, `revision_calidad_requiere_cambios`, `articulo_aprobado_calidad`, `articulo_aprobado_humano`, `borrador_x`, `aprobacion_x_pendiente`, `x_aprobado`, `publicando`, `publicado`, `error`; `articulo_aprobado_humano` es extra para separar Quality Reviewer de aprobación editorial humana; transiciones tipadas; estado contiene snapshot, análisis, evidencias, consolidado, artículo, revisiones, X, aprobación, resultado, diagnósticos; `error` registra fase + mensaje sin perder snapshot humano.

## Fase 2 — Fuentes externas (RF-1)

- [x] **T-016. `FuenteJson` HTTP segura con transporte inyectable.**
  - RF que cubre: RF-1.1, RF-1.2, RF-1.3.
  - Hecho cuando: `cargar_json_url(url, fuente)` usa timeout, UTF-8, `Accept: application/json`, rechaza status no satisfactorio, URL inaccesible, timeout, JSON inválido; mensaje claro en español con nombre de fuente; tests con transporte falso no usan Internet; no reintentos ciegos; no resultados parciales.

- [x] **T-017. `cargar_diccionario_tags(url)`.**
  - RF que cubre: RF-1.1, RF-1.3, RF-1.4, RF-1.5, RF-2.1, RF-2.5.
  - Hecho cuando: exige objeto JSON; cada clave es tag no vacía; cada valor tiene `title`, `subtitle`, `total` enteros no negativos (no booleanos); `total` no se usa como filtro de selección; `{}` válido; tag individual inválido produce diagnóstico sin descartar resto si no invalida raíz; estructura global inválida produce error; no fallback local ni `article.tags`; test dictionary válido, vacío, no disponible, JSON inválido, estructura inválida, `total==0`, `total==1`, contadores cero.

- [x] **T-018. `cargar_noticias(url)`.**
  - RF que cubre: RF-1.2, RF-1.3, RF-1.4, RF-1.5, RF-3.1, RF-3.3, RF-3.9, RF-4.4.
  - Hecho cuando: exige root array; cada registro conserva `indice_original`; registro no objeto / `body` inválido / `body==""` produce diagnóstico individual; campos opcionales ausentes no bloquean; resto válido sigue; JSON/HTTP/global estructura inválida produce error; test con `body` ausente, `body=null`, `body=123`, `body=""`, `body` no vacío, campos opcionales ausentes, `id/hash/url` duplicados no se fusionan.

- [x] **T-019. Superficie de error en carga de fuentes.**
  - RF que cubre: RF-1.1, RF-1.2, RF-1.3.
  - Hecho cuando: la app no renderiza candidatos, conteos ni resultados inventados si dictionary/news falla; error claro en español; diagnósticos de registros individuales sí se muestran cuando la fuente global es válida; test llamada a `FlujoEditorial` con fuente rota no avanza de `seleccion_pendiente`.

## Fase 3 — Matching, unión, trazabilidad y revisión humana

- [x] **T-020. Comparación case-insensitive sin plegar tildes ni normalizar.**
  - RF que cubre: RF-3.4, RF-3.5.
  - Hecho cuando: `preparar_comparacion(texto)` solo cambia mayúsculas/minúsculas; test `Gobierno`/`GOBIERNO`, `É`/`é`, rechaza `é`→`e`, `ñ`→`n`, puntuación `.`/`,`, espacios múltiples, guiones, tildes; no `.strip()`, no `.replace`, no Unicode accent removal, no `title()`, no semántico.

- [x] **T-021. `terminos_de_matching(tag)` con contrato real verificado.**
  - RF que cubre: RF-2.6, RF-3.2, RF-3.4, RF-3.5, RF-3.6.
  - Hecho cuando: retorna `[tag.tag]` si hay término válido; retorna `[]` + diagnóstico si no; no lee `title`, `subtitle`, `total`, `article.tags`, aliases inventados, `tag_dictionary` internos de News_Intelligence; no crea sinónimos, lematización, fuzzy ni variantes salvo términos distintos explícitos en dictionary (no existen en contrato verificado).

- [x] **T-022. Buscar una noticia contra un tag.**
  - RF que cubre: RF-3.1, RF-3.4, RF-3.5, RF-3.6, RF-3.8, RF-3.9, RF-4.3.
  - Hecho cuando: `noticia_coincide_con_tag(noticia, tag)` examina solo `body` completo; `body` no textual o vacío → no match + diagnóstico; encuentra substring literal sin importar mayúsculas; conserva `tag`, `termino`, `referencia_noticia`; test `body="El Gobierno anuncia..."`, `title` contiene tag pero body no → no; `subtitle`, `tags`, `newspaper`, `author`, `url`, `date`, `hash`, `scraped_at`, `image`, `id`, `title`, `subtitle` no deciden.

- [x] **T-023. Buscar un tag y conservar todos sus términos coincidentes.**
  - RF que cubre: RF-3.4, RF-3.5, RF-3.6, RF-4.3.
  - Hecho cuando: `matching_tag(noticia, tag)` devuelve una `Coincidencia` por cada término asociado presente en `body`; con contrato verificado hay un término por tag; test con varias apariciones del mismo término no duplica coincidencia tag-termino-noticia; no se pierde ningún término coincidente.

- [x] **T-024. AND multi-tag + intersección + deduplicación de presentación.**
  - RF que cubre: RF-2.2, RF-3.7, RF-4.1, RF-4.2, RF-4.3, RF-4.4.
  - Hecho cuando: `buscar_noticias(noticias, tags)` aplica AND; una noticia aparece una vez por `indice_original`; conserva coincidencias acumuladas de todos los tags/términos; exige que coincidan todos; test dos tags, una noticia con ambos, una con uno, una sin ninguno, varias noticias con mismo `id/hash/url/title/body` no se fusionan.

- [x] **T-025. Métricas de matching por tag, total único y detalle por noticia.**
  - RF que cubre: RF-4.5, RF-5.4.
  - Hecho cuando: `por_tag[tag]` = número de noticias únicas que coinciden con ese tag; `por_tag` incluye `0` verificado para tags sin match; `total_unicos` = total de noticias en la unión; por noticia lista `tag→termino→noticia`; test contadores con solapamientos; no inventa conteos de términos no evaluados.

- [x] **T-026. Diagnósticos de matching.**
  - RF que cubre: RF-1.5, RF-3.9, RF-4.3, RF-5.6, RF-8.5.
  - Hecho cuando: se emiten diagnósticos individuales para `body` ausente/no textual/vacío, registro no objeto, tag sin términos válidos; referencia `indice_original` + `id_original` si existe; no inventa id; campos opcionales ausentes no generan diagnóstico bloqueante; test diagnósticos snapshot.

- [x] **T-027. No matching semántico ni normalización inventada.**
  - RF que cubre: RF-3.4, RF-3.5, RF-3.8; spec §9.
  - Hecho cuando: tests negativos verifican no embeddings, NER, sinónimos, aliases inferidos, stemming, lematización, fuzzy matching, corrección ortográfica, normalización de tildes, puntuación, espacios, plegado Unicode más allá de insensibilidad a mayúsculas/minúsculas; no lectura de campos no permitidos; matching literal substring dentro de otra palabra sí cuenta si el término literal aparece.

- [x] **T-028. `RevisionNoticias`: incluir/excluir sin añadir.**
  - RF que cubre: RF-5.1, RF-5.2, RF-5.3, RF-5.4.
  - Hecho cuando: `RevisionNoticias` construye inclusión inicial con todas las candidatas; `incluir(ref)`, `excluir(ref)`, `alternar(ref)` solo aceptan `indice_original` candidatos; `añadir` inexistente rechaza; inclusión solo candidatas; metadatos disponibles titular, medio, fecha, URL, contenido; `body`, título, medio, URL no son requeridos si ausentes.

- [x] **T-029. `confirmar_seleccion`: congelar todo.**
  - RF que cubre: RF-5.4, RF-5.5, RF-5.6, RF-9.6.
  - Hecho cuando: confirmar exige al menos una incluida; si excluye todas no se puede iniciar análisis; snapshot congela `tags`, noticias incluidas + datos originales disponibles, `coincidencias`, `diagnosticos`, matching, candidatos excluidos no incluidos; `SeleccionConfirmada` es inmutable/deep copy; test mutar fuente externa, candidatas, dictionary, matching tras confirmar no altera; test no añadir no candidatas.

- [x] **T-030. Congelación aunque la fuente remota cambie.**
  - RF que cubre: RF-5.6, RF-9.6.
  - Hecho cuando: test congela con `noticia_A`, luego cambia JSON remoto/local/fuente, añade/elimina/modifica registros, cambia dictionary; `SeleccionConfirmada` sigue idéntica byte-a-byte tras `deepcopy` comparison; artículos analizados provienen del snapshot.

## Fase 4 — Proveedor IA, skills y agentes

- [x] **T-031. `ProveedorModelo`: contrato estructurado intercambiable.**
  - RF que cubre: RF-6.3–RF-6.5, RF-8.3, RF-11.4, RF-12.1; RNF proveedor.
  - Hecho cuando: `ProveedorModelo.generar_json(instrucciones, contexto, esquema, temperatura?) -> Any` + `nombre_modelo -> str|None`; no dependencia directa de OpenCode/Codex/Groq/X; `ProveedorNoConfigurado` error claro; `ProveedorFalso` respuestas guionadas; no se asume proveedor de inferencia implícito; no credenciales en `instrucciones`, `contexto`, logs.

- [x] **T-032. Validar respuestas incompletas/inválidas del proveedor.**
  - RF que cubre: RF-1.5, RF-6.5, RF-8.3, RF-9.12; RNF validación.
  - Hecho cuando: respuesta no JSON, JSON no objeto, campos requeridos ausentes, tipos erróneos, valores inventados contra schema, output extra no permitido según contrato, `APPROVED` con hallazgos bloqueantes si se implementa guard, `REQUIRES_REVISION` sin `required_changes` → `ErrorProveedor` + diagnóstico; no rellenar silenciosamente; test proveedor devuelve `{}`, `[]`, `null`, texto parcial, campos `null` no permitidos.

- [x] **T-033. `cargar_skill` explícito para agentes.**
  - RF que cubre: RNF skills; RF-6, RF-11.
  - Hecho cuando: `cargar_skill(nombre)` lee `.agents/skills/<nombre>/SKILL.md`; lista blanca `article-analysis`, `news-writing`; rechaza `..`, rutas absolutas, nombres no autorizados; se usan versiones sintetizadas en `prompts_runtime`; no auto-carga ni ejecuta código de skill.

- [x] **T-034. Article Analyst: prompt + análisis estructurado por noticia.**
  - RF que cubre: RF-6.1–RF-6.5, RF-7.2.
  - Hecho cuando: `article_analysis` carga skill `article-analysis`; recibe exactamente una noticia; extrae cuando están presentes hechos, actores, fechas, lugares, cifras, declaraciones, fuentes citadas, opiniones, incertidumbres, contradicciones; preserva referencia original id cuando exista + `indice_original` + url/fuente/fecha/autor cuando existan; información ausente `null`/`desconocido`, no suposiciones; no verificación por publicación en medio.

- [x] **T-035. Article Analyst: aislamiento entre noticias + trazabilidad + fallos.**
  - RF que cubre: RF-5.6, RF-6.1, RF-6.2, RF-6.4, RF-6.5, RF-8.1.
  - Hecho cuando: `analizar_individualmente(seleccion)` ejecuta una llamada independiente por noticia incluida; contexto de otras noticias no se envía; test con dos noticias contradictorias no mezcla; no cruza citas/fuentes/cifras; cada salida mantiene referencia inequívoca; si una noticia falla, diagnóstico por noticia y no se marca análisis completado; no se consolida parcialmente; no se inventa reconciliación.

- [x] **T-037. Consolidación sin Human Evidence Check.**
  - RF que cubre: RF-8.1, RF-8.2, RF-8.3, RF-11.4.
  - Hecho cuando: tras los análisis individuales no se exige validación humana por claim; no se convierte información no verificada en hecho; discrepancias no se reconcilian. Prueba con diez noticias.

- [x] **T-038. Consolidación temática.**
  - RF que cubre: RF-8.1, RF-8.2, RF-8.3, RF-8.4, RF-8.5, RF-8.6.
  - Hecho cuando: `ConsolidacionTematica` recibe noticias confirmadas, análisis individuales, incertidumbres, matching, diagnósticos y referencias; produce un único análisis temático; `tema` sugerido/editable; no añade hechos/cifras/citas/fuentes.

- [x] **T-039. Consolidación: incluir campos aplicables + referencias + incertidumbres + discrepancias.**
  - RF que cubre: RF-8.2, RF-8.3, RF-11.5.
  - Hecho cuando: intenta rellenar con evidencia suficiente `resumen_objetivo`, `analisis_5w1h`, `puntos_comunes`, `divergencias`, `cobertura_por_medio`, `distribucion_articulos_por_medio`, `estadisticas`, `lista_medios`, `medios_unicos`, `referencias`, `incertidumbres`; discrepancias entre noticias preservadas; límites de fuentes visibles; no reconciliación inventada; test contradicción entre medios no se oculta ni se resuelve arbitrariamente.

- [x] **T-040. Consolidación: calcular estadísticas verificables reales.**
  - RF que cubre: RF-8.2, RF-8.3, RF-9.7, RF-9.11.
  - Hecho cuando: `estadisticas_verificadas` calcula `total_articulos`, `noticias_analizadas`, `estadisticas.total_articulos_analizados`, `lista_medios`, `medios_unicos`, `distribucion_articulos_por_medio` desde noticias realmente analizadas; `newspaper` ausente/no textual/no vacío inválido no inventa medio `desconocido`; diagnóstico por noticia sin medio; `[]`/`{}` solo si comprobado vacío; no calcula `porcentaje`, `sesgo`, `sentimiento`, `sensacionalismo`, scores si no hay método ejecutado; test conteos con duplicados id/hash/url no se fusionan.

- [x] **T-041. Consolidación: `null` + diagnóstico para no evaluado; `sesgo_detectado`.**
  - RF que cubre: RF-8.3, RF-8.4, RF-8.5, RF-9.10, RF-9.11.
  - Hecho cuando: `sesgo_detectado=null`, `analisis_sentimiento=null`, campos no evaluados `null`, no scores arbitrarios; diagnóstico `no evaluado`; `modelo_usado` real si `ProveedorModelo.nombre_modelo` lo conoce, si no `null` + diagnóstico; `metodo` describe proceso real; `fecha_analisis` real; no fabricar `modelo_usado`, `metadata`, `metricas`, `omisiones_relevantes`, `analisis_sentimiento`, `evaluacion_sesgo`, `sentiment`, `sensacionalismo`, `orientacion`, `nivel_bias`, `porcentaje`, `ratio`.

- [x] **T-042. Consolidación: trazabilidad completa.**
  - RF que cubre: RF-5.4, RF-5.6, RF-6.2, RF-7.5, RF-8.1, RF-9.5, RF-9.6.
  - Hecho cuando: salida incluye `tags_seleccionados` y `articulos_analizados`; cada artículo conserva únicamente `id` y `url`; no incluye candidatos excluidos ni no candidatos; no inventa ids/URLs.

- [x] **T-043. Consolidación: construir metadatos `RF-9`.**
  - RF que cubre: RF-9.1, RF-9.7, RF-9.8, RF-9.9, RF-9.10, RF-9.12.
  - Hecho cuando: `metadata.version == 1`, `metadata.guardado_en` lo rellena persistencia con hora real al guardar, `fecha_analisis` ISO 8601 real, `modelo_usado`, `metodo`, `tema`, `total_articulos`, `noticias_analizadas`, `lista_medios`, `medios_unicos`, `cobertura...` consistentes; no inventa zona horaria si runtime no la proporciona; validación antes de persistir.

## Fase 5 — Persistencia append-only segura `data/analisis_historico.json`

- [x] **T-044. `PersistenciaAnalisis`: crear `[]` y validar existente.**
  - RF que cubre: RF-10.1, RF-10.2, RF-10.5, RF-10.6.
  - Hecho cuando: si `data/analisis_historico.json` no existe se crea con `[]`; si existe debe parsear a array JSON; archivo corrupto, no array, sin permisos, directorio inválido produce error claro y **no** sobrescribe ni borra; test contenido previo byte-idéntico tras fallo; `data/` se crea solo si es seguro.

- [x] **T-045. Preservar registros históricos + campos adicionales + versiones anteriores.**
  - RF que cubre: RF-9.3, RF-9.4, RF-9.5, RF-9.11, RF-10.4, RF-10.6.
  - Hecho cuando: test array con registros con `metadata.version=2`, campos extra, `analisis_sentimiento`, `omisiones_relevantes`, campos_eliminados, campos desconocidos, `null`, listas/objetos vacíos; append deja registros previos semánticamente y preferiblemente byte-a-byte intactos en `json.load`, no reescribe valores, no descarta campos, no revalida registros antiguos contra schema nuevo, no ordena ni migra.

- [x] **T-046. Validar registro nuevo antes de escribir.**
  - RF que cubre: RF-8.3, RF-8.4, RF-8.5, RF-9.1–RF-9.12, RF-10.7.
  - Hecho cuando: `AnalisisConsolidado.model_validate` + reglas `RF-9` verifican root output; `metadata.version=1`; `metadata.guardado_en`; `fecha_analisis`; counts reales; no `[]`/`{}` por defecto; no `0` por defecto; no `""` por defecto; no scores no evaluados; no partial/failed; test registro inválido no toca fichero.

- [x] **T-047. `append_analysis`: escritura temporal validada + `os.replace` atómico.**
  - RF que cubre: RF-10.1, RF-10.2, RF-10.3, RF-10.4, RF-10.5, RF-10.6.
  - Hecho cuando: lee existente, construye `historico + [nuevo]`, valida `nuevo`, escribe temporal en mismo directorio, `flush` + `os.fsync` si posible, vuelve a leer temporal, valida root array + prefijo histórico + exactamente un objeto añadido + registros previos intactos + nuevo == registro validado, `os.replace`, limpia temporal en error; test inyecta fallo en `json.dumps`, `write`, `os.replace`, lectura temporal; original permanece; no temporal dejado; no escritura destructiva.

- [x] **T-048. `guardar_analisis_consolidado`: append-only exactly-once.**
  - RF que cubre: RF-9.1, RF-9.2, RF-10.1, RF-10.3, RF-10.7, RF-10.8.
  - Hecho cuando: wrapper recibe `AnalisisConsolidado`, rechaza resultado parcial/fallido, no escribe si generación o validación falló, añade uno y solo uno por análisis completado, `metadata.guardado_en = ahora_real`, no guarda borradores/artículo/X/estado; test fichero inexistente, existente válido, existente corrupto, error escritura, validación fallida, no duplicados accidentales por reintento si se requiere deduplicación explícita no inventada.

- [x] **T-049. `FlujoEditorial`: persistir solo tras fases obligatorias.**
  - RF que cubre: RF-7.3, RF-8.1, RF-9.2, RF-10.7; plan §2.
  - Hecho cuando: `generar_y_persistir_consolidado` requiere `SeleccionConfirmada`, análisis individuales válidos para todas, `RevisionHumana.revision_confirmada`, consolidación válida; no llama `append_analysis` si proveedor falla, validación falla, evidencia no confirmada, selección vacía; test `data/analisis_historico.json` no recibe registros parciales.

## Fase 6 — News Editor + Quality Reviewer

- [x] **T-050. News Editor: generar artículo periodístico completo.**
  - RF que cubre: RF-8.6, RF-11.1, RF-11.3, RF-11.4, RF-11.5; RF-7.4.
  - Hecho cuando: `news_editor` carga skill `news-writing`; recibe `AnalisisConsolidado`, evidencias validadas, noticias confirmadas, referencias, contradicciones, observaciones, incertidumbres, `tema`, parámetros; output `ArticuloEditorial`; test artículo no es concatenación de resúmenes, no solo 5W1H, estilo periodístico natural/profesional español.

- [x] **T-051. Artículo: titular, subtítulo, entradilla, cuerpo, contexto, atribuciones, referencias.**
  - RF que cubre: RF-11.2, RF-11.3.
  - Hecho cuando: validación exige `titular`, `entradilla`, `cuerpo`, `contexto`, `atribuciones`, `referencias`, `incertidumbres`; `subtitulo` incluido cuando proceda; `cuerpo` estructurado por secciones/párrafos con jerarquía lógica; atribuciones correctas; no campos vacíos si la evidencia no permite; test artículo incompleto rechazado.

- [x] **T-052. Artículo: no inventar afirmaciones, cifras, citas, fuentes; conservar discrepancias.**
  - RF que cubre: RF-7.4, RF-7.5, RF-11.4, RF-11.5, RF-12.1.
  - Hecho cuando: test contra `ProveedorFalso` con claim `no_verificada`, `rechazada`, `contradictoria`, `verificada`, discrepancia entre medios, fuente limitada; claims no verificadas/rechazadas no aparecen como hechos confirmados; claims verificadas atribuidas; contradicciones relevantes + versiones conflictivas + límites + incertidumbres visibles; no reconciliación arbitraria; no seleccionar una versión sin humano; no inventar `URL`, `id`, `quote`, `cifra`, `fuente`, `fecha`, `autor`, `medio`; referencias de output no añaden referencias no proporcionadas.

- [x] **T-053. Validación determinista de `ArticuloEditorial`.**
  - RF que cubre: RF-11.1–RF-11.5; RNF diagnóstico.
  - Hecho cuando: `ArticuloEditorial` rechaza output incompleto, tipos erróneos, referencias no listadas en evidencias/articulos cuando verificables, ids/urls no presentes en fuentes, claim_references sin evidencia, `APPROVED` no relevante; `claim_id` interno se distingue de `articulo_id_original`; no afirmar que validación determinista prueba verdad, solo estructura + no referencias inventadas; diagnóstico si provider invalid.

- [x] **T-054. Quality Reviewer: revisión independiente.**
  - RF que cubre: RF-12.1, RF-12.2, RF-12.5.
  - Hecho cuando: `quality_reviewer` carga skill `quality-review`; no recibe solo artículo, recibe artículo + noticias originales + análisis individuales + evidencia humana + referencias + `affected_claims` + `source_references`; no reutiliza auto-aprobación del News Editor; no revisa contra hechos externos; no inventa evidencia.

- [x] **T-055. Quality Reviewer: output `APPROVED` / `REQUIRES_REVISION`.**
  - RF que cubre: RF-12.1, RF-12.2.
  - Hecho cuando: `RevisionCalidad.decision`; `hallazgos` con `problema`, `parrafo_afectado`, `claim_afectado`, `referencia`, `cambio_solicitado`, `severidad`, `fuente`, `evidencia`; `required_changes`, `language_observations`, `review_summary`, `affected_claims`, `source_references`; `REQUIRES_REVISION` si no aprobado; no scores arbitrarios.

- [x] **T-056. Quality Reviewer: revisar dimensiones.**
  - RF que cubre: RF-12.1, RF-12.5.
  - Hecho cuando: tests verifican detección de afirmaciones sin respaldo, cifras/nombres/fechas inconsistentes, citas incorrectas, atribuciones erróneas, contradicciones ocultas, discrepancias no cualificadas, fuentes no proporcionadas, incertidumbres omitidas, sensacionalismo, juicios injustificados, distorsión, incoherencia, repetición, estructura periodística, titular engañoso, entradilla, contexto, corrección/gramática/ortografía/puntuación/terminología española; `APPROVED` no por estilo si hay hallazgos críticos/altos.

- [x] **T-057. Quality Reviewer → News Editor revisión.**
  - RF que cubre: RF-12.2, RF-12.3.
  - Hecho cuando: `news_editor_revisar(articulo, revision)` recibe `required_changes`, hallazgos, severidad, claims afectados, referencias, `review_summary`; instruye no reescribir todo salvo solicitado; corrige puntos precisos; no ignorar hallazgos `critica|alta`; output `ArticuloEditorial` versión siguiente; test ciclo `News Editor → Quality Reviewer → News Editor → Quality Reviewer`.

- [x] **T-058. Límite configurable de iteraciones + intervención humana.**
  - RF que cubre: RF-12.3, RF-12.4, RF-12.5.
  - Hecho cuando: `revisar_con_limite(articulo_inicial, max_iteraciones)` `max_iteraciones` explícito; `max_iteraciones >= 0`; cuenta iteraciones según ciclo `News Editor → Quality Reviewer` definido en plan; `APPROVED` antes del límite termina; `REQUIRES_REVISION` al alcanzar límite sin aprobación detiene; sin bucles infinitos; `requiere_intervencion_humana=true`; estado `error` o flag documentado; `APPROVED` Quality Reviewer no satisface `AprobacionX`; test `max=0`, `max=1`, `max=2`, nunca aprobado, aprobado en última permitida, `max_iteraciones` no lee valor inventado silenciosamente.

- [x] **T-059. Quality Reviewer approval no reemplaza aprobación humana.**
  - RF que cubre: RF-12.5, RF-13.3, RF-14.1.
  - Hecho cuando: test `revision.decision=APPROVED` no avanza a `publicado`; no crea `AprobacionX`; no llama `PublicadorX`; `aprobacion_x_pendiente` no se salta; human checkpoint separado; aprobación editorial humana si se implementa no se infiere de Quality Reviewer.


- [x] **T-060. Aprobación humana editorial del artículo.**
  - RF que cubre: RF-12.5, RF-13.1, RF-13.3.
  - Hecho cuando: `aprobar_articulo_editorial(articulo, revision, aprobado_por_humano=true)` exige `revision.decision == APPROVED`, artículo vigente, acción humana explícita `aprobacion_editorial_humana=true`; no se infiere de `revision.decision`, `revision_confirmada`, `AprobacionX`, Quality Reviewer ni fases anteriores; `APPROVED` Quality Reviewer + aprobación humana editorial ambos requeridos antes de Social Media Editor; cualquier modificación del artículo invalida aprobación editorial; test Quality Reviewer solo no basta; test aprobación humana solo no basta; test humano + Quality Reviewer sí avanza si no hay hallazgos bloqueantes.

## Fase 7 — Social Media Editor + aprobación exacta + X Publisher

- [x] **T-061. Social Media Editor: borrador para X.**
  - RF que cubre: RF-13.1, RF-13.2, RF-13.5; RF-11.1.
  - Hecho cuando: `social_media_editor` carga skill `social-x`; recibe artículo con `revision.decision == APPROVED` + `aprobacion_editorial_humana=true`, referencias, contexto, `publication_constraints`; output `BorradorX`; no publica; no prepara Instagram ni otras redes; test artículo no aprobado → error.

- [x] **T-062. X: fidelidad, no añadir hechos, estilo, límite, links, hashtags.**
  - RF que cubre: RF-13.1, RF-13.2.
  - Hecho cuando: test `BorradorX` conserva sentido, no añade afirmaciones, no distorsiona citas, no sensacionalismo, no misleading, no invented links, no hashtags salvo valor significativo, español conciso, aspectos relevantes, uncertainty preservada; `num_caracteres == len(texto)`; `limite_caracteres` inyectado, no límite fijo inventado; test incluye límite verificado pasado por config/adapter; X Publisher valida límite otra vez.

- [x] **T-063. `BorradorX` versionado + `AprobacionX`.**
  - RF que cubre: RF-13.3, RF-13.4, RF-14.2, RF-14.3.
  - Hecho cuando: `hash_aprobado` se calcula con una serialización canónica de `texto_exacto + version + cuenta_destino`; `hash_contenido = sha256(texto exacto)`; `aprobar_x(texto, version, cuenta_destino, humano=true)`; aprobación explícita `aprobacion_explicita=true`; no inferir de fases anteriores; aprobación asociada a contenido + versión concreta; `fuente_articulo_version` referencia artículo origen; `articulo` ya fue revisado/aprobado; no secretos.

- [x] **T-064. Invalidación de aprobación ante cualquier cambio.**
  - RF que cubre: RF-13.3, RF-13.4, RF-14.2, RF-14.3.
  - Hecho cuando: `editar_texto`, `añadir_espacio`, `cambiar_mayusculas`, `cambiar_version`, `cambiar_cuenta_destino`, `cambiar_hashtags`, `cambiar_enlace`, `cambiar_alternativa`, `cambiar_contenido_relevante` incrementa/resetea versión y pone `aprobacion=null` o `aprobado=false`; `aprobacion_vigente` recomputa hash y compara `texto`, `version`, `cuenta`, `hash`, `aprobacion_explicita`, otros elementos relevantes; cualquier modificación invalida aprobación previa; nueva aprobación requerida; test cambio posterior a `aprobar_x` bloquea.

- [x] **T-065. `PublicadorX`: contrato determinista, no agente.**
  - RF que cubre: RF-14.1, RF-14.6.
  - Hecho cuando: `PublicadorX` protocol expone `cuenta_destino`, `verificar_permisos`, `cuenta_actual`, `publicacion_duplicada`, `publicar_texto(texto_exacto)`, `registrar_resultado`; `PublicadorXFalso` para tests; no LLM en publisher; no tools de agente; no auto retries; no other social; test credenciales no se pasan a agentes.

- [x] **T-066. X Publisher: preflight de aprobación + integridad + cuenta + permisos.**
  - RF que cubre: RF-14.1, RF-14.2, RF-14.6.
  - Hecho cuando: `publicar_aprobado(borrador, aprobacion, publicador, restricciones, registro)` verifica `aprobacion_explicita`, `texto_aprobado == borrador.texto`, `hash_aprobado`, `version`, `cuenta_destino`, `aprobacion_vigente`, `contenido_actual_no_modificado`, `cuenta_actual == cuenta_destino`, `publicador.cuenta_destino == cuenta_destino`, permisos explícitos `verificar_permisos`, `x_credentials_present` sin imprimir valores, `restricciones_x`, `borrador.fuente_articulo_version`, `aprobacion.articulo_aprobado` si aplica; bloquea sin llamar `publicar_texto`; error claro; no fallback; test cada condición por separado.

- [x] **T-067. X Publisher: validar restricciones vigentes.**
  - RF que cubre: RF-13.2, RF-14.2.
  - Hecho cuando: `restricciones_x(texto, limite_caracteres, config)` verifica texto no vacío, límite inyectado, no truncar, no modificar, no añadir hashtags/links, no contenido extra, no invented links, restricciones de cuenta si provistas; `limite_caracteres` no se inventa; test con `limite=10`, `limite=None` + diagnóstico según contrato; ningún `strip()`, `truncate`, `replace`, `reformat`, `unicode normalize`, `lowercase`; test `texto=" hola "` se enviaría exacto si pasa restricciones.

- [x] **T-068. X Publisher: publicar exactamente el texto aprobado.**
  - RF que cubre: RF-14.1, RF-14.3, RF-14.5, RF-14.7.
  - Hecho cuando: `publicador.publicar_texto` recibe `aprobacion.texto_aprobado` idéntico; test instrumenta argumento recibido; no se añade prefijo, hashtag, link, imagen, recorte, newline, espacio, firma, emoji; no se envía `alternativa`; no se envía artículo completo; resultado `respuesta_real`; `id_publicacion` solo si X lo devuelve; `published_at` solo si X lo devuelve; `mensaje` no afirma éxito si no confirmado.

- [x] **T-069. X Publisher: prevención de duplicados.**
  - RF que cubre: RF-14.4, RF-14.5.
  - Hecho cuando: `registro_publicaciones` vive en memoria durante la sesión y usa una clave derivada de `cuenta + hash_aprobado`; si la clave ya está `publicado`, no llama `publicar_texto` y devuelve el resultado real previo, no un nuevo `id`; si está `publicando`, no reintenta; si está `indeterminado`, requiere verificación humana antes de reintentar; no usa ids inventados; test duplicado mismo texto, mismo hash, respuesta ambigua y dos `publicar_aprobado` consecutivos; no publicación automática ni persistencia adicional.

- [x] **T-070. X Publisher: no reintentos ciegos + resultado incierto.**
  - RF que cubre: RF-14.4, RF-14.7.
  - Hecho cuando: `publicar_texto` lanza `ResultadoIncierto`, timeout después de envío, respuesta incompleta, `2xx` sin confirmación, `500` tras posible envío, `id_publicacion=null`, `data=null`, `errors`, respuesta ambigua → `ResultadoPublicacion.estado="indeterminado"`, no `publicado`, no reintento, diagnóstico requiere comprobar X manualmente; error antes de envío → `estado="error"`, no `publicado`; test `intentos == 1`; no `retry`; no `sleep`; no reconstrucción de resultado.

- [x] **T-071. X Publisher: registro real + errores + no secretos.**
  - RF que cubre: RF-14.4, RF-14.5, RF-14.6, RF-14.7.
  - Hecho cuando: `ResultadoPublicacion` guarda respuesta real recortada sin campos sensibles, `id_publicacion` real, `cuenta`, `hash_aprobado`, `version`, `mensaje`, `diagnostico`, `timestamp`; errores `HTTP`, `auth`, `permiso`, `rate_limit`, `invalid_request`, `duplicado`, `red`, `respuesta_invalida`, `indeterminado` no se muestran como éxito; logs sanitizan `Authorization`, `Bearer`, `token`, `api_key`, `secret`, `password`, `client_secret`, `access_token`, `access_token_secret`, `bearer_token`, `X_BEARER_TOKEN`, `X_API_KEY`, `X_API_SECRET`, `GROQ_API_KEY`; no aparecen secretos en prompts/logs/resultado; test respuesta/error contiene token fake y output no lo incluye.

- [x] **T-072. `PublicadorXApi`: adaptador concreto con transporte inyectable.**
  - RF que cubre: RF-14.1–RF-14.7.
  - Hecho cuando: adapter implementa contrato contra X API v2 documentada (`GET /2/users/me`, `POST /2/tweets`, payload `{"text": texto_exacto}`) con credenciales desde entorno seguro leídas solo dentro del adapter, `X_BEARER_TOKEN`, `X_CUENTA_DESTINO`, `X_USER_ID` opcional; `timeout`; no retry; no logs de headers/tokens; `id_publicacion = respuesta.data.id` solo si presente; `id` no inventado; `cuenta_actual`, `verificar_permisos`, `publicacion_duplicada` verifican con X cuando hay credenciales o devuelven error no publicado; tests con transporte mock verifican request exacta, `Authorization` no se loguea, respuestas `data`, `errors`, incompletas, `401`, `403`, `429`, `500`, timeout ambiguo; **no se realiza publicación real**; verificación contra X real requiere credenciales/cuenta/permisos humanos y está marcada como pendiente, no como test automático.

- [x] **T-073. `PublicadorXFalso` + escenarios X Publisher completos.**
  - RF que cubre: RF-14.1–RF-14.7.
  - Hecho cuando: `pytest tests/test_x_publisher.py -q` pasa; test full `publicado`, `error`, `indeterminado`, `duplicado`, `no_aprobado`, `texto_modificado`, `cuenta_mala`, `sin_permisos`, `limite`, `resultado_incompleto`, `id_ausente`, `id_devuelto`, `secretos_no_logueados`, `sin_reintentos`; no hay publicaciones reales.

## Fase 8 — Flujo editorial controlado + Streamlit

- [x] **T-074. `FlujoEditorial`: transiciones controladas.**
  - RF que cubre: RF-1.1, RF-1.2, RF-5.5, RF-5.6, RF-7.3, RF-8.1, RF-9.2, RF-11.1, RF-12.3, RF-12.4, RF-13.3, RF-13.4, RF-14.1; plan §4.
  - Hecho cuando: `transicionar(estado, evento)` permite solo transiciones definidas; no se salta fase obligatoria; `error` registra fase + mensaje; test intentar `seleccion_pendiente→publicado`, `analisis_completado→borrador_x`, `revision_evidencias_pendiente→redaccion_en_proceso`, `articulo_aprobado_calidad→borrador_x`, `articulo_aprobado_calidad→x_aprobado`, `aprobacion_x_pendiente→publicado`, `x_aprobado→publicado` sin publicación previa; `revision_calidad_requiere_cambios→redaccion_en_proceso→revision_calidad_pendiente`; `revision_calidad_pendiente→revision_calidad_requiere_cambios→...→articulo_aprobado_calidad`; `revision_calidad_pendiente→articulo_aprobado_calidad` solo `APPROVED`; `articulo_aprobado_calidad→articulo_aprobado_humano→borrador_x`; `articulo_aprobado_humano` requiere aprobación humana explícita; `articulo_aprobado_calidad→articulo_aprobado_humano` no se infiere de Quality Reviewer; `borrador_x→aprobacion_x_pendiente→x_aprobado`; `x_aprobado→publicando→publicado` solo resultado confirmado; `publicando→error`; `error` no borra snapshot.

- [x] **T-075. `FlujoEditorial`: orquestación sin Streamlit.**
  - RF que cubre: RF-1..RF-14; RNF lógica separada.
  - Hecho cuando: `FlujoEditorial` no importa `streamlit`; métodos `cargar_dictionary`, `buscar`, `actualizar_inclusion`, `confirmar`, `analizar_individual`, `registrar_revision_humana`, `confirmar_evidencias`, `consolidar`, `redactar`, `revisar`, `aprobar_articulo`, `preparar_x`, `editar_x`, `aprobar_x`, `publicar`; todos validan gates; proveedor/publicador/fuentes/clock inyectables; `EstadoFlujoEditorial` serializable; test `pytest tests/test_flujo_editorial.py -q`.

- [x] **T-076. Test de integración completo con fakes.**
  - RF que cubre: RF-1..RF-14; plan §8.
  - Hecho cuando: test `Fuente JSON → Diccionario → Selección tags → Noticias → matching body → revisión inclusión → confirmación → Article Analyst individual → Human Evidence Check → confirmación humana → consolidación validada + append `tmp_path/data/analisis_historico.json` → News Editor → Quality Reviewer loop → aprobación humana editorial → Social Media Editor → aprobación humana exacta → X Publisher` pasa; `ProveedorFalso`, `PublicadorXFalso`, reloj controlado; no red; no APIs reales; no publicaciones reales; histórico previo preservado; `metadata.version=1`; `metadata.guardado_en`; `fecha_analisis`; conteos reales.

- [x] **T-077. Streamlit scaffolding + estado de sesión + errores.**
  - RF que cubre: RF-1.1, RF-1.3; RNF Streamlit.
  - Hecho cuando: `src/interfaz/streamlit_app.py` `st.set_page_config`, título español, estado inicial `seleccion_pendiente`, `FlujoEditorial` en `st.session_state`, errores `st.error` claros; no credenciales renderizadas; `streamlit run src/interfaz/streamlit_app.py` arranca con `ProveedorNoConfigurado` sin romper; test AppTest o unit session-state.

- [x] **T-078. UI tags + diccionario + consulta.**
  - RF que cubre: RF-1.1, RF-1.3, RF-2.1, RF-2.2, RF-2.3, RF-2.4, RF-2.5, RF-3.1.
  - Hecho cuando: carga dictionary externo al acceder; `st.multiselect` tags procedentes del dictionary; uno o varios; no `st.text_input` keyword libre; no título/tema obligatorio para matching; botón consultar; error dictionary no disponible/estructura invalid no muestra resultados; `total` no se usa para filtrar salvo contrato; test no entrada libre.

- [x] **T-079. UI matching + conteos + metadatos + diagnósticos.**
  - RF que cubre: RF-3.1–RF-3.9, RF-4.1–RF-4.5, RF-5.1, RF-5.4.
  - Hecho cuando: muestra tags seleccionados, por-tag, total único, por noticia `tag→termino`, titular, medio, fecha, URL, contenido `body`, otros metadatos disponibles; body inválido diagnóstico; noticia no duplicada; no añadir no candidata; test fixture.

- [x] **T-080. UI incluir/excluir + confirmar + snapshot.**
  - RF que cubre: RF-5.1–RF-5.6.
  - Hecho cuando: checkbox incluir/excluir por `indice_original`; `Confirmar selección` disabled si no hay incluidas; confirmar congela; candidatos excluidos no se pasan; no añadir; al confirmar muestra resumen; test excluir todo bloquea; source mutation no altera.

- [x] **T-081. UI Article Analyst individual.**
  - RF que cubre: RF-6.1–RF-6.5.
  - Hecho cuando: al confirmar no candidatas, ejecuta `analisis_individuales` una por noticia; progreso; muestra referencia original, contenido original disponible, claims, afirmaciones atribuidas, opiniones, incertidumbres, contradicciones; errores por noticia; no avanza con análisis incompleto.

- [x] **T-083. UI Consolidación + tema + diagnósticos + append-only.**
  - RF que cubre: RF-8.1–RF-8.6, RF-9.1–RF-9.12, RF-10.1–RF-10.8.
  - Hecho cuando: tras los análisis individuales, botón `Generar análisis consolidado`; `tema` sugerido + editable; diagnósticos `no evaluado`, `no disponible`, `no verificado`, `no evaluado`; output JSON preview; `Guardar` no duplica si no se vuelve a invocar; `metadata.version=1`; `guardado_en`; histórico append; error corrupto/no escritura no destruye; test con `tmp_path`.

- [x] **T-084. UI News Editor + Quality Reviewer.**
  - RF que cubre: RF-11, RF-12.
  - Hecho cuando: muestra `ArticuloEditorial`, findings, severity, required_changes, iterations, `max_iteraciones`; `REQUIRES_REVISION` vuelve a News Editor; `APPROVED` avanza a `articulo_aprobado_calidad` pero no publica; checkpoint `Aprobación humana editorial` requiere acción humana explícita antes de Social Media Editor; sin `APPROVED` + `aprobacion_editorial_humana`, no avanza; al límite `requiere_intervencion_humana`; human checkpoint no se confunde con Quality Reviewer; test.

- [x] **T-085. UI Social Media Editor + aprobación X.**
  - RF que cubre: RF-13.1–RF-13.5, RF-14.1–RF-14.3.
  - Hecho cuando: muestra `BorradorX`, `alternativa`, `hashtags`, `enlace`, `num_caracteres`, `limite_caracteres`, `version`, referencias; usuario edita; `num_caracteres` recalcula; `editar_x` invalida aprobación; `Confirmar aprobación del texto exacto` requiere checkbox `Aprobación humana explícita`; `cuenta_destino` seleccionada/confirmada; muestra texto exacto que se enviará; `Publicar en X` disabled si no `aprobacion_vigente`; test cualquier keystroke invalida.

- [x] **T-086. UI resultado real X + estados + errores.**
  - RF que cubre: RF-14.4, RF-14.5, RF-14.7.
  - Hecho cuando: `publicado` solo con resultado confirmado; `id_publicacion` mostrado solo si X lo devolvió; `indeterminado` pide verificación manual, no reintento; `error` no dice publicado; no false positives; no secretos; test `PublicadorXFalso` con `publicado/error/indeterminado/duplicado`.

- [x] **T-087. Streamlit tests.**
  - RF que cubre: RF-1..RF-14; RNF tests.
  - Hecho cuando: `pytest tests/test_streamlit_app.py -q` pasa; test AppTest verifica tags multiselect, no keyword, no title, phases gating, evidence block, X approval invalidation, result rendering; no real provider/X; no Internet; no secrets.

## Fase 9 — Aceptación, regresión y documentación final

- [x] **T-088. Tests de aceptación `spec §8`.**
  - RF que cubre: RF-1..RF-14; spec casos límite.
  - Hecho cuando: existe `tests/test_aceptacion.py` con un test por viñeta de `spec.md §8`; test checklist automático verifica todos; especialmente matching body-only, AND, intersección, dedup presentación, trazabilidad, case-insensitive no tildes, no semántico, body invalid, optional fields, tag sin términos, dictionary/source unavailable, inclusión/exclusión, no añadir, frozen, article individual, human block, unverified not facts, contradictions, JSON create/append/preserve/corrupt/atomic/no partial/no scores, News Editor, Quality Reviewer iteration, X no extra facts, X approval invalidation, X exactly approved, no duplicates/errors, no secrets.

- [x] **T-089. Cobertura RF sistemática.**
  - RF que cubre: RF-1.1–RF-14.7.
  - Hecho cuando: `tests/test_cobertura_rf.py` o script verifica cada `RF-n.m` de `spec.md` aparece en `tasks.md`, cada requisito tiene test asociado, no hay tasks sin RF, no hay checkbox task sin **Hecho cuando**; `pytest -q` pasa; no funcionalidades fuera de alcance.

- [x] **T-090. Prueba completa sin red + sin IA real + sin X real + sin secretos.**
  - RF que cubre: RF-1.3, RF-10.5, RF-14.6, RF-14.7; RNF tests.
  - Hecho cuando: `pytest -q` pasa con `PYTEST_DISABLE_NETWORK=1`, env secretos falsos; test socket guard o monkeypatch `urlopen/requests/httpx` bloquea red; `ProveedorFalso`; `PublicadorXFalso`; no llamadas reales; no logs con secrets; no `data/analisis_historico.json` real modificado por tests; tests usan `tmp_path`.

- [x] **T-091. Smoke test Streamlit + CLI + instrucciones de ejecución.**
  - RF que cubre: RNF interfaz Streamlit; RF-1..RF-14 integración.
  - Hecho cuando: `streamlit run src/interfaz/streamlit_app.py` arranca sin provider; `docs/ejecucion.md` documenta `.venv`, `pip install -e .[dev]`, `pytest -q`, `streamlit run`, variables env sin valores, `ProveedorNoConfigurado`, `ProveedorFalso` para pruebas, X no configurado, `data/analisis_historico.json`, `metadata.version=1`, append-only, no scraping, no publicación automática.

- [x] **T-092. Revisión final contra spec + plan + constitución.**
  - RF que cubre: RF-1..RF-14; RNF; spec §10; plan §10.
  - Hecho cuando: checklist verifica puntos de finalización `spec §10` y `plan §10`; no se añadió scope; no se inventó contrato; no cambios a datos históricos reales; docs actualizados si cambió contrato; `git diff` muestra solo `specs/001-x-mvp/tasks.md` + docs/code esperados; `pytest -q` verde.

## Dudas documentadas / decisiones no inventadas

- [x] **T-093. Registrar proveedor concreto pendiente si no está aprobado.**
  - RF que cubre: RF-6, RF-8, RF-11, RF-12, RF-13; `modelo_usado`.
  - Hecho cuando: `docs/dudas.md` registra que `spec` no fija proveedor/modelo concreto; no se inventa proveedor, `modelo_usado`, API shape, temperatura ni credenciales; `ProveedorNoConfigurado` + `ProveedorFalso` + contrato permiten conectar proveedor real; `modelo_usado=null` + diagnóstico hasta conocer modelo real; `GROQ_API_KEY` histórica no se usa sin decisión; Quality/News/Social no dependen de OpenCode/Codex.

- [x] **T-094. Registrar límite actual de X + cuenta + permisos pendientes sin inventar.**
  - RF que cubre: RF-13.2, RF-14.2.
  - Hecho cuando: `docs/dudas.md` registra que el `spec` exige checks vigentes pero no da `limite_caracteres`, `cuenta_destino`, scopes, tier, tipo de auth ni endpoint verificado con credenciales; código inyecta `limite_caracteres`, no hardcodea límite inventado; tests usan límite arbitrario solo para verificar lógica; publicación real requiere verificación humana contra X; no se inventa `x.com` link, hashtag, imagen ni `id`.
