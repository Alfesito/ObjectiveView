import json
import os
from typing import Any, Type

from pydantic import BaseModel, ValidationError

from src.errores import ErrorProveedor
from src.modelos.contratos_llm import esquema_modelo, validar_modelo
from src.proveedores.contrato import ProveedorModelo


class ClienteOllama(ProveedorModelo):
    """Proveedor local. La importación se retrasa para que los tests no llamen a Ollama."""

    def __init__(
        self,
        host: str = "http://localhost:11434",
        modelo: str = "qwen2.5:1.5b",
        temperatura: float = 0.0,
        timeout: float = 300.0,
        num_ctx: int = 8192,
        num_predict: int = 2048,
        keep_alive: str | int = "5m",
        cliente: Any = None,
    ):
        self.host = host
        self.nombre_modelo = modelo
        self.temperatura = temperatura
        self.timeout = timeout
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self.keep_alive = keep_alive
        self._cliente = cliente

    def _obtener_cliente(self):
        if self._cliente is None:
            try:
                from ollama import Client
                self._cliente = Client(host=self.host, timeout=self.timeout)
            except Exception as exc:
                raise ErrorProveedor("No se pudo inicializar el cliente Ollama.") from exc
        return self._cliente

    def generar_json(self, instrucciones, contexto, esquema=None, temperatura=None):
        if esquema is None or not issubclass(esquema, BaseModel):
            raise ErrorProveedor("Ollama requiere un contrato Pydantic.")
        prompt = (
            f"{instrucciones}\n\n"
            "Devuelve únicamente JSON válido conforme al esquema indicado. "
            "No inventes información. Sé conciso, no repitas el texto fuente y "
            "no incluyas explicaciones fuera del JSON.\n\n"
            f"Contexto:\n{json.dumps(contexto, ensure_ascii=False, default=str)}"
        )
        opciones = {
            "temperature": self.temperatura if temperatura is None else temperatura,
            "num_ctx": self.num_ctx,
            "num_predict": self.num_predict,
        }
        try:
            respuesta = self._chat(prompt, esquema, opciones)
        except Exception as exc:
            raise ErrorProveedor(
                f"Error de conexión con Ollama o tiempo agotado ({self.timeout:.0f}s): "
                f"{exc}. Comprueba que el modelo esté cargado con 'ollama ps'."
            ) from exc
        contenido = getattr(getattr(respuesta, "message", None), "content", None)
        if contenido is None and isinstance(respuesta, dict):
            contenido = (respuesta.get("message") or {}).get("content")
        motivo = getattr(respuesta, "done_reason", None)
        if motivo is None and isinstance(respuesta, dict):
            motivo = respuesta.get("done_reason")
        if not isinstance(contenido, str):
            raise ErrorProveedor(
                f"Ollama no devolvió contenido textual (done_reason={motivo or 'desconocido'})."
            )
        if not contenido.strip():
            raise ErrorProveedor(
                f"Ollama devolvió una respuesta vacía "
                f"(done_reason={motivo or 'desconocido'})."
            )
        try:
            datos = self._parsear_json(contenido)
            return validar_modelo(esquema, datos)
        except json.JSONDecodeError as exc:
            if motivo == "length" and self.num_predict < 4096:
                num_predict_reintento = min(4096, self.num_predict * 2)
                try:
                    respuesta = self._chat(
                        prompt
                        + "\n\nLa respuesta anterior quedó truncada. "
                        "Genera ahora un JSON especialmente conciso y completo.",
                        esquema,
                        {**opciones, "num_predict": num_predict_reintento},
                    )
                    contenido_reintento = getattr(
                        getattr(respuesta, "message", None), "content", None
                    )
                    if contenido_reintento is None and isinstance(respuesta, dict):
                        contenido_reintento = (respuesta.get("message") or {}).get("content")
                    return validar_modelo(
                        esquema, self._parsear_json(contenido_reintento)
                    )
                except (json.JSONDecodeError, ValidationError) as segundo_error:
                    raise ErrorProveedor(
                        "Ollama devolvió un JSON truncado incluso tras el reintento "
                        "controlado. Reduce el número de noticias o aumenta "
                        "OLLAMA_NUM_PREDICT."
                    ) from segundo_error
            raise ErrorProveedor(
                f"La respuesta de Ollama no contiene JSON válido: {exc.msg} "
                f"(caracteres={len(contenido)}, done_reason={motivo or 'desconocido'})."
            ) from exc
        except ValidationError as exc:
            detalles = "; ".join(
                f"{'.'.join(str(p) for p in error.get('loc', ())) or 'raíz'}: "
                f"{error.get('msg', 'valor inválido')}"
                for error in exc.errors()[:5]
            )
            raise ErrorProveedor(
                f"La respuesta de Ollama no cumple el contrato: {detalles}"
            ) from exc

    def _chat(self, prompt, esquema, opciones):
        return self._obtener_cliente().chat(
            model=self.nombre_modelo,
            messages=[{"role": "user", "content": prompt}],
            format=esquema_modelo(esquema),
            options=opciones,
            keep_alive=self.keep_alive,
        )

    @staticmethod
    def _parsear_json(contenido):
        if not isinstance(contenido, str) or not contenido.strip():
            raise json.JSONDecodeError("respuesta vacía", "", 0)
        limpio = contenido.strip()
        if limpio.startswith("```"):
            limpio = limpio.removeprefix("```json").removeprefix("```").strip()
            if limpio.endswith("```"):
                limpio = limpio[:-3].strip()
        return json.loads(limpio)


def cliente_ollama_desde_entorno():
    keep_alive = os.getenv("OLLAMA_KEEP_ALIVE", "5m")
    if keep_alive == "0":
        keep_alive = 0
    return ClienteOllama(
        host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        modelo=os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
        temperatura=float(os.getenv("OLLAMA_TEMPERATURE", "0")),
        timeout=float(os.getenv("OLLAMA_TIMEOUT", "300")),
        num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "8192")),
        num_predict=int(os.getenv("OLLAMA_NUM_PREDICT", "2048")),
        keep_alive=keep_alive,
    )
