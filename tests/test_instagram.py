import os
import unittest

os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from src.instagram import construir_caption, obtener_imagen_para_analisis
from src.utils import slugify_titulo, url_noticia_elpanoramax


class InstagramHelpersTests(unittest.TestCase):
    def test_construir_caption_incluye_resumen_y_enlace_por_noticia(self):
        analisis = {
            "tema": "Titular de prueba",
            "secciones": {
                "contexto": "Primer párrafo resumido de la noticia.\n\nSegundo párrafo.",
                "desarrollo": "Más texto.",
            },
        }
        caption = construir_caption(analisis)
        self.assertIn("Titular de prueba", caption)
        self.assertIn("Primer párrafo resumido de la noticia.", caption)
        self.assertNotIn("Segundo párrafo.", caption)
        self.assertIn("Más información: https://elpanoramax.com/analisis/titular-de-prueba/", caption)
        self.assertNotIn("Más información: https://elpanoramax.com\n", caption)

    def test_construir_caption_usa_slug_del_ejemplo_real(self):
        analisis = {
            "tema": "El G-20 de Miami expone la fractura global: IA sin reglas comunes, Putin de vuelta y una declaración de mínimos",
            "secciones": {"contexto": "Resumen breve."},
        }
        caption = construir_caption(analisis)
        self.assertIn(
            "https://elpanoramax.com/analisis/el-g-20-de-miami-expone-la-fractura-global-ia-sin-reglas-comunes-putin-de-vuelta-y-una-declaracion-de-minimos/",
            caption,
        )

    def test_construir_caption_respeta_limite(self):
        analisis = {
            "tema": "Tema",
            "secciones": {"contexto": "A" * 5000},
        }
        caption = construir_caption(analisis)
        self.assertLessEqual(len(caption), 2200)
        self.assertIn("https://elpanoramax.com/analisis/tema/", caption)

    def test_obtener_imagen_para_analisis_desde_noticia_referenciada(self):
        analisis = {
            "tema": "Tema",
            "ids_noticias": ["n2"],
            "articulos_referenciados": [{"id": "n2"}],
        }
        indice = {"n2": {"id": "n2", "image_url": "https://example.com/img.jpg"}}
        self.assertEqual(
            obtener_imagen_para_analisis(analisis, indice),
            "https://example.com/img.jpg",
        )

    def test_obtener_imagen_para_analisis_sin_imagen(self):
        analisis = {"tema": "Tema", "ids_noticias": ["n1"]}
        indice = {"n1": {"id": "n1", "title": "Sin imagen"}}
        self.assertIsNone(obtener_imagen_para_analisis(analisis, indice))


if __name__ == "__main__":
    unittest.main()
