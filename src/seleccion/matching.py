from typing import Any

from src.modelos.seleccion import (
    Coincidencia, NoticiaCandidata, ReferenciaNoticia, ResultadoMatching, TagSeleccionado
)


def _referencia(noticia: dict[str, Any], indice: int) -> ReferenciaNoticia:
    return ReferenciaNoticia(indice, noticia.get("id"), noticia.get("url"), noticia.get("hash"))


def buscar_noticias(noticias: list[dict[str, Any]], tags: list[TagSeleccionado]) -> ResultadoMatching:
    candidatas = []
    todas = []
    por_tag = {tag.tag: 0 for tag in tags}
    diagnosticos = []
    for indice, noticia in enumerate(noticias):
        body = noticia.get("body")
        if not isinstance(body, str) or not body:
            diagnosticos.append({"codigo": "BODY_INVALIDO", "referencia": indice})
            continue
        referencia = _referencia(noticia, noticia.get("_indice_original", indice))
        coincidencias = []
        comparado = body.casefold()
        for tag in tags:
            for termino in tag.terminos_matching:
                if not isinstance(termino, str) or not termino:
                    diagnosticos.append({"codigo": "TERMINO_INVALIDO", "referencia": indice, "tag": tag.tag})
                    continue
                if termino.casefold() in comparado:
                    coincidencias.append(Coincidencia(tag.tag, termino, referencia))
        tags_coincidentes = {coincidencia.tag for coincidencia in coincidencias}
        # La consulta temática usa AND: la noticia solo entra si contiene al
        # menos un término de cada tag seleccionado. El título y el resto de
        # metadatos nunca participan en esta decisión.
        if tags and tags_coincidentes == {tag.tag for tag in tags}:
            candidatas.append(NoticiaCandidata(dict(noticia), referencia))
            todas.append(coincidencias)
            for tag in {coincidencia.tag for coincidencia in coincidencias}:
                por_tag[tag] += 1
    return ResultadoMatching(candidatas, todas, por_tag, len(candidatas), diagnosticos)
