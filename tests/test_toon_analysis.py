import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("GROQ_API_KEY", "test-key")

import toon_format
from src import utils
from src.providers import analizar
from src.providers import gemini


class ToonAnalysisTests(unittest.TestCase):
    def test_news_filter_requires_every_selected_tag(self):
        articles = [
            {"tags": ["actualidad", "economia"]},
            {"tags": ["actualidad"]},
            {"tags": ["economia"]},
        ]

        self.assertEqual(
            utils.filtrar_noticias(articles, ["actualidad", "economia"], limite=None),
            [articles[0]],
        )
        self.assertEqual(utils.filtrar_noticias(articles, [], limite=None), [])

    def test_title_search_matches_normalized_title_without_requiring_tags(self):
        matching = {
            "title": "Última hora: Economía   española",
            "body": "Sin relación.",
        }
        unrelated = {
            "title": "Política nacional",
            "body": "Menciona economía española.",
        }

        self.assertEqual(
            utils.buscar_noticias_por_titulo(
                [unrelated, matching], "ECONOMIA espanola", limite=None
            ),
            [matching],
        )

    def test_news_feed_requires_a_configured_url(self):
        for news_url in (None, "", "   "):
            with self.subTest(news_url=news_url), patch.object(
                utils, "NEWS_JSON_URL", news_url
            ), patch.object(utils.requests, "get") as get:
                with self.assertRaisesRegex(ValueError, "Falta configurar NEWS_JSON_URL"):
                    utils.cargar_noticias()

                get.assert_not_called()

    def test_analysis_uses_toon_and_stores_requested_json_shape(self):
        articles = [
            {
                "newspaper": "ABC",
                "title": "Primera noticia",
                "date": "2026-01-31T10:00:00",
                "url": "https://example.com/abc",
                "body": "Hechos confirmados.",
            },
            {
                "newspaper": "El Mundo",
                "title": "Segunda noticia",
                "date": "2026-01-31T11:00:00",
                "url": "https://example.com/mundo",
                "body": "Más información confirmada.",
            },
        ]
        model_output = (
            "Contexto\nAntecedente confirmado.\n"
            "Desarrollo\nOcurrió un hecho relevante.\n"
            "Cronología\nLa secuencia comenzó el lunes.\n"
            "Situación actual\nLa investigación sigue abierta.\n"
            "Perspectivas informativas\nLos artículos difieren en el enfoque.\n"
            "Cuestiones pendientes\nAún no se conoce el resultado."
        )

        with patch.object(
            gemini, "llamar_gemini_con_retry", return_value=model_output
        ) as llamar:
            analisis = analizar(
                "Gemini 3.8 Flash", articles, "Tema", ["accidente"]
            )

        contexto_toon = llamar.call_args.args[1][1]["content"].split(
            "Contexto en TOON:\n", 1
        )[1]
        self.assertEqual(
            toon_format.loads(contexto_toon),
            {
                "tema": "Tema",
                "articulos": [
                    {
                        "titulo": "Primera noticia",
                        "texto": "Hechos confirmados.",
                    },
                    {
                        "titulo": "Segunda noticia",
                        "texto": "Más información confirmada.",
                    },
                ],
            },
        )
        self.assertEqual(
            set(analisis),
            {
                "tema",
                "fecha_analisis",
                "secciones",
                "medios",
                "estadisticas",
            },
        )
        self.assertEqual(analisis["tema"], "Tema")
        self.assertEqual(
            analisis["secciones"],
            {
                "contexto": "Antecedente confirmado.",
                "desarrollo": "Ocurrió un hecho relevante.",
                "cronologia": "La secuencia comenzó el lunes.",
                "situacion_actual": "La investigación sigue abierta.",
                "perspectivas_informativas": "Los artículos difieren en el enfoque.",
                "cuestiones_pendientes": "Aún no se conoce el resultado.",
            },
        )
        self.assertTrue(analisis["fecha_analisis"])
        self.assertEqual(analisis["estadisticas"], {"total_articulos": 2, "total_medios": 2})
        self.assertEqual(analisis["medios"]["ABC"]["articulos"], 1)
        self.assertEqual(analisis["medios"]["ABC"]["urls"], ["https://example.com/abc"])
        system_prompt = llamar.call_args.args[1][0]["content"]
        self.assertIn("500-800 palabras", system_prompt)
        self.assertIn("Cuestiones pendientes", system_prompt)
        self.assertIn("En Desarrollo, relata de forma integrada", system_prompt)
        self.assertIn("no enumeres periódicos", system_prompt)
        self.assertIn("exactamente como texto plano", system_prompt)
        self.assertIn("No uses Markdown", system_prompt)
        self.assertNotIn("TOON", system_prompt)
        self.assertNotIn("estadisticas", system_prompt)
        self.assertNotIn("fecha_analisis", system_prompt)

        with tempfile.TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "data" / "analisis_noticias.json"
            with patch.object(utils, "ANALISIS_FILE", archivo):
                accion, total = utils.guardar_analisis(analisis)
                guardado = json.loads(archivo.read_text(encoding="utf-8"))

        self.assertEqual((accion, total), ("añadido", 1))
        self.assertEqual(len(guardado), 1)
        self.assertEqual(guardado[0]["tema"], analisis["tema"])
        self.assertEqual(
            guardado[0]["id"],
            hashlib.md5(analisis["fecha_analisis"].encode("utf-8")).hexdigest(),
        )
        self.assertNotIn("metadata", guardado[0])

    def test_analysis_rechaza_un_solo_periodico(self):
        articles = [
            {
                "newspaper": "ABC",
                "title": "Primera noticia",
                "date": "2026-01-31T10:00:00",
                "url": "https://example.com/abc",
                "body": "Hechos confirmados.",
            },
            {
                "newspaper": "ABC",
                "title": "Segunda noticia",
                "date": "2026-01-31T11:00:00",
                "url": "https://example.com/abc2",
                "body": "Más información confirmada.",
            },
        ]

        with patch.object(gemini, "llamar_gemini_con_retry") as llamar:
            with self.assertRaisesRegex(ValueError, "al menos 2 periódicos distintos"):
                analizar("Gemini 3.8 Flash", articles, "Tema", ["accidente"])

        llamar.assert_not_called()

    def test_saving_analyses_assigns_unique_ids(self):
        with tempfile.TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "data" / "analisis_noticias.json"
            with patch.object(utils, "ANALISIS_FILE", archivo):
                utils.guardar_analisis(
                    {
                        "tema": "Otro tema",
                        "resumen": "Nuevo",
                        "fecha_analisis": "2026-12-10T12:00:00",
                    }
                )
                utils.guardar_analisis(
                    {
                        "tema": "Segundo tema",
                        "resumen": "Actualizado",
                        "fecha_analisis": "2026-12-10T12:00:01",
                    }
                )
                historico = json.loads(archivo.read_text(encoding="utf-8"))

        self.assertEqual(len(historico), 2)
        self.assertTrue(all(item.get("id") for item in historico))
        self.assertNotEqual(historico[0]["id"], historico[1]["id"])

    def test_guardar_analisis_ordena_por_fecha_descendente(self):
        with tempfile.TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "data" / "analisis_noticias.json"
            with patch.object(utils, "ANALISIS_FILE", archivo):
                utils.guardar_analisis(
                    {"tema": "Tarde", "resumen": "r", "fecha_analisis": "2026-12-15T18:00:00"}
                )
                utils.guardar_analisis(
                    {"tema": "Manana", "resumen": "r", "fecha_analisis": "2026-12-15T08:00:00"}
                )
                utils.guardar_analisis(
                    {"tema": "Mediodia", "resumen": "r", "fecha_analisis": "2026-12-15T12:00:00"}
                )
                utils.guardar_analisis(
                    {"tema": "Ayer", "resumen": "r", "fecha_analisis": "2026-12-14T23:00:00"}
                )
                historico = json.loads(archivo.read_text(encoding="utf-8"))

        self.assertEqual(
            [item["tema"] for item in historico],
            ["Tarde", "Mediodia", "Manana", "Ayer"],
        )

    def test_actualizar_analisis_reubica_segun_fecha(self):
        with tempfile.TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "data" / "analisis_noticias.json"
            with patch.object(utils, "ANALISIS_FILE", archivo):
                utils.guardar_analisis(
                    {"tema": "Tema", "resumen": "v1", "fecha_analisis": "2026-12-15T08:00:00"}
                )
                utils.guardar_analisis(
                    {"tema": "Otro", "resumen": "r", "fecha_analisis": "2026-12-15T12:00:00"}
                )
                accion, total = utils.guardar_analisis(
                    {"tema": "Tema", "resumen": "v2", "fecha_analisis": "2026-12-15T20:00:00"}
                )
                historico = json.loads(archivo.read_text(encoding="utf-8"))

        self.assertEqual((accion, total), ("actualizado", 2))
        self.assertEqual([item["tema"] for item in historico], ["Tema", "Otro"])
        self.assertEqual(historico[0]["resumen"], "v2")

    def test_analysis_rejects_empty_response_without_a_second_model_call(self):
        articles = [
            {
                "newspaper": "ABC",
                "title": "Noticia",
                "date": "2026-01-31T10:00:00",
                "url": "https://example.com/abc",
                "body": "Hechos confirmados.",
            },
            {
                "newspaper": "El Mundo",
                "title": "Noticia 2",
                "date": "2026-01-31T11:00:00",
                "url": "https://example.com/mundo",
                "body": "Más hechos.",
            },
        ]

        with patch.object(
            gemini,
            "llamar_gemini_con_retry",
            return_value=" \n ",
        ) as llamar:
            with self.assertRaisesRegex(ValueError, "respuesta del modelo está vacía"):
                gemini.analizar(articles, "Tema", [], "gemini-3.8-flash")

        self.assertEqual(llamar.call_count, 1)

    def test_additional_context_is_included_in_model_context(self):
        articles = [
            {
                "newspaper": "ABC",
                "title": "Noticia",
                "date": "2026-01-31T10:00:00",
                "url": "https://example.com/abc",
                "body": "Hechos confirmados.",
            },
            {
                "newspaper": "El Mundo",
                "title": "Noticia 2",
                "date": "2026-01-31T11:00:00",
                "url": "https://example.com/mundo",
                "body": "Más hechos.",
            },
        ]
        model_output = (
            "Contexto\nAntecedente.\nDesarrollo\nHechos.\n"
            "Cronología\nFecha.\nSituación actual\nAbierta.\n"
            "Perspectivas informativas\nCobertura.\n"
            "Cuestiones pendientes\nResultado."
        )

        with patch.object(
            gemini, "llamar_gemini_con_retry", return_value=model_output
        ) as llamar:
            analizar(
                "Gemini 3.8 Flash",
                articles,
                "Tema",
                [],
                contexto_adicional="Prioriza la evolución durante 2026.",
            )

        contexto_toon = llamar.call_args.args[1][1]["content"].split(
            "Contexto en TOON:\n", 1
        )[1]
        self.assertEqual(
            toon_format.loads(contexto_toon)["contexto_adicional"],
            "Prioriza la evolución durante 2026.",
        )

    def test_gemini_uses_interactions_api_and_extracts_model_text(self):
        response = {
            "status": "completed",
            "steps": [
                {
                    "type": "model_output",
                    "content": [{"type": "text", "text": "TOON"}],
                }
            ],
        }
        messages = [
            {"role": "system", "content": "System instruction"},
            {"role": "user", "content": "Analyze these articles"},
        ]

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch.object(gemini, "post_json_with_retry", return_value=response) as post,
        ):
            result = gemini.llamar_gemini_con_retry("gemini-3.8-flash", messages)

        self.assertEqual(result, "TOON")
        self.assertEqual(post.call_args.kwargs["payload"]["model"], "gemini-3.8-flash")
        self.assertEqual(
            post.call_args.args[0],
            "https://generativelanguage.googleapis.com/v1beta/interactions",
        )
        self.assertEqual(post.call_args.kwargs["headers"]["x-goog-api-key"], "test-key")
        self.assertEqual(post.call_args.kwargs["payload"]["system_instruction"], "System instruction")

    def test_gemini_reports_missing_api_key_configuration(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with self.assertRaisesRegex(ValueError, "Añádela a config/.env"):
                gemini.llamar_gemini_con_retry("gemini-3.8-flash", [])

    def test_prompt_guard_is_not_accepted_as_an_analysis_model(self):
        with self.assertRaisesRegex(ValueError, "no puede generar el análisis TOON"):
            analizar("Llama Prompt Guard 2 22M", [], "Tema", [])


if __name__ == "__main__":
    unittest.main()
