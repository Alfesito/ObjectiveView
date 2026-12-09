"""Contratos Pydantic que cruzan la frontera con Ollama."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ContratoBase(BaseModel):
    if hasattr(BaseModel, "model_validate"):
        model_config = ConfigDict(extra="ignore")
    else:
        class Config:
            extra = "ignore"


def exportar_modelo(modelo):
    return modelo.model_dump() if hasattr(modelo, "model_dump") else modelo.dict()


def esquema_modelo(modelo):
    return modelo.model_json_schema() if hasattr(modelo, "model_json_schema") else modelo.schema()


def validar_modelo(modelo, datos):
    return modelo.model_validate(datos) if hasattr(modelo, "model_validate") else modelo.parse_obj(datos)


class AfirmacionLLM(ContratoBase):
    claim_id: str
    texto: str
    pasaje_apoyo: str | None = None
    tipo: Literal["hecho", "opinion", "atribuida", "interpretacion", "desconocida"] = "desconocida"
    hablante: str | None = None


class AnalisisIndividualLLM(ContratoBase):
    """Salida deliberadamente compacta para evitar JSON truncado."""
    resumen: str | None = None
    actores: list[str] = Field(default_factory=list)
    hechos: list[str] = Field(default_factory=list)
    incertidumbres: list[str] = Field(default_factory=list)
    afirmaciones: list[AfirmacionLLM] = Field(default_factory=list)


class Analisis5W1H(ContratoBase):
    """Estructura fija: evita que el modelo convierta actores en claves."""

    que: str | None
    quien: str | None
    cuando: str | None
    donde: str | None
    por_que: str | None
    como: str | None


class AnalisisConsolidadoLLM(ContratoBase):
    """Solo contenido editorial; los metadatos los construye Python."""
    resumen_objetivo: str | None = None
    analisis_5w1h: Analisis5W1H | None = None
    puntos_comunes: list[str] | None = None
    divergencias: list[str] | None = None


class ArticuloLLM(ContratoBase):
    titular: str
    subtitulo: str | None = None
    entradilla: str
    cuerpo: str
    contexto: str
    atribuciones: list[dict[str, Any]] = Field(default_factory=list)
    referencias: list[dict[str, Any]] = Field(default_factory=list)
    incertidumbres: list[str] = Field(default_factory=list)


