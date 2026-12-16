# ObjectiveView

ObjectiveView es una aplicación web basada en Streamlit para analizar cómo distintos medios cubren un mismo tema. Utiliza noticias obtenidas de un feed JSON y modelos de inteligencia artificial para elaborar un análisis comparativo.

El propósito es facilitar la lectura comparada de la cobertura informativa mediante una síntesis periodística trazable. El análisis generado por IA debe tratarse como una ayuda para el análisis, no como una verificación independiente de los hechos.

## Comandos basicos

Ese comando ya la incluye:
```shell
./scripts/run_newsletter_pipeline.sh \
  --agent daily-news-editor \
  --toon-url "https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_24h.toon" \
  --opencode-timeout-seconds 1800 \
  --model "Openai GPT oss 120b" \
  --delay-seconds 60 \
  --force \
  --instagram \
  --push
```

Opciones útiles de Instagram en el pipeline:
```shell
./scripts/run_newsletter_pipeline.sh --html Newsletters/data/2026-12-14-13-28.html --skip-generation --instagram-dry-run
./scripts/run_newsletter_pipeline.sh --html Newsletters/data/2026-12-14-13-28.html --skip-generation --instagram
```

Para ejecutarla manualmente (solo Instagram, sin regenerar newsletter/análisis):
``` shell
python -m src.instagram.publicar_instagram --dry-run   # ver qué publicaría
python -m src.instagram.publicar_instagram             # publicar pendientes
```

## Qué permite hacer

- Cargar noticias desde una URL que devuelve JSON.
- Consultar un diccionario de etiquetas (tags).
- Buscar noticias por una o varias etiquetas y, opcionalmente, por palabras del título.
- Revisar cada noticia, abrir su URL original y desplegar el cuerpo antes de seleccionarla.
- Añadir contexto opcional para orientar el análisis de la IA.
- Definir el tema que se quiere estudiar.
- Elegir un proveedor y un modelo de IA compatible.
- Analizar hasta 30 noticias seleccionadas entre los resultados.
- Consultar una síntesis estructurada, las estadísticas y los artículos agrupados por medio.
- Descargar el resultado del análisis en formato JSON.
- Consultar, exportar y eliminar análisis del histórico local.
- Publicar automáticamente en Instagram los artículos nuevos analizados (una publicación por artículo), usando la imagen del periódico y un pie con resumen breve + enlace al artículo en `https://elpanoramax.com/analisis/<slug>/`.
- Añadir hashtags al final de cada noticia en la app: usa los `tags` de la noticia y, si no tiene, busca coincidencias en el `body` usando el diccionario de tags.

Los proveedores implementados en el código actual son Gemini y Groq. La arquitectura separa los adaptadores de proveedor para facilitar la incorporación futura de otros servicios.

## Requisitos

- Python instalado.
- Acceso a Internet para consultar el feed de noticias y las APIs de IA.
- Una clave API válida para el proveedor que se vaya a utilizar.
- Las dependencias indicadas en `requirements.txt`.

No se presupone una versión concreta de Python en esta documentación: utiliza una versión compatible con las dependencias del proyecto.

## Estructura del proyecto

```text
ObjectiveView/
├── config/
│   └── .env
├── data/
│   └── analisis_noticias.json
├── docs/
│   └── constitution.md
├── src/
│   ├── providers/
│   │   ├── common.py
│   │   ├── gemini.py
│   │   ├── groq.py
│   │   ├── http.py
│   │   └── modelos.py
│   ├── instagram/
│   │   ├── __init__.py
│   │   ├── hashtags.py
│   │   ├── publicar_instagram.py
│   │   └── publishing.py
│   ├── app.py
│   ├── procesar_newsletter.py
│   ├── publicar_instagram.py   # shim de compatibilidad
│   ├── topic.py
│   ├── utils.py
│   └── visualization_utils.py
├── scripts/
│   └── run_newsletter_pipeline.sh
├── tests/
├── AGENTS.md
├── README.md
└── requirements.txt
```

`config/.env` contiene la configuración local y no debe subirse al repositorio. `data/analisis_noticias.json` almacena el histórico de análisis; el `id` de cada análisis es el MD5 de `fecha_analisis`.


## Configuración

Crea el archivo `config/.env` si todavía no existe:

