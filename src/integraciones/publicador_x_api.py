"""Adaptador mínimo para X API v2.

No realiza llamadas al construirlo. Las credenciales se leen únicamente al
publicar y nunca forman parte de respuestas, prompts ni logs.
"""
import json
import os
import urllib.request

from src.errores import ErrorIncierto, ErrorPublicacion


class PublicadorXApi:
    def __init__(self, transporte=None, cuenta_destino=None, token=None, timeout=20):
        self.transporte = transporte or urllib.request.urlopen
        self.cuenta_destino = cuenta_destino or os.getenv("X_CUENTA_DESTINO")
        self._token = token or os.getenv("X_BEARER_TOKEN")
        self.timeout = timeout
        self._cuenta_actual = None

    def _solicitar(self, metodo, ruta, cuerpo=None):
        if not self._token:
            raise ErrorPublicacion("X no está configurado: falta la credencial.")
        datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
        request = urllib.request.Request(
            "https://api.x.com" + ruta,
            data=datos,
            method=metodo,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self._token}",
                **({"Content-Type": "application/json"} if datos else {}),
            },
        )
        try:
            with self.transporte(request, timeout=self.timeout) as response:
                estado = getattr(response, "status", 200)
                contenido = response.read()
        except Exception as exc:
            raise ErrorIncierto("No se pudo determinar el resultado de X.") from exc
        try:
            payload = json.loads(contenido.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ErrorIncierto("X devolvió una respuesta no válida.") from exc
        if estado < 200 or estado >= 300:
            raise ErrorPublicacion(f"X rechazó la operación (HTTP {estado}).")
        return payload

    def cuenta_actual(self):
        payload = self._solicitar("GET", "/2/users/me")
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, dict) or not data.get("username"):
            raise ErrorPublicacion("X no devolvió una cuenta verificable.")
        self._cuenta_actual = data["username"]
        return self._cuenta_actual

    def verificar_permisos(self):
        return bool(self._token and self.cuenta_destino)

    def publicacion_duplicada(self, clave):
        return False

    def publicar_texto(self, texto_exacto):
        payload = self._solicitar("POST", "/2/tweets", {"text": texto_exacto})
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, dict) or not data.get("id"):
            raise ErrorIncierto("X no confirmó el identificador de publicación.")
        from src.integraciones.publicador_x_falso import ResultadoFalso
        return ResultadoFalso("publicado", data["id"], payload)

    def registrar_resultado(self, resultado):
        return resultado
