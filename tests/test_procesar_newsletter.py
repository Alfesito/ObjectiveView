import os
import unittest
from unittest.mock import patch

os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from src import procesar_newsletter as pn


HTML_EJEMPLO = """
<html><head><title>Newsletter Test</title></head><body>
<section class="pad" data-section="destacada" data-news-id="n1" data-news-title="Destacada" data-news-url="https://example.com/n1" data-source-ids="n1,a1">
  <h1>Destacada</h1>
</section>
<section>
  <article class="card" data-section="espana" data-news-id="n2" data-news-title="España 1" data-news-url="https://example.com/n2" data-source-ids="n2,b1">
    <h2>España 1</h2>
  </article>
  <article class="card" data-section="internacional" data-news-id="n3" data-news-title="Inter 1" data-news-url="https://example.com/n3" data-source-ids="n3,c1,c2">
    <h2>Inter 1</h2>
  </article>
</section>
</body></html>
"""


class ProcesarNewsletterTests(unittest.TestCase):
    def test_extraer_items_noticias_en_orden(self):
        items = pn._extraer_items_noticias(HTML_EJEMPLO)
        self.assertEqual([i["news_id"] for i in items], ["n1", "n2", "n3"])
        self.assertEqual([i["section"] for i in items], ["destacada", "espana", "internacional"])
        self.assertEqual(items[2]["source_ids"], ["n3", "c1", "c2"])

    def test_extraer_items_rechaza_formato_antiguo(self):
        html = '<html><body><div id="analysis-news-ids-important">a,b</div></body></html>'
        with self.assertRaisesRegex(ValueError, "formato antiguo"):
            pn._extraer_items_noticias(html)

    def test_inyecta_url_elpanoramax_en_html_idempotente(self):
        html = """
<html><body>
<article class="card" data-section="espana" data-news-id="n2" data-news-title="España 1" data-news-url="https://example.com/n2" data-source-ids="n2,b1">
  <h2>España 1</h2>
  <p class="sources" style="margin:10px 0 0 0;"><span>Fuentes:</span> <a href="https://example.com/n2">Medio</a></p>
</article>
</body></html>
"""
        items = pn._extraer_items_noticias(html)
        actualizado, cambios = pn._inyectar_urls_elpanoramax_en_html(html, items)
        self.assertGreater(cambios, 0)
        self.assertIn('data-elpanoramax-url="https://elpanoramax.com/analisis/espana-1/"', actualizado)
        self.assertIn('href="https://elpanoramax.com/analisis/espana-1/"', actualizado)
        self.assertIn('>El Panoramax</a>', actualizado)
        # no toca la URL original de la fuente
        self.assertIn('data-news-url="https://example.com/n2"', actualizado)

        actualizado2, cambios2 = pn._inyectar_urls_elpanoramax_en_html(actualizado, items)
        self.assertEqual(cambios2, 0)
        self.assertEqual(actualizado2, actualizado)

    def test_ejecutar_descarta_item_con_un_solo_periodico(self):
        html = """
<html><head><title>Newsletter Test</title></head><body>
<section>
  <article class="card" data-section="espana" data-news-id="n1" data-news-title="Solo un medio" data-news-url="https://example.com/n1" data-source-ids="n1,a1">
    <h2>Solo un medio</h2>
  </article>
  <article class="card" data-section="internacional" data-news-id="n2" data-news-title="Dos medios" data-news-url="https://example.com/n2" data-source-ids="n2,b1">
    <h2>Dos medios</h2>
  </article>
</section>
</body></html>
"""
        noticias = [
            {"id": "n1", "title": "N1", "url": "u1", "newspaper": "A", "date": "2026-01-01", "tags": ["España"]},
            {"id": "a1", "title": "A1", "url": "u2", "newspaper": "A", "date": "2026-01-01", "tags": ["España"]},
            {"id": "n2", "title": "N2", "url": "u3", "newspaper": "B", "date": "2026-01-01", "tags": ["UE"]},
            {"id": "b1", "title": "B1", "url": "u4", "newspaper": "C", "date": "2026-01-01", "tags": ["UE"]},
        ]

        guardados = []

        def fake_generar(*args, **kwargs):
            return {
                "tema": "x",
                "fecha_analisis": "2026-01-01T00:00:00",
                "secciones": {},
                "medios": {},
                "estadisticas": {},
            }

        with patch.object(pn, "_leer_html", return_value=html), \
             patch.object(pn, "_escribir_texto_atomico"), \
             patch.object(pn, "cargar_noticias_toon", return_value=noticias), \
             patch.object(pn, "cargar_tags", return_value=["España", "UE"]), \
             patch.object(pn, "buscar_analisis_por_titulo", return_value=None), \
             patch.object(pn, "generar_analisis_por_ids", side_effect=fake_generar) as gen, \
             patch.object(pn, "guardar_analisis", side_effect=lambda a: (guardados.append(a) or ("añadido", len(guardados)))) as guardar, \
             patch.object(pn, "eliminar_analisis_antiguos", return_value=0), \
             patch.object(pn, "_git"), \
             patch.object(pn.subprocess, "run") as run, \
             patch.object(pn.time, "sleep"):
            run.return_value.stdout = ""
            run.return_value.returncode = 0
            codigo = pn.ejecutar(
                html_path="Newsletters/data/2026-12-14-13-28.html",
                modelo="Openai GPT oss 120b",
                hacer_push=False,
                delay_seconds=0,
                force=False,
            )

        self.assertEqual(codigo, 0)
        # n2 (dos medios) se procesa; n1 (un solo periódico) se descarta.
        self.assertEqual(gen.call_count, 1)
        self.assertEqual(guardar.call_count, 1)
        self.assertEqual(gen.call_args.kwargs["ids"], ["n2", "b1"])
        self.assertEqual(guardados[0]["newsletter"]["news_id"], "n2")

    def test_ejecutar_genera_por_noticia_y_omite_existentes(self):
        noticias = [
            {"id": "n1", "title": "N1", "url": "u1", "newspaper": "A", "date": "2026-01-01", "tags": ["Política", "España", "Rumor"]},
            {"id": "a1", "title": "A1", "url": "u2", "newspaper": "B", "date": "2026-01-01", "tags": ["política"]},
            {"id": "n2", "title": "N2", "url": "u3", "newspaper": "C", "date": "2026-01-01", "tags": ["Economía"]},
            {"id": "b1", "title": "B1", "url": "u4", "newspaper": "D", "date": "2026-01-01", "tags": ["economia"]},
            {"id": "n3", "title": "N3", "url": "u5", "newspaper": "E", "date": "2026-01-01", "tags": ["Internacional", "Exclusiva"]},
            {"id": "c1", "title": "C1", "url": "u6", "newspaper": "F", "date": "2026-01-01", "tags": ["UE"]},
            {"id": "c2", "title": "C2", "url": "u7", "newspaper": "G", "date": "2026-01-01", "tags": ["internacional"]},
        ]

        def fake_buscar(tema):
            return {"tema": tema} if tema == "España 1" else None

        guardados = []

        def fake_generar(*args, **kwargs):
            return {
                "tema": "x",
                "fecha_analisis": "2026-01-01T00:00:00",
                "secciones": {},
                "medios": {},
                "estadisticas": {},
            }

        with patch.object(pn, "_leer_html", return_value=HTML_EJEMPLO), \
             patch.object(pn, "_escribir_texto_atomico") as escribir_html, \
             patch.object(pn, "cargar_noticias_toon", return_value=noticias), \
             patch.object(pn, "cargar_tags", return_value=["Economía", "España", "Internacional", "Política", "UE"]), \
             patch.object(pn, "buscar_analisis_por_titulo", side_effect=fake_buscar), \
             patch.object(pn, "generar_analisis_por_ids", side_effect=fake_generar) as gen, \
             patch.object(pn, "guardar_analisis", side_effect=lambda a: (guardados.append(a) or ("añadido", len(guardados)))) as guardar, \
             patch.object(pn, "eliminar_analisis_antiguos", return_value=0), \
             patch.object(pn, "publicar_pendientes_en_instagram", return_value={
                 "procesados": 0, "publicados": 0, "fallidos": 0, "sin_imagen": 0, "omitidos_dry_run": 0
             }) as publicar_ig, \
             patch.object(pn, "_git"), \
             patch.object(pn.subprocess, "run") as run, \
             patch.object(pn.time, "sleep") as sleep:
            run.return_value.stdout = ""
            run.return_value.returncode = 0
            codigo = pn.ejecutar(
                html_path="Newsletters/data/2026-12-14-13-28.html",
                modelo="Openai GPT oss 120b",
                hacer_push=False,
                delay_seconds=60,
                force=False,
            )

        self.assertEqual(codigo, 0)
        # Se procesa de abajo hacia arriba del HTML: n3, n2 (omitida), n1.
        # Así n1 (destacada, arriba del HTML) se analiza al final y queda más
        # reciente para publicarse la última en Instagram.
        self.assertEqual(gen.call_count, 2)
        self.assertEqual(guardar.call_count, 2)
        # delay only between actual calls (once)
        sleep.assert_called_once_with(60)
        self.assertEqual(gen.call_args_list[0].kwargs["ids"], ["n3", "c1", "c2"])
        self.assertEqual(gen.call_args_list[1].kwargs["ids"], ["n1", "a1"])
        self.assertEqual(guardados[0]["newsletter"]["news_id"], "n3")
        self.assertEqual(guardados[0]["newsletter"]["section"], "internacional")
        self.assertEqual(guardados[0]["newsletter"]["elpanoramax_url"], "https://elpanoramax.com/analisis/inter-1/")
        self.assertEqual(guardados[0]["ids_noticias"], ["n3", "c1", "c2"])
        self.assertEqual(guardados[0]["tags_noticias"], ["Internacional", "UE"])
        self.assertNotIn("articulos_referenciados", guardados[0])
        self.assertEqual(guardados[1]["newsletter"]["news_id"], "n1")
        self.assertEqual(guardados[1]["newsletter"]["section"], "destacada")
        self.assertEqual(guardados[1]["newsletter"]["elpanoramax_url"], "https://elpanoramax.com/analisis/destacada/")
        self.assertEqual(guardados[1]["tags_noticias"], ["España", "Política"])
        self.assertNotIn("articulos_referenciados", guardados[1])
        escribir_html.assert_called_once()
        html_guardado = escribir_html.call_args.args[1]
        self.assertIn('data-elpanoramax-url="https://elpanoramax.com/analisis/destacada/"', html_guardado)
        self.assertIn('data-elpanoramax-url="https://elpanoramax.com/analisis/inter-1/"', html_guardado)


if __name__ == "__main__":
    unittest.main()
