from copy import deepcopy

from src.modelos.seleccion import ResultadoMatching, SeleccionConfirmada


class RevisionNoticias:
    def __init__(self, resultado: ResultadoMatching):
        self.resultado = resultado
        self.incluidas = {c.referencia.indice_original for c in resultado.candidatas}

    def incluir(self, indice: int):
        if not any(c.referencia.indice_original == indice for c in self.resultado.candidatas):
            raise ValueError("Solo se pueden incluir noticias candidatas.")
        self.incluidas.add(indice)

    def excluir(self, indice: int):
        self.incluidas.discard(indice)

    def confirmar(self) -> SeleccionConfirmada:
        if not self.incluidas:
            raise ValueError("No se puede confirmar una selección vacía.")
        noticias = []
        coincidencias = []
        for candidata, relaciones in zip(self.resultado.candidatas, self.resultado.coincidencias):
            if candidata.referencia.indice_original in self.incluidas:
                noticias.append(deepcopy(candidata.noticia))
                coincidencias.extend(deepcopy(relaciones))
        tags = []
        vistos = set()
        for relacion in coincidencias:
            if relacion.tag not in vistos:
                tags.append(relacion.tag)
                vistos.add(relacion.tag)
        from src.modelos.seleccion import TagSeleccionado
        return SeleccionConfirmada(
            [TagSeleccionado(tag, [tag]) for tag in tags],
            noticias,
            coincidencias,
            deepcopy(self.resultado.diagnosticos),
        )
