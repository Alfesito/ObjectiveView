from copy import deepcopy
from enum import StrEnum

from src.agentes.article_analyst import analizar_noticia
from src.agentes.news_editor import redactar
from src.editorial.consolidacion import consolidar, consolidar_con_proveedor
from src.errores import ErrorProveedor
from src.persistencia.analisis_historico import guardar_analisis_consolidado
from src.observabilidad.rendimiento import medir_fase


class EstadoEjecucion(StrEnum):
    NEWS_SELECTED = "NEWS_SELECTED"
    ANALYZING = "ANALYZING"
    ANALYSIS_COMPLETED = "ANALYSIS_COMPLETED"
    CONSOLIDATING = "CONSOLIDATING"
    CONSOLIDATED = "CONSOLIDATED"
    WRITING = "WRITING"
    WAITING_FINAL_APPROVAL = "WAITING_FINAL_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class EditorialOrchestrator:
    """Orquesta el flujo; el LLM nunca decide transiciones."""

    def __init__(self, cliente_llm):
        self.cliente_llm = cliente_llm
        self.estado = EstadoEjecucion.NEWS_SELECTED
        self.seleccion = None
        self.analisis_individuales = []
        self.analisis_consolidado = None
        self.articulo = None
        self.titulo_editorial = None
        self.diagnosticos = []
        self.mediciones = {}

    def establecer_titulo_editorial(self, titulo):
        if titulo is not None and not isinstance(titulo, str):
            raise ValueError("El título editorial debe ser texto.")
        self.titulo_editorial = titulo.strip() if titulo else None
        return self.titulo_editorial

    def seleccionar(self, seleccion):
        if not seleccion or not seleccion.noticias:
            raise ValueError("La selección no puede estar vacía.")
        self.seleccion = deepcopy(seleccion)
        self.estado = EstadoEjecucion.NEWS_SELECTED

    def analizar(self):
        self._requiere(EstadoEjecucion.NEWS_SELECTED)
        self.estado = EstadoEjecucion.ANALYZING
        try:
            self.analisis_individuales = []
            for posicion, noticia in enumerate(self.seleccion.noticias):
                with medir_fase(
                    self.mediciones, f"article_analyst_{posicion}", noticia
                ):
                    self.analisis_individuales.append(
                        analizar_noticia(noticia, self.cliente_llm)
                    )
        except Exception as exc:
            self.estado = EstadoEjecucion.FAILED
            self.diagnosticos.append({"fase": "analisis", "mensaje": str(exc)})
            raise
        self.estado = EstadoEjecucion.ANALYSIS_COMPLETED
        return self.analisis_individuales

    def consolidar(self, titulo_editorial=None):
        self._requiere(EstadoEjecucion.ANALYSIS_COMPLETED)
        self.establecer_titulo_editorial(titulo_editorial)
        self.estado = EstadoEjecucion.CONSOLIDATING
        evidencias = []
        contexto = {
            "analisis_individuales": self.analisis_individuales,
            "titulo_editorial": self.titulo_editorial,
        }
        with medir_fase(self.mediciones, "consolidator", contexto):
            if self.cliente_llm is not None:
                self.analisis_consolidado = consolidar_con_proveedor(
                    self.seleccion,
                    self.analisis_individuales,
                    evidencias,
                    self.cliente_llm,
                    self.titulo_editorial,
                )
            else:
                self.analisis_consolidado = consolidar(
                    self.seleccion, self.analisis_individuales, evidencias
                )
        self.analisis_consolidado["titulo_editorial"] = self.titulo_editorial
        self.estado = EstadoEjecucion.CONSOLIDATED
        return self.analisis_consolidado

    def redactar(self):
        if self.estado not in {EstadoEjecucion.CONSOLIDATED, EstadoEjecucion.WRITING}:
            raise ValueError(f"El estado actual no permite redactar: {self.estado}.")
        self.estado = EstadoEjecucion.WRITING
        contexto = {
            "analisis": self.analisis_consolidado,
            "titulo_editorial": self.titulo_editorial,
        }
        with medir_fase(self.mediciones, "news_editor", contexto):
            self.articulo = redactar(
                self.analisis_consolidado,
                [],
                self.cliente_llm,
                self.titulo_editorial,
            )
        self.estado = EstadoEjecucion.WAITING_FINAL_APPROVAL
        return self.articulo

    def aprobar_resultado(self, aprobado_por_humano):
        self._requiere(EstadoEjecucion.WAITING_FINAL_APPROVAL)
        if not aprobado_por_humano:
            raise ValueError("La confirmación final debe ser humana y explícita.")
        self.estado = EstadoEjecucion.COMPLETED

    def persistir(self, ruta):
        self._requiere(EstadoEjecucion.COMPLETED)
        return guardar_analisis_consolidado(ruta, self.analisis_consolidado)

    def _requiere(self, estado):
        if self.estado != estado:
            raise ValueError(f"El estado actual no permite esta operación: {self.estado}.")
