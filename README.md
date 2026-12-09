# ObjectiveView

Configura las claves del proveedor que vayas a utilizar en `config/.env`:

```env
GROQ_API_KEY=...
GEMINI_API_KEY=...
NEWS_JSON_URL=https://.../noticias.json
```

`NEWS_JSON_URL` debe apuntar a la URL pública del feed JSON de noticias. La
aplicación la necesita para cargar los artículos; no hay una URL predeterminada.

Ejecuta la aplicación desde la raíz del repositorio:

``` shell
cd /Users/andresalfarofernandez/DocumentosPC/VisualStudio_code/ObjectiveView
set -a && source config/.env && set +a
.venv/bin/python -m streamlit run src/app.py
```

Los adaptadores de IA están en `src/providers/`, uno por proveedor. El catálogo
de modelos y sus IDs está centralizado en `src/providers/modelos.py`. Para
incorporar otra API, crea un adaptador que implemente `analizar(...)`, añade sus
modelos al catálogo y regístralo en `src/providers/__init__.py`.

Los modelos Prompt Guard de Groq son clasificadores y aparecen deshabilitados
para el análisis: no generan el resumen TOON que necesita la aplicación.

## Ejecucion de la app
``` shell
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m streamlit run src/app.py
```