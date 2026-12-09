import json
import urllib.request
from src.errores import ErrorFuente


def cargar_json_url(url: str, nombre: str = "fuente", timeout: float = 20):
    try:
        solicitud = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(solicitud, timeout=timeout) as respuesta:
            if not 200 <= respuesta.status < 300:
                raise ErrorFuente(f"{nombre}: estado HTTP no satisfactorio.")
            return json.loads(respuesta.read().decode("utf-8"))
    except ErrorFuente:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ErrorFuente(f"{nombre}: la respuesta no contiene JSON UTF-8 válido.") from exc
    except Exception as exc:
        raise ErrorFuente(f"No se pudo cargar {nombre}: {exc}") from exc
