import hashlib
import json
from typing import Any
from src.errores import ErrorIncierto


def restricciones_x(texto: str, limite_caracteres=None):
    if not isinstance(texto, str) or not texto:
        raise ValueError("El texto para X no puede estar vacío.")
    if limite_caracteres is not None and len(texto) > limite_caracteres:
        raise ValueError("El texto supera el límite configurado para X.")
    return True


def aprobar_x(texto: str, version, cuenta_destino: str, humano=True):
    if not humano:
        raise ValueError("La aprobación de X debe ser una acción humana explícita.")
    if not cuenta_destino:
        raise ValueError("Falta la cuenta de destino.")
    return {
        "texto_aprobado": texto,
        "version": version,
        "cuenta_destino": cuenta_destino,
        "hash_aprobado": _hash(texto, version, cuenta_destino),
        "hash_contenido": hashlib.sha256(texto.encode("utf-8")).hexdigest(),
        "aprobacion_explicita": True,
    }


def editar_x(borrador, texto=None, **cambios):
    """Edita un borrador y siempre invalida cualquier aprobación previa."""
    if texto is not None:
        borrador.texto = texto
    for campo, valor in cambios.items():
        if campo == "aprobacion":
            continue
        if not hasattr(borrador, campo):
            raise ValueError(f"Campo de borrador X no válido: {campo}.")
        setattr(borrador, campo, valor)
    borrador.version += 1
    borrador.num_caracteres = len(borrador.texto)
    return borrador


def _hash(texto: str, version: Any, cuenta: str) -> str:
    canonico = json.dumps(
        {"texto_exacto": texto, "version": version, "cuenta_destino": cuenta},
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def publicar_aprobado(borrador: dict, aprobacion: dict, publicador, registro=None):
    if not aprobacion.get("aprobacion_explicita"):
        raise ValueError("La publicación requiere aprobación humana explícita.")
    restricciones_x(
        borrador.get("texto"),
        getattr(borrador, "limite_caracteres", None)
        if not isinstance(borrador, dict) else borrador.get("limite_caracteres"),
    )
    texto = borrador.get("texto")
    version = borrador.get("version")
    if texto != aprobacion.get("texto_aprobado"):
        raise ValueError("El texto cambió después de la aprobación.")
    if version != aprobacion.get("version"):
        raise ValueError("La versión del texto cambió después de la aprobación.")
    cuenta = aprobacion.get("cuenta_destino")
    if cuenta != publicador.cuenta_destino:
        raise ValueError("La cuenta de destino no coincide.")
    esperado = _hash(borrador["texto"], borrador["version"], aprobacion["cuenta_destino"])
    hash_aprobado = aprobacion.get("hash_aprobado", esperado)
    if hash_aprobado != esperado:
        raise ValueError("La integridad del texto aprobado no coincide.")
    registro = registro if registro is not None else {}
    clave = f"{aprobacion['cuenta_destino']}:{hash_aprobado}"
    if clave in registro:
        previo = registro[clave]
        if previo.estado in {"publicado", "indeterminado", "publicando"}:
            return previo
    if hasattr(borrador, "num_caracteres") and borrador.num_caracteres != len(texto):
        raise ValueError("La longitud del borrador no es consistente.")
    if not publicador.verificar_permisos() or publicador.cuenta_actual() != cuenta:
        raise ValueError("La cuenta o los permisos no son válidos.")
    resultado = publicador.publicar_texto(texto)
    if resultado.estado == "indeterminado":
        registro[clave] = resultado
        return resultado
    if resultado.estado == "publicado":
        registro[clave] = resultado
    return resultado
