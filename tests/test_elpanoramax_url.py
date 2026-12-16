import unittest

from src.utils import slugify_titulo, url_noticia_elpanoramax


class ElPanoramaxUrlTests(unittest.TestCase):
    def test_slugify_ejemplo_real(self):
        titulo = "El G-20 de Miami expone la fractura global: IA sin reglas comunes, Putin de vuelta y una declaración de mínimos"
        self.assertEqual(
            slugify_titulo(titulo),
            "el-g-20-de-miami-expone-la-fractura-global-ia-sin-reglas-comunes-putin-de-vuelta-y-una-declaracion-de-minimos",
        )
        self.assertEqual(
            url_noticia_elpanoramax(titulo),
            "https://elpanoramax.com/analisis/el-g-20-de-miami-expone-la-fractura-global-ia-sin-reglas-comunes-putin-de-vuelta-y-una-declaracion-de-minimos/",
        )

    def test_slugify_normaliza_tildes_puntuacion_y_espacios(self):
        self.assertEqual(slugify_titulo("¿Qué pasa en España?"), "que-pasa-en-espana")
        self.assertEqual(slugify_titulo("  Hola   mundo  "), "hola-mundo")

    def test_url_fallback_sin_titulo(self):
        self.assertEqual(url_noticia_elpanoramax(""), "https://elpanoramax.com")
        self.assertEqual(url_noticia_elpanoramax("!!!"), "https://elpanoramax.com")


if __name__ == "__main__":
    unittest.main()