```dotenv
NEWS_JSON_URL=https://example.com/noticias.json
TAGS_JSON_URL=https://example.com/tags.json

GEMINI_API_KEY=tu_clave_de_gemini
GROQ_API_KEY=tu_clave_de_groq

# Publicación automática en Instagram (Graph API)
INSTAGRAM_ACCESS_TOKEN=tu_token_de_instagram
INSTAGRAM_USER_ID=tu_id_de_usuario_profesional
META_APP_ID=tu_app_id
META_APP_SECRET=tu_app_secret
```

Sustituye las URLs de ejemplo por las direcciones reales de tus recursos JSON y añade las claves de los proveedores que quieras utilizar.

Variables:

| Variable | Obligatoria | Descripción |
|---|---:|---|
| `NEWS_JSON_URL` | Para la app/CLI JSON | URL del feed JSON de noticias. |
| `NEWS_TOON_URL` | Para newsletter/orquestador TOON | URL del corpus TOON de noticias (recomendado para el flujo automático de newsletter). |
| `TAGS_JSON_URL` | No | URL del diccionario JSON de tags. Si no se define, la aplicación utiliza la URL predeterminada configurada en `src/utils.py`. |
| `GEMINI_API_KEY` | Según proveedor | Clave de acceso a Gemini. |
| `GROQ_API_KEY` | Según proveedor | Clave de acceso a Groq. |
| `INSTAGRAM_ACCESS_TOKEN` | Para publicar en Instagram | Token de acceso de Instagram Graph API (cuenta profesional). |
| `INSTAGRAM_USER_ID` | Para publicar en Instagram | ID del usuario profesional de Instagram. |
| `META_APP_ID` | Configuración OAuth/app | ID de la app de Meta (necesario para configurar/renovar acceso). |
| `META_APP_SECRET` | Configuración OAuth/app | Secreto de la app de Meta (necesario para configurar/renovar acceso). |

No escribas claves reales en este documento, en el código fuente ni en archivos versionados. Comprueba que `config/.env` está excluido de Git.

## Instalacion y ejecucion de la aplicación

Con el entorno virtual activado:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run src/app.py
```

Streamlit mostrará en la terminal la dirección local desde la que puedes abrir la aplicación en el navegador.

## Uso

1. Abre la aplicación.
2. Selecciona uno o varios tags relacionados con el asunto que quieres investigar o busca por una palabra/frase del título.
3. Revisa las noticias encontradas: puedes abrir la fuente y desplegar el cuerpo; marca las que quieras incluir. Los resultados por título se pueden seleccionar aunque no tengan los tags elegidos.
4. Escribe un título descriptivo para el tema y, si lo necesitas, añade contexto para orientar el resumen.
5. Selecciona un modelo de IA que permita generar análisis.
6. Ejecuta el análisis con un máximo de 30 noticias seleccionadas.
7. Revisa la síntesis, las estadísticas y los artículos agrupados por medio.
8. Descarga el análisis en JSON si necesitas conservar una copia independiente.

El filtrado por tags exige que una noticia coincida con todos los tags seleccionados. La búsqueda por título se combina con esos resultados y permite incluir noticias sin coincidencia de tags.

### Análisis por IDs (sin interfaz gráfica)

También puedes generar el mismo análisis pasando los IDs de las noticias por parámetro. Solo se admite el campo `id` de cada noticia (no se usa `url` como identificador).

```bash
python -m src.analisis_por_ids \
  --ids 123 456 789 \
  --tema "Tema a analizar" \
  --modelo "Gemini 3.8 Flash" \
  --tags economia politica \
  --contexto-adicional "Prioriza la evolución durante 2026."
