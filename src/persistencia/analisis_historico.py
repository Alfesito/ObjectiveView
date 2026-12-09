import json
import os
import tempfile
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


def append_analysis(ruta: str | Path, registro: dict[str, Any]) -> None:
    if is_dataclass(registro):
        registro = asdict(registro)
    else:
        registro = _serializar(registro)
    registro = dict(registro)
    metadata = dict(registro.get("metadata") or {})
    metadata.setdefault("version", 1)
    metadata.setdefault("guardado_en", datetime.now().isoformat())
    registro["metadata"] = metadata
    ruta = Path(ruta)
    if ruta.exists():
        try:
            historico = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("El histórico existente no es JSON válido.") from exc
        if not isinstance(historico, list):
            raise ValueError("El histórico debe tener una raíz array.")
    else:
        historico = []
    contenido = json.dumps(historico + [registro], ensure_ascii=False, indent=2)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, temporal = tempfile.mkstemp(prefix=".analisis-", dir=ruta.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as archivo:
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        comprobado = json.loads(Path(temporal).read_text(encoding="utf-8"))
        if comprobado != historico + [registro]:
            raise ValueError("La validación del fichero temporal no coincide.")
        os.replace(temporal, ruta)
    except Exception:
        try:
            os.unlink(temporal)
        except OSError:
            pass
        raise


def guardar_analisis_consolidado(ruta, consolidado):
    if not isinstance(consolidado, dict) or not consolidado.get("articulos_analizados"):
        raise ValueError("No se puede guardar un análisis consolidado parcial.")
    obligatorios = ("fecha_analisis", "total_articulos", "noticias_analizadas", "metodo")
    if any(campo not in consolidado for campo in obligatorios):
        raise ValueError("El análisis consolidado no cumple el contrato histórico.")
    if consolidado["total_articulos"] != consolidado["noticias_analizadas"]:
        raise ValueError("Los conteos del análisis consolidado no coinciden.")
    append_analysis(ruta, consolidado)


def _serializar(valor):
    if is_dataclass(valor):
        return {k: _serializar(v) for k, v in asdict(valor).items()}
    if isinstance(valor, dict):
        return {k: _serializar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_serializar(v) for v in valor]
    return valor
