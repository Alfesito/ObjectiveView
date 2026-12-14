# Daily News Intelligence para OpenCode

Paquete de configuración para convertir la skill `daily-news-intelligence` en un flujo coordinado con un agente editorial principal y un revisor independiente.

## Uso en ObjectiveView (flujo por noticia)

1. **Generar HTML con Claude Code/OpenCode** (agente `daily-news-editor`, skill `daily-news-intelligence`):
   - Usa el TOON de `NEWS_TOON_URL`.
   - Guarda el HTML en `Newsletters/data/YYYY-MM-DD-HH-MM.html` (sobrescribe si existe).
   - Cada noticia (incluida la destacada) debe incluir atributos: `data-section`, `data-news-id`, `data-news-title`, `data-news-url`, `data-source-ids`.

2. **Postprocesar en Python** (valida IDs, crea **un análisis por noticia**, limpia >7 días, commit/push opcional):

```bash
python -m src.procesar_newsletter \
  --html Newsletters/data/2026-12-14-13-28.html \
  --modelo "Openai GPT oss 120b" \
  --delay-seconds 60
```

Con push:

```bash
python -m src.procesar_newsletter \
  --html Newsletters/data/2026-12-14-13-28.html \
  --modelo "Openai GPT oss 120b" \
  --delay-seconds 60 \
  --push
```

3. **Automatizar todo el flujo** (genera HTML con OpenCode y luego postprocesa):

```bash
./scripts/run_newsletter_pipeline.sh
```

El script usa por defecto el agente `daily-news-editor`, modelo `Openai GPT oss 120b` y delay de 60s entre llamadas. Puedes ajustar variables por entorno o flags (ver `--help`).

## Notas

- El análisis se genera **por noticia** (destacada + España + Internacional). Si hay 1 destacada, 2 de España y 3 de Internacional, se generan 6 análisis.
- El postprocesador es reanudable: omite noticias cuyo análisis ya exista (misma clave de newsletter/sección/id/título).
- El modelo solo se usa en la fase de análisis detallado por IDs (`analisis_por_ids.py`), no para generar el HTML.
- El envío por correo (p. ej. MCP de Resend) queda fuera de este repositorio/flujo.
- Los archivos en `Newsletters/data/` son artefactos generados listos para publicar/enviar manualmente o por otro proceso.
