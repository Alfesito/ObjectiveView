import os
import unittest
from unittest.mock import patch

os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from src.instagram import publishing as ig


class PublicarPendientesInstagramTests(unittest.TestCase):
    def _analisis(self, tema, fecha, instagram=None, news_id="n1"):
        item = {
            "id": f"id-{tema}",
            "tema": tema,
            "fecha_analisis": fecha,
            "ids_noticias": [news_id],
            "newsletter": {"news_id": news_id},
        }
        if instagram is not None:
            item["instagram"] = instagram
        return item

    def test_solo_publica_analisis_nuevos_de_la_fecha_indicada(self):
        datos = [
            self._analisis("hoy-nuevo", "2026-12-21T08:00:00", instagram=None, news_id="h1"),
            self._analisis("ayer-nuevo", "2026-12-20T08:00:00", instagram=None, news_id="a1"),
            self._analisis("hoy-error", "2026-12-21T09:00:00", instagram={"estado": "error", "error": "x"}, news_id="h2"),
            self._analisis("hoy-sin-imagen", "2026-12-21T10:00:00", instagram={"estado": "sin_imagen"}, news_id="h3"),
            self._analisis("hoy-publicado", "2026-12-21T11:00:00", instagram={"estado": "publicado", "media_id": "m1"}, news_id="h4"),
        ]
        guardado = {}

        with patch.object(ig, "_leer_archivo_analisis", return_value=datos), \
             patch.object(ig, "_config_instagram", return_value={"access_token": "t", "user_id": "u"}), \
             patch.object(ig, "obtener_imagen_para_analisis", return_value="https://img.example.com/a.jpg"), \
             patch.object(ig, "obtener_hashtags_noticia", return_value=["#Test"]), \
             patch.object(ig, "publicar_imagen_en_instagram", return_value={"creation_id": "c1", "media_id": "m99"}) as publicar, \
             patch.object(ig, "_escribir_json_atomico", side_effect=lambda path, data: guardado.setdefault("data", data)):
            resumen = ig.publicar_pendientes_en_instagram(
                noticias=[{"id": "h1", "image_url": "https://img.example.com/a.jpg"}],
                solo_fecha="2026-12-21",
            )

        self.assertEqual(resumen["procesados"], 1)
        self.assertEqual(resumen["publicados"], 1)
        self.assertEqual(resumen["fallidos"], 0)
        publicar.assert_called_once()
        self.assertEqual(guardado["data"][0]["instagram"]["estado"], "publicado")
        # Los de ayer o ya intentados no se tocan.
        self.assertIsNone(guardado["data"][1].get("instagram"))
        self.assertEqual(guardado["data"][2]["instagram"]["estado"], "error")
        self.assertEqual(guardado["data"][3]["instagram"]["estado"], "sin_imagen")

    def test_no_reintenta_fallidos_ni_sin_imagen_sin_filtro_fecha(self):
        datos = [
            self._analisis("ayer-error", "2026-12-20T08:00:00", instagram={"estado": "error"}, news_id="a1"),
            self._analisis("ayer-sin-imagen", "2026-12-20T09:00:00", instagram={"estado": "sin_imagen"}, news_id="a2"),
            self._analisis("ayer-nuevo", "2026-12-20T10:00:00", instagram=None, news_id="a3"),
        ]

        with patch.object(ig, "_leer_archivo_analisis", return_value=datos), \
             patch.object(ig, "_config_instagram", return_value={"access_token": "t", "user_id": "u"}), \
             patch.object(ig, "obtener_imagen_para_analisis", return_value="https://img.example.com/a.jpg"), \
             patch.object(ig, "obtener_hashtags_noticia", return_value=[]), \
             patch.object(ig, "publicar_imagen_en_instagram", return_value={"creation_id": "c1", "media_id": "m99"}) as publicar, \
             patch.object(ig, "_escribir_json_atomico"):
            resumen = ig.publicar_pendientes_en_instagram(noticias=[], solo_fecha=None)

        # Solo el nunca intentado (aunque sea de ayer) se publica cuando no hay filtro.
        self.assertEqual(resumen["procesados"], 1)
        self.assertEqual(resumen["publicados"], 1)
        publicar.assert_called_once()

    def test_dry_run_no_marca_como_intentado(self):
        datos = [self._analisis("hoy-nuevo", "2026-12-21T08:00:00", instagram=None, news_id="h1")]
        guardado = {"llamado": False}

        def _no_guardar(*args, **kwargs):
            guardado["llamado"] = True

        with patch.object(ig, "_leer_archivo_analisis", return_value=datos), \
             patch.object(ig, "obtener_imagen_para_analisis", return_value="https://img.example.com/a.jpg"), \
             patch.object(ig, "obtener_hashtags_noticia", return_value=[]), \
             patch.object(ig, "publicar_imagen_en_instagram") as publicar, \
             patch.object(ig, "_escribir_json_atomico", side_effect=_no_guardar):
            resumen = ig.publicar_pendientes_en_instagram(noticias=[], dry_run=True, solo_fecha="2026-12-21")

        self.assertEqual(resumen["omitidos_dry_run"], 1)
        self.assertEqual(resumen["publicados"], 0)
        publicar.assert_not_called()
        self.assertFalse(guardado["llamado"])
        self.assertNotIn("instagram", datos[0])

    def test_error_se_registra_y_no_se_reintenta_en_siguiente_ejecucion(self):
        datos = [self._analisis("hoy-nuevo", "2026-12-21T08:00:00", instagram=None, news_id="h1")]

        with patch.object(ig, "_leer_archivo_analisis", return_value=datos), \
             patch.object(ig, "_config_instagram", return_value={"access_token": "t", "user_id": "u"}), \
             patch.object(ig, "obtener_imagen_para_analisis", return_value="https://img.example.com/a.jpg"), \
             patch.object(ig, "obtener_hashtags_noticia", return_value=[]), \
             patch.object(ig, "publicar_imagen_en_instagram", side_effect=RuntimeError("boom")), \
             patch.object(ig, "_escribir_json_atomico"):
            resumen = ig.publicar_pendientes_en_instagram(noticias=[], solo_fecha="2026-12-21")

        self.assertEqual(resumen["fallidos"], 1)
        self.assertEqual(datos[0]["instagram"]["estado"], "error")

        # Segunda ejecución: ya intentado => no se selecciona.
        with patch.object(ig, "_leer_archivo_analisis", return_value=datos), \
             patch.object(ig, "_config_instagram", return_value={"access_token": "t", "user_id": "u"}), \
             patch.object(ig, "obtener_imagen_para_analisis", return_value="https://img.example.com/a.jpg"), \
             patch.object(ig, "obtener_hashtags_noticia", return_value=[]), \
             patch.object(ig, "publicar_imagen_en_instagram") as publicar2, \
             patch.object(ig, "_escribir_json_atomico"):
            resumen2 = ig.publicar_pendientes_en_instagram(noticias=[], solo_fecha="2026-12-21")

        self.assertEqual(resumen2["procesados"], 0)
        publicar2.assert_not_called()


if __name__ == "__main__":
    unittest.main()
