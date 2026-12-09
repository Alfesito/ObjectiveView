import json

from src.editorial.flujo_editorial import FlujoEditorial
from src.fuentes.diccionario_tags import cargar_diccionario_tags
from src.fuentes.noticias import cargar_noticias
from src.integraciones.publicador_x_falso import PublicadorXFalso
from src.integraciones.x_publisher import publicar_aprobado, _hash
from src.modelos.seleccion import TagSeleccionado
from src.proveedores.contrato import ProveedorFalso
from src.seleccion.matching import buscar_noticias
from src.seleccion.revision_noticias import RevisionNoticias
from src.persistencia.analisis_historico import append_analysis


def test_flujo_local_completo_con_fakes(tmp_path):
    diccionario = cargar_diccionario_tags(
        lambda _: {"Gobierno": {"title": 1, "subtitle": 0, "total": 1}}
    )
    noticias = cargar_noticias(
        lambda _: [
            {
                "id": "n1",
                "newspaper": "Medio",
                "title": "Titular",
                "body": "El Gobierno anuncia una medida.",
                "url": "https://ejemplo.test/n1",
            }
        ]
    )
    resultado = buscar_noticias(noticias.noticias, list(diccionario.values()))
    seleccion = RevisionNoticias(resultado).confirmar()

    flujo = FlujoEditorial()
    flujo.confirmar(seleccion)
    analisis = flujo.analizar_individual()
    assert len(analisis) == 1

    consolidado = flujo.consolidar()
    ruta = tmp_path / "data" / "analisis_historico.json"
    append_analysis(ruta, consolidado)
    historico = json.loads(ruta.read_text(encoding="utf-8"))
    assert len(historico) == 1
    assert historico[0]["metadata"]["version"] == 1

    flujo.redactar()
    flujo.aprobar_articulo()
    borrador = flujo.preparar_x()
    publicador = PublicadorXFalso("cuenta")
    aprobacion = {
        "texto_aprobado": borrador.texto,
        "version": borrador.version,
        "cuenta_destino": "cuenta",
        "hash_aprobado": _hash(borrador.texto, borrador.version, "cuenta"),
        "aprobacion_explicita": True,
    }
    resultado_publicacion = publicar_aprobado(
        {"texto": borrador.texto, "version": borrador.version},
        aprobacion,
        publicador,
    )
    assert resultado_publicacion.estado == "publicado"
