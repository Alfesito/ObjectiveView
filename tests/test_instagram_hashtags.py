import os
import unittest

os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from src.instagram.hashtags import (
    extraer_hashtags_de_body,
    extraer_hashtags_de_tags,
    limpiar_cache_diccionario_tags,
    normalizar_hashtag,
    obtener_hashtags_noticia,
    texto_con_hashtags,
)


class InstagramHashtagsTests(unittest.TestCase):
    def tearDown(self):
        limpiar_cache_diccionario_tags()

    def test_normalizar_hashtag_quita_tildes_y_espacios(self):
        self.assertEqual(normalizar_hashtag("Inteligencia artificial"), "#InteligenciaArtificial")
        self.assertEqual(normalizar_hashtag("Pedro Sánchez"), "#PedroSanchez")

    def test_extraer_hashtags_de_tags_prioriza_tags_de_noticia(self):
        hashtags = extraer_hashtags_de_tags(["Política", "Elecciones", "política"], max_hashtags=8)
        self.assertEqual(hashtags, ["#Politica", "#Elecciones"])

    def test_obtener_hashtags_usa_tags_cuando_existen(self):
        noticia = {"tags": ["Economía"], "body": "Texto sobre Pedro Sánchez"}
        hashtags = obtener_hashtags_noticia(noticia, diccionario_tags=["Pedro Sánchez"])
        self.assertEqual(hashtags, ["#Economia"])

    def test_extraer_hashtags_de_body_usa_diccionario_sin_tags(self):
        noticia = {
            "tags": [],
            "body": "Pedro Sánchez habló con el Partido Popular sobre la Unión Europea en Madrid.",
        }
        hashtags = obtener_hashtags_noticia(
            noticia,
            diccionario_tags=["Partido Popular", "Pedro Sánchez", "Unión Europea", "Madrid", "Vox"],
            max_hashtags=8,
        )
        self.assertEqual(
            hashtags,
            ["#PartidoPopular", "#PedroSanchez", "#UnionEuropea", "#Madrid"],
        )

    def test_no_coincide_subcadena_dentro_de_palabra(self):
        noticia = {"tags": [], "body": "La cooperación internacional fue amplia."}
        hashtags = obtener_hashtags_noticia(noticia, diccionario_tags=["Opera"], max_hashtags=8)
        self.assertEqual(hashtags, [])

    def test_texto_con_hashtags_anade_al_final_sin_modificar_original(self):
        noticia = {"tags": ["España"], "body": "Texto original"}
        resultado = texto_con_hashtags("Texto original", noticia)
        self.assertEqual(resultado, "Texto original\n\n#Espana")
        self.assertEqual(noticia["body"], "Texto original")

    def test_sin_tags_y_sin_coincidencias_no_anade_linea(self):
        noticia = {"tags": [], "body": "Texto sin coincidencias"}
        resultado = texto_con_hashtags("Texto sin coincidencias", noticia, diccionario_tags=["Pedro Sánchez"])
        self.assertEqual(resultado, "Texto sin coincidencias")


if __name__ == "__main__":
    unittest.main()
