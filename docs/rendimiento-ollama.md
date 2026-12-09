# Plan de rendimiento y calidad para Ollama

## Diagnóstico de referencia

El entorno de referencia es un MacBook Air con chip Apple M1, 8 núcleos lógicos
y 16 GB de memoria física. El modelo ligero recomendado es
`qwen2.5:1.5b`, de aproximadamente 1 GB. Si quedan unos 9 GB
disponibles durante la ejecución, el objetivo es evitar swapping y mantener
contextos pequeños pero completos.

La lentitud puede proceder de cuatro fuentes:

1. Inferencia del modelo.
2. Contexto excesivamente grande.
3. Repetición de fases causada por rerenders de Streamlit.
4. Repetición de fases durante rerenders de Streamlit.

No se debe cambiar el modelo antes de distinguir estas causas.

## Fase 1: medición

Medir con una selección congelada de una noticia y después con varias:

```bash
ollama ps
pytest -q
```

Registrar para cada fase:

| Fase | Inicio | Fin | Duración | Tamaño del contexto | Resultado |
|---|---:|---:|---:|---:|---|
| Article Analyst | | | | | |
| Consolidator | | | | | |
| News Editor | | | | | |
| Revisión humana | | | | | |

Durante la ejecución se observará `ollama ps` para detectar carga parcial,
reutilización del modelo y presión de memoria.

## Fase 2: optimizaciones seguras

Orden recomendado:

1. Reutilizar resultados de Article Analyst en `st.session_state`.
2. Evitar llamadas automáticas al modelo durante un rerender.
3. Enviar al Article Analyst solo la noticia necesaria y sus metadatos de
   trazabilidad.
4. Enviar al Consolidator los análisis, evidencias y referencias sin duplicar
   el `body` completo varias veces.
5. Enviar al News Editor el análisis consolidado y las evidencias relevantes.
6. Presentar el artículo y sus fuentes a la revisión humana.
7. Configurar `temperature=0`.
8. Empezar con `num_ctx=8192` para admitir los `body` largos de la fuente y
   aumentar solo si el contenido no cabe completo.
9. Mantener ejecución secuencial hasta demostrar que la concurrencia mejora el
    tiempo sin aumentar memoria ni mezclar contextos.

No se truncará el `body` de forma silenciosa. Si no cabe en el contexto, la
ejecución debe detenerse con un diagnóstico visible o aplicar una estrategia
documentada y validada por la persona.

### Contrato mínimo de salida

Ollama no genera el JSON histórico completo. El consolidator solo devuelve
síntesis, 5W+1H, puntos comunes y divergencias. Python calcula
fecha, conteos, distribución por medio, cobertura por medio sin porcentajes, referencias y metadatos a
partir de la selección congelada. Las URLs no se envían al modelo.

### Skills runtime compactas

`.agents/skills/article-analysis/SKILL.md` y
`.agents/skills/news-writing/SKILL.md` conservan la documentación editorial
completa. El runtime no envía a Ollama el documento completo: utiliza una versión
sintetizada de `src/agentes/prompts_runtime.py`, conservando accuracy, neutralidad,
atribución, contradicciones, incertidumbres, estructura y contrato de salida.
El objetivo es reducir tokens sin eliminar requisitos factuales.

## Fase 3: comparación de modelos

Primero se medirá `qwen2.5:1.5b`, que es el modelo ligero recomendado. Solo
después se compararán modelos alternativos con las mismas fixtures:

- Tiempo total y tiempo por fase.
- Memoria observada en `ollama ps`.
- Hechos inventados.
- Atribuciones incorrectas.
- Omisiones.
- Contradicciones ocultas.
- Calidad del español.
- Cumplimiento del contrato Pydantic.

Un modelo más rápido no se aceptará si empeora la fidelidad factual o produce
más respuestas inválidas.

## Configuración inicial recomendada

```text
OLLAMA_MODEL=qwen2.5:1.5b
OLLAMA_TEMPERATURE=0
OLLAMA_NUM_CTX=8192
OLLAMA_NUM_PREDICT=2048
OLLAMA_KEEP_ALIVE=5m
OLLAMA_TIMEOUT=300
```

Si la memoria es insuficiente:

```text
OLLAMA_KEEP_ALIVE=0
```

Esto libera el modelo después de cada ejecución, pero puede aumentar la
latencia de la siguiente llamada.

## Criterios de aceptación

Una optimización es válida cuando reduce el tiempo sin repetir fases, no provoca
swapping, conserva referencias y evidencias, mantiene la validación Pydantic, no
cambia la selección congelada, no convierte incertidumbres en hechos y mantiene
las pruebas sin Ollama real ni Internet.
