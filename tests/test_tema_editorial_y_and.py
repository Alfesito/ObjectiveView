from src.editorial.consolidacion import consolidar_con_proveedor
from src.editorial.flujo_editorial import FlujoEditorial
from src.modelos.seleccion import TagSeleccionado
from src.proveedores.contrato import ProveedorFalso
from src.seleccion.matching import buscar_noticias
from src.seleccion.revision_noticias import RevisionNoticias


def test_and_exige_todos_los_tags_y_no_usa_el_titulo():
    noticias = [
        {"body": "Gobierno y Senado", "title": "irrelevante"},
        {"body": "Gobierno"},
        {"body": "Senado"},
    ]
    resultado = buscar_noticias(
        noticias,
        [TagSeleccionado("Gobierno", ["Gobierno"]), TagSeleccionado("Senado", ["Senado"])],
    )
    assert [c.referencia.indice_original for c in resultado.candidatas] == [0]


def test_titulo_editorial_se_anade_al_contexto_del_agente():
    resultado = buscar_noticias(
        [{"body": "Gobierno Senado"}],
        [TagSeleccionado("Gobierno", ["Gobierno"]), TagSeleccionado("Senado", ["Senado"])],
    )
    seleccion = RevisionNoticias(resultado).confirmar()

    class Capturador(ProveedorFalso):
        def __init__(self):
            super().__init__([{}])
            self.contexto = None

        def generar_json(self, instrucciones, contexto, esquema=None, temperatura=None):
            self.contexto = contexto
            return {}

    proveedor = Capturador()
    consolidar_con_proveedor(
        seleccion,
        [{"indice_original": 0}],
        [{"claim_id": "c", "estado": "verificada"}],
        proveedor,
        titulo_editorial="Impacto institucional",
    )
    assert proveedor.contexto["titulo_editorial"] == "Impacto institucional"