```

El comando imprime por salida estándar un JSON con el análisis (misma estructura que la GUI). Por defecto **no guarda** en el histórico; para guardarlo hay que indicarlo explícitamente:

```bash
python -m src.analisis_por_ids --ids 123 456 --tema "Tema" --modelo "Gemini 3.8 Flash" --guardar
```

La selección por IDs respeta el límite máximo de 30 noticias y falla con error si algún ID no existe en el feed.

### Newsletter diario (flujo por noticia)

Este flujo genera el HTML del newsletter con OpenCode (agente coordinador `daily-news-editor`) y después crea **un análisis JSON por noticia** (destacada + España + Internacional).

#### Prerrequisitos

- `config/.env` con:
  - `NEWS_TOON_URL=...` (corpus TOON)
  - `GROQ_API_KEY=...` (para el análisis con Groq)
- OpenCode instalado (`opencode` en PATH).
- Dependencias Python instaladas (`pip install -r requirements.txt`).

#### Ejecutar todo (recomendado)

Desde la raíz del repo:

```bash
./scripts/run_newsletter_pipeline.sh
```

Esto hace:
- genera el HTML con OpenCode usando el agente coordinador `daily-news-editor` (desde `Newsletters/`),
- guarda el HTML en `Newsletters/data/YYYY-MM-DD-HH-MM.html` (hora Europe/Madrid),
- postprocesa el HTML: 1 análisis por noticia, validando IDs contra el TOON,
- espera 60s entre llamadas al modelo por defecto (evita rate limits),
- omite noticias ya analizadas (reanudable),
- limpia análisis con más de 7 días,
- publica automáticamente en Instagram los artículos pendientes (una publicación por artículo),
- hace `git add/commit` (y `push` opcional) solo de `data/analisis_noticias.json`.

#### Variantes útiles

```bash
# Flujo completo y además commit + push
./scripts/run_newsletter_pipeline.sh --push

# Solo postprocesar un HTML ya generado (no llama a OpenCode)
./scripts/run_newsletter_pipeline.sh --skip-generation --html Newsletters/data/2026-12-14-13-28.html

# Cambiar modelo / delay
./scripts/run_newsletter_pipeline.sh --model "Openai GPT oss 120b" --delay-seconds 60

# Ajustar timeout de OpenCode (si se queda colgado / deja procesos en background)
./scripts/run_newsletter_pipeline.sh --opencode-timeout-seconds 1800

# Ver qué ejecutaría sin hacerlo
./scripts/run_newsletter_pipeline.sh --dry-run
```

#### Ejecución manual (paso a paso)

1. Genera el HTML con Claude Code/OpenCode (agente `daily-news-editor`) en `Newsletters/data/YYYY-MM-DD-HH-MM.html`. Cada noticia (incluida la destacada) debe llevar atributos `data-section`, `data-news-id`, `data-news-title`, `data-news-url` y `data-source-ids`.
2. Postprocesa para crear **un análisis por noticia** en el histórico:

```bash
python -m src.procesar_newsletter \
  --html Newsletters/data/2026-12-14-13-28.html \
  --modelo "Openai GPT oss 120b" \
  --delay-seconds 60
```

Requiere `NEWS_TOON_URL` configurada. Con `--push` hace commit y push **solo** de `data/analisis_noticias.json` (no añade el HTML). El proceso es reanudable: omite noticias ya analizadas y espera 60s entre llamadas al modelo por defecto.

### Publicación automática en Instagram

Al finalizar el postproceso del newsletter, la aplicación publica automáticamente en Instagram los análisis pendientes del histórico (`data/analisis_noticias.json`):

- **Una publicación por artículo/análisis**.
- Usa la **URL de imagen original del periódico** como `image_url` (no descarga ni sube la imagen).
- El pie de foto incluye el titular, **un párrafo muy resumido** de la noticia y el enlace al permalink del artículo en El Panoramax (`https://elpanoramax.com/analisis/<slug>/`, derivado del titular).
- Evita duplicados: si un registro ya tiene `instagram.estado = "publicado"` con `media_id`, no se vuelve a publicar.
- Si falta la imagen o Instagram rechaza la URL, se registra el error en el JSON y continúa con el siguiente artículo.
- El estado de publicación se guarda en el propio `data/analisis_noticias.json`.

También se puede ejecutar manualmente:

```bash
# Ver qué se publicaría (sin llamar a Instagram)
python -m src.publicar_instagram --dry-run

# Publicar pendientes
python -m src.publicar_instagram
```

Notas:
- Requiere una cuenta de Instagram profesional y credenciales de Instagram Graph API (`INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID`).
- La API de Instagram necesita que la imagen sea una URL pública HTTPS accesible por Meta; algunas URLs de periódicos pueden fallar.
- El enlace en el pie de foto no suele ser clicable en publicaciones normales de Instagram.

