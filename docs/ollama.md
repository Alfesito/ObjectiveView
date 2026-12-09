# Ollama y contratos LLM

## Configuración

La aplicación usa el cliente oficial de Python de Ollama:

```bash
ollama serve
ollama pull qwen2.5:1.5b
```

Variables disponibles:

```text
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen2.5:1.5b
OLLAMA_TEMPERATURE=0
OLLAMA_TIMEOUT=300
```

Opciones de rendimiento:

```text
OLLAMA_NUM_CTX=8192
OLLAMA_NUM_PREDICT=2048
OLLAMA_KEEP_ALIVE=5m
```

`OLLAMA_NUM_CTX` limita el contexto enviado al modelo; el valor inicial de la
aplicación es `8192` para admitir noticias largas sin truncar el `body`.
`OLLAMA_NUM_PREDICT` limita los tokens generados y evita respuestas que se
prolonguen indefinidamente. No se debe truncar silenciosamente el `body`.
`OLLAMA_KEEP_ALIVE` mantiene el modelo cargado entre llamadas; usar
`0` libera memoria después de cada ejecución, a costa de mayor latencia en la
siguiente llamada.

## Contrato

`src/proveedores/ollama_cliente.py` centraliza las llamadas. Cada agente entrega
un modelo Pydantic de `src/modelos/contratos_llm.py`; el cliente envía su JSON
Schema a Ollama y valida la respuesta antes de devolverla.

### División de responsabilidades

Cada noticia se envía al LLM únicamente como:

```json
{"title": "...", "subtitle": "...", "body": "..."}
```

La consolidación devuelve solo `resumen_objetivo`, `analisis_5w1h`,
`puntos_comunes` y `divergencias`. `analisis_5w1h` usa siempre las claves
`que`, `quien`, `cuando`, `donde`, `por_que` y `como`; nunca nombres de actores
como claves. Python añade `fecha_analisis`, conteos, cobertura por medio
(únicamente `articulos`), tags, metadatos y referencias mínimas. El
campo `articulos_analizados` solo contiene objetos `{ "id": "...", "url": "..." }`.
No se guardan en el histórico análisis individuales, evidencias, diagnósticos,
sesgo, sentimiento ni incertidumbres.

Los agentes no llaman directamente a Ollama. Para pruebas se usa
`ProveedorFalso` o un cliente falso con una respuesta preparada. Ninguna prueba
requiere que el servidor Ollama esté activo.

## Flujo

`EditorialOrchestrator` controla las transiciones. Ollama no decide qué fase se
ejecuta. La persona debe revisar evidencias y confirmar el análisis y el artículo
antes de guardar `data/analisis_historico.json`.

No se implementan X, Social Media Editor ni publicaciones.

## Rendimiento

El pipeline se ejecuta secuencialmente. Primero se analiza cada noticia de forma
independiente; después se consolidan únicamente los resultados y evidencias
necesarios. No se ejecutan análisis repetidos por un rerender de Streamlit.
Consultar `docs/rendimiento-ollama.md` antes de cambiar de modelo o aumentar el
contexto.
