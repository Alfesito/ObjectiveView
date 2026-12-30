import json
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from src import utils
from src.analisis_por_ids import generar_analisis_por_ids, main


class AnalisisPorIdsTests(unittest.TestCase):
    def setUp(self):
        self.noticias = [
            {
                "id": "n-1",
                "newspaper": "ABC",
                "title": "Primera",
                "date": "2026-01-31T10:00:00",
                "url": "https://example.com/1",
                "body": "Texto 1",
            },
            {
                "id": 2,
                "newspaper": "El Mundo",
                "title": "Segunda",
                "date": "2026-01-31T11:00:00",
                "url": "https://example.com/2",
                "body": "Texto 2",
            },
            {
                "id": "n-3",
                "newspaper": "La Vanguardia",
                "title": "Tercera",
                "date": "2026-01-31T12:00:00",
                "url": "https://example.com/3",
                "body": "Texto 3",
            },
        ]

    def test_seleccionar_noticias_por_ids_usa_solo_campo_id(self):
        seleccion = utils.seleccionar_noticias_por_ids(self.noticias, ["n-3", "2"])

        self.assertEqual([n["title"] for n in seleccion], ["Tercera", "Segunda"])

    def test_seleccionar_noticias_por_ids_no_usa_url_como_identificador(self):
        with self.assertRaisesRegex(ValueError, "No se encontraron noticias para los IDs"):
            utils.seleccionar_noticias_por_ids(self.noticias, ["https://example.com/1"])

    def test_seleccionar_noticias_por_ids_omite_ids_faltantes_con_aviso(self):
        with patch("sys.stderr"):
            seleccion = utils.seleccionar_noticias_por_ids(self.noticias, ["n-1", "n-99"])

        self.assertEqual([n["id"] for n in seleccion], ["n-1"])

    def test_seleccionar_noticias_por_ids_respeta_limite(self):
        with self.assertRaisesRegex(ValueError, "máximo 2"):
            utils.seleccionar_noticias_por_ids(self.noticias, ["n-1", "2", "n-3"], limite=2)

    def test_generar_analisis_por_ids_reutiliza_el_flujo_de_proveedores(self):
        noticias = [
            {**self.noticias[0], "tags": ["Política", "España"]},
            {**self.noticias[1], "tags": ["política", "Economía"]},
            self.noticias[2],
        ]
        esperado = {"tema": "Tema", "secciones": {}, "medios": {}, "estadisticas": {}}

        with patch("src.analisis_por_ids.cargar_noticias", return_value=noticias) as cargar, patch(
            "src.analisis_por_ids.analizar", return_value=esperado
        ) as analizar_mock:
            resultado = generar_analisis_por_ids(
                ids=["2", "n-1"],
                tema="Tema",
                modelo="Gemini 3.8 Flash",
                tags=["tag1"],
                contexto_adicional="Contexto",
                tags_permitidos=["Economía", "España", "Política"],
            )

        cargar.assert_called_once_with()
        analizar_mock.assert_called_once()
        args = analizar_mock.call_args.args
        kwargs = analizar_mock.call_args.kwargs
        self.assertEqual(args[0], "Gemini 3.8 Flash")
        self.assertEqual([n["id"] for n in args[1]], [2, "n-1"])
        self.assertEqual(args[2], "Tema")
        self.assertEqual(args[3], ["tag1"])
        self.assertEqual(kwargs["contexto_adicional"], "Contexto")
        # Se usa la forma canónica del catálogo de tags permitidos.
        self.assertEqual(resultado["tags_noticias"], ["Economía", "España", "Política"])
        self.assertEqual(resultado["tema"], "Tema")

    def test_generar_analisis_por_ids_no_guarda_por_defecto(self):
        esperado = {"tema": "Tema"}

        with patch("src.analisis_por_ids.cargar_noticias", return_value=self.noticias), patch(
            "src.analisis_por_ids.analizar", return_value=esperado
        ), patch("src.analisis_por_ids.guardar_analisis") as guardar:
            resultado = generar_analisis_por_ids(
                ids=["n-1", "2"],
                tema="Tema",
                modelo="Gemini 3.8 Flash",
                tags_permitidos=["Política"],
            )

        self.assertEqual(resultado["tema"], "Tema")
        self.assertEqual(resultado["tags_noticias"], [])
        guardar.assert_not_called()

    def test_extraer_tags_unicos_filtra_por_catalogo_oficial(self):
        noticias = [
            {"id": "1", "tags": ["Política", "Rumor", "españa"]},
            {"id": "2", "tags": ["politica", "Economía"]},
        ]

        tags = utils.extraer_tags_unicos(
            noticias,
            tags_permitidos=["España", "Política", "Economía"],
        )

        self.assertEqual(tags, ["Economía", "España", "Política"])

    def test_cli_guardar_es_explicito(self):
        esperado = {"tema": "Tema", "fecha_analisis": "2026-01-01T00:00:00"}

        with patch("src.analisis_por_ids.generar_analisis_por_ids", return_value=esperado) as generar, patch(
            "src.analisis_por_ids.guardar_analisis", return_value=("añadido", 1)
        ) as guardar, patch("sys.stdout") as stdout:
            stdout.write = lambda *a, **k: None
            buffer = []
            stdout.write = lambda texto: buffer.append(texto)
            with patch("json.dump") as dump:
                codigo = main(["--ids", "n-1", "--tema", "Tema", "--modelo", "Gemini 3.8 Flash", "--guardar"])

        self.assertEqual(codigo, 0)
        generar.assert_called_once()
        guardar.assert_called_once_with(esperado)
        salida = dump.call_args.args[0]
        self.assertEqual(salida["analisis"], esperado)
        self.assertEqual(salida["guardado"], {"accion": "añadido", "total": 1})

    def test_cli_sin_guardar_no_persiste(self):
        esperado = {"tema": "Tema"}

        with patch("src.analisis_por_ids.generar_analisis_por_ids", return_value=esperado), patch(
            "src.analisis_por_ids.guardar_analisis"
        ) as guardar, patch("json.dump") as dump, patch("sys.stdout"):
            codigo = main(["--ids", "n-1", "--tema", "Tema", "--modelo", "Gemini 3.8 Flash"])

        self.assertEqual(codigo, 0)
        guardar.assert_not_called()
        self.assertIsNone(dump.call_args.args[0]["guardado"])


if __name__ == "__main__":
    unittest.main()