### Guardado en el histórico

La generación del análisis y su persistencia son acciones separadas. Después de generar el análisis, revisa el resultado y pulsa **Guardar análisis** para incorporarlo al histórico.

- Los análisis nuevos se insertan al principio de `data/analisis_noticias.json`.
- Si ya existe un análisis con el mismo tema (sin distinguir mayúsculas/minúsculas ni espacios exteriores), se actualiza y se mueve al principio.
- El histórico se escribe de forma atómica para reducir el riesgo de dejar un archivo incompleto.
- Si el JSON está corrupto o tiene un formato inesperado, la aplicación comunica el error en lugar de tratarlo como un histórico vacío.
- Al migrar desde `analisis_historico.json`, el archivo antiguo se archiva como `analisis_historico.json.bak` (o con sufijo numerado si ya existe un respaldo). Si están presentes ambos archivos, se mantienen los registros del nuevo y se incorporan los temas que falten del antiguo. La migración se realiza una sola vez para que los análisis eliminados no reaparezcan.

## Datos y formato

El feed de noticias debe devolver un array JSON. Cada noticia utiliza, al menos, los campos siguientes:

```json
{
  "newspaper": "Nombre del medio",
  "title": "Título de la noticia",
  "url": "https://example.com/noticia",
  "date": "2026-12-10T10:30:00Z",
  "tags": ["política", "economía"],
  "body": "Texto de la noticia"
}
```

El texto puede estar en `body` o en `content`. El código utiliza también `newspaper`, `title`, `url`, `date` y `tags`.

La IA devuelve únicamente una síntesis estructurada (entre 500 y 800 palabras cuando las fuentes lo permiten), con encabezados en texto plano y sin Markdown. La aplicación separa localmente Contexto, Desarrollo, Cronología, Situación actual, Perspectivas informativas y Cuestiones pendientes en `secciones`, sin otra llamada a la IA. El tema, la fecha del análisis, los recuentos y la agrupación de artículos y URLs por medio también se calculan localmente.

El histórico es un array JSON de análisis. El nombre previsto es:

```text
data/analisis_noticias.json
```

Los registros históricos anteriores pueden tener campos distintos. Deben conservarse durante cualquier migración.

## Proveedores y modelos

La integración está organizada en `src/providers/`:

- `common.py`: prepara el contexto, construye el prompt común, normaliza el texto de síntesis y separa sus apartados localmente; también añade el tema, la fecha, las estadísticas y los artículos por medio.
- `gemini.py`: adaptador de Gemini.
- `groq.py`: adaptador de Groq.
- `http.py`: peticiones HTTP, timeout y reintentos.
- `modelos.py`: catálogo de modelos disponibles y sus capacidades.
- `__init__.py`: interfaz de acceso a los proveedores desde la aplicación.

Para añadir otro proveedor, implementa un adaptador compatible con el contrato común, registra sus modelos y evita introducir dependencias específicas del proveedor en `app.py`.

No todos los modelos disponibles tienen capacidad de generación. Los modelos de clasificación, como Prompt Guard, no deben seleccionarse para generar análisis.

## Pruebas

Ejecuta las pruebas desde la raíz del proyecto:

Instala `pytest` si todavía no está disponible en el entorno:

```bash
python -m pip install pytest
python -m pytest
```

Las pruebas de persistencia deben utilizar archivos temporales y no modificar `data/analisis_noticias.json`.

## Consideraciones

- La calidad del análisis depende de la actualidad, integridad y diversidad de las noticias recibidas.
- Un resumen generado por IA puede contener errores. Contrasta los puntos relevantes con las fuentes originales.
- Una divergencia de cobertura no implica necesariamente que un medio haya publicado información falsa.
- Las omisiones identificadas por el modelo son hipótesis de análisis que deben revisarse con las fuentes.
- Los límites de uso, disponibilidad y coste dependen del proveedor y del modelo seleccionado.
- No compartas las claves API ni publiques el archivo `config/.env`.

## Desarrollo

Las instrucciones para agentes de programación, arquitectura, contratos de datos, persistencia, compatibilidad histórica y pruebas están en [`AGENTS.md`](AGENTS.md).

Los principios generales del proyecto se encuentran en [`docs/constitution.md`](docs/constitution.md).
