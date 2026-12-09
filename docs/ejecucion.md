# Ejecución

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev,ui,llm]'
pytest -q
ollama pull qwen2.5:1.5b
streamlit run src/interfaz/streamlit_app.py
```

Antes de ejecutar la aplicación instala Ollama y asegúrate de que está activo:

```bash
ollama serve
```

La aplicación usa las URLs externas definidas en la especificación. Se pueden
sobrescribir `NEWS_JSON_URL`, `TAGS_JSON_URL`, `OLLAMA_HOST`, `OLLAMA_MODEL`,
`OLLAMA_TEMPERATURE`, `OLLAMA_TIMEOUT`, `OLLAMA_NUM_CTX` y
`OLLAMA_NUM_PREDICT`.

La suite rápida usa dobles deterministas. La prueba contra el servicio real es
opt-in:

```bash
RUN_OLLAMA_TESTS=1 OLLAMA_MODEL=qwen2.5:1.5b \
pytest -q tests/test_ollama_integracion.py
```

El
histórico se guarda en
`data/analisis_historico.json` mediante append-only con `metadata.version=1`.
No hay scraping, publicación programada, X ni redes sociales.
