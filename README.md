# Objective View

## Descripción

Objective View es una aplicación web responsiva desarrollada en Python para analizar noticias procedentes de diferentes medios y generar artículos periodísticos de calidad mediante Ollama.

El usuario selecciona manualmente varios artículos sobre un mismo tema. El sistema analiza su contenido, permite validar las evidencias y genera una noticia unificada con un estilo periodístico natural, neutral y riguroso.

El resultado del MVP es el análisis consolidado y el artículo revisado. La publicación
en X y cualquier red social quedan fuera de este alcance.

## Objetivo del MVP

Construir un flujo editorial asistido por IA que combine automatización y supervisión humana.

### Flujo principal

1. Selección manual de artículos desde la aplicación.
2. Selección de uno o varios tags con coincidencia AND sobre `body`, noticias de menos de 24 horas y título editorial opcional.
3. Análisis individual mediante Article Analyst.
4. Consolidación con análisis individuales.
5. Redacción mediante News Editor.
6. Revisión humana del artículo y del análisis consolidado.
7. Confirmación humana del resultado editorial.
8. Persistencia del análisis consolidado en JSON.

El LLM recibe de cada noticia únicamente `title`, `subtitle` y `body`. Python
construye el JSON histórico mínimo: fecha, conteos, cobertura, tags, metadatos y
referencias. `articulos_analizados` contiene únicamente `id` y `url`.

## Agentes del MVP

| Agente | Responsabilidad |
|---|---|
| Article Analyst | Analizar individualmente los artículos. |
| News Editor | Elaborar la noticia final. |
| Revisión humana | Revisar el análisis, las evidencias y el artículo antes de confirmar. |
No hay una fase separada de validación de evidencias. Ollama propone salidas
estructuradas; el orquestador controla las transiciones y la persona revisa el
resultado final antes de confirmarlo.

## Tecnologías

- Python.
- Streamlit.
- Ollama.
- Pydantic.
- Proveedores de modelos de lenguaje intercambiables.
- pytest.

## Principios del proyecto

- Neutralidad periodística.
- Trazabilidad de las fuentes.
- Separación entre hechos y opiniones.
- No inventar información.
- Supervisión humana de las decisiones editoriales.
- Calidad y naturalidad de la redacción.
- Seguridad en el tratamiento de credenciales.

## Fuera del MVP

No se incluyen la búsqueda automática de noticias, clasificación automática de temas,
verificación autónoma de evidencias, publicación en X, integración con redes sociales,
scraping ni envío automático de noticias.

## Documentación

- `AGENTS.md`: instrucciones y principios de desarrollo.
- `docs/ollama.md`: instalación, configuración y contratos del cliente Ollama.
- `docs/rendimiento-ollama.md`: plan de medición y optimización para equipos con memoria limitada.
