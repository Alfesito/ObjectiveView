from copy import deepcopy

from src.agentes.article_analyst import analizar_noticia
from src.agentes.news_editor import redactar
from src.agentes.social_media_editor import adaptar
from src.editorial.consolidacion import consolidar, consolidar_con_proveedor
from src.modelos.articulo import AprobacionEditorial
from src.modelos.flujo import EstadoFlujoEditorial


class FlujoEditorial:
    def __init__(self, proveedor=None, max_iteraciones=1):
        self.proveedor = proveedor
        self.max_iteraciones = max_iteraciones
        self.estado = EstadoFlujoEditorial()
        self.seleccion = None
        self.analisis = []
        self.consolidado = None
        self.articulo = None
        self.aprobacion_editorial = None
        self.borrador_x = None
        self.aprobacion_x = None
        self.resultado_publicacion = None
        self.titulo_editorial = None
        self.confirmacion_final = False

    def establecer_titulo_editorial(self, titulo):
        if titulo is not None and not isinstance(titulo, str):
            raise ValueError("El título editorial debe ser texto.")
        self.titulo_editorial = titulo.strip() if titulo else None
        return self.titulo_editorial

    def cargar_dictionary(self, diccionario):
        self.diccionario = dict(diccionario)
        return self.diccionario

    def buscar(self, noticias, tags):
        from src.seleccion.matching import buscar_noticias
        seleccionados = [self.diccionario[tag] for tag in tags] if hasattr(self, "diccionario") else tags
        self.resultado_matching = buscar_noticias(noticias, seleccionados)
        return self.resultado_matching

    def actualizar_inclusion(self, revision, indice, incluir):
        if incluir:
            revision.incluir(indice)
        else:
            revision.excluir(indice)
        return revision

    def confirmar(self, seleccion):
        if not seleccion or not seleccion.noticias:
            raise ValueError("Debe confirmar al menos una noticia.")
        self.seleccion = deepcopy(seleccion)
        self.estado.transicionar("seleccion_confirmada")

    def analizar_individual(self):
        if self.seleccion is None:
            raise ValueError("Debe confirmar la selección antes del análisis.")
        self.estado.transicionar("analisis_en_proceso")
        self.analisis = [analizar_noticia(n, self.proveedor) for n in self.seleccion.noticias]
        self.estado.transicionar("analisis_completado")
        return self.analisis

    def consolidar(self, titulo_editorial=None):
        if self.estado.estado != "analisis_completado":
            raise ValueError("Debe completar los análisis individuales antes de consolidar.")
        if titulo_editorial is not None:
            self.establecer_titulo_editorial(titulo_editorial)
        evidencias = []
        if self.proveedor is not None:
            self.consolidado = consolidar_con_proveedor(
                self.seleccion,
                self.analisis,
                evidencias,
                self.proveedor,
                self.titulo_editorial,
            )
        else:
            self.consolidado = consolidar(self.seleccion, self.analisis, evidencias)
        self.consolidado["titulo_editorial"] = self.titulo_editorial
        self.estado.transicionar("redaccion_en_proceso")
        return self.consolidado

    def generar_y_persistir_consolidado(self, ruta):
        from src.persistencia.analisis_historico import guardar_analisis_consolidado
        consolidado = self.consolidar()
        guardar_analisis_consolidado(ruta, consolidado)
        return consolidado

    def redactar(self):
        if self.consolidado is None:
            raise ValueError("No hay análisis consolidado.")
        self.articulo = redactar(
            self.consolidado,
            [],
            self.proveedor,
            self.titulo_editorial,
        )
        self.estado.transicionar("articulo_borrador")
        # La revisión final la realiza una persona, fuera del pipeline LLM.
        return self.articulo

    def aprobar_articulo(self):
        if self.articulo is None:
            raise ValueError("No hay artículo para aprobar.")
        self.aprobacion_editorial = AprobacionEditorial(self.articulo.version, True)
        self.estado.transicionar("articulo_aprobado_humano")
        self.confirmacion_final = True

    def guardar_consolidado(self, ruta):
        if not self.confirmacion_final:
            raise ValueError("Falta la confirmación humana final.")
        from src.persistencia.analisis_historico import guardar_analisis_consolidado
        return guardar_analisis_consolidado(ruta, self.consolidado)

    def revisar(self):
        if self.articulo is None:
            raise ValueError("No hay artículo que revisar.")
        return self.articulo

    def editar_articulo(self, **cambios):
        if self.articulo is None:
            raise ValueError("No hay artículo que editar.")
        for campo, valor in cambios.items():
            if not hasattr(self.articulo, campo):
                raise ValueError(f"Campo de artículo no válido: {campo}.")
            setattr(self.articulo, campo, valor)
        self.articulo.version += 1
        self.aprobacion_editorial = None
        return self.articulo

    def preparar_x(self):
        if not self.aprobacion_editorial:
            raise ValueError("Falta aprobación editorial humana.")
        self.borrador_x = adaptar(self.articulo, self.aprobacion_editorial)
        self.estado.transicionar("borrador_x")
        return self.borrador_x

    def editar_x(self, texto=None, **cambios):
        from src.integraciones.x_publisher import editar_x
        self.borrador_x = editar_x(self.borrador_x, texto, **cambios)
        self.aprobacion_x = None
        self.estado.estado = "aprobacion_x_pendiente"
        return self.borrador_x

    def aprobar_x(self, cuenta_destino, humano=True):
        if self.borrador_x is None:
            raise ValueError("No hay borrador X.")
        from src.integraciones.x_publisher import aprobar_x
        self.aprobacion_x = aprobar_x(
            self.borrador_x.texto, self.borrador_x.version, cuenta_destino, humano
        )
        self.estado.transicionar("aprobacion_x_pendiente") if self.estado.estado == "borrador_x" else None
        self.estado.transicionar("x_aprobado")
        return self.aprobacion_x

    def publicar(self, publicador, registro=None):
        if self.aprobacion_x is None or self.estado.estado != "x_aprobado":
            raise ValueError("Falta aprobación X.")
        from src.integraciones.x_publisher import publicar_aprobado
        self.estado.transicionar("publicando")
        try:
            self.resultado_publicacion = publicar_aprobado(
                self.borrador_x.__dict__, self.aprobacion_x, publicador, registro
            )
        except Exception:
            self.estado.estado = "error"
            raise
        if self.resultado_publicacion.estado == "publicado":
            self.estado.transicionar("publicado")
        else:
            self.estado.estado = "error"
        return self.resultado_publicacion
