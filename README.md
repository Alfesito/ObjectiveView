# El Panorama

**El Panorama** es una plataforma local de inteligencia periodística desarrollada en Python. Su objetivo es reunir noticias de distintos medios sobre un mismo acontecimiento, contrastar la información disponible y generar resúmenes objetivos con referencias a los artículos originales.

## Qué hará

- Buscar noticias nuevas en las fuentes configuradas cada 60 minutos.
- Eliminar duplicados y agrupar artículos por acontecimiento.
- Analizar individualmente los artículos y extraer hechos, fechas, cifras, declaraciones y fuentes.
- Contrastar coincidencias y discrepancias entre medios.
- Generar resúmenes objetivos en español, conservando las referencias originales.
- Preparar borradores adaptados a X e Instagram.
- Permitir revisar, editar, aprobar o rechazar cada resumen y publicación desde la interfaz.
- Publicar únicamente después de una aprobación humana explícita.

## Arquitectura prevista

- **Python + Streamlit:** aplicación web y panel editorial.
- **LangGraph:** coordinación de agentes y workflows recuperables.
- **SQLite:** artículos, análisis, resúmenes, aprobaciones y publicaciones.
- **Pydantic:** contratos y validación de datos.
- **Skills Markdown:** metodología de extracción, contraste, redacción y control de calidad.
- **MCP:** integración controlada con herramientas de publicación.
- **OpenCode:** entorno de desarrollo y experimentación con agentes, prompts y skills.
- **Modelos intercambiables:** proveedores API y modelos locales, según calidad, coste y disponibilidad.

## Modo de funcionamiento

El sistema se ejecuta de forma supervisada. Los agentes pueden recopilar, analizar y preparar contenido automáticamente, pero no pueden publicar por su cuenta. La aprobación del resumen y la aprobación de cada publicación son decisiones independientes.

El ordenador debe permanecer encendido y conectado para ejecutar las búsquedas programadas.

## Documentación

- [`AGENTS.md`](AGENTS.md): instrucciones y principios para agentes de desarrollo.
- [`architecture.md`](architecture.md): arquitectura técnica, agentes, workflows, skills, MCP, persistencia y plan de implementación.

## Estado

**Diseño y planificación del MVP.** La arquitectura está definida; las integraciones, workflows y servicios descritos deberán implementarse y probarse antes de considerarse operativos.
