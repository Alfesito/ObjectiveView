import ast
import json

import pytest

from src.agentes.news_editor import redactar
from src.errores import ErrorProveedor
from src.editorial.flujo_editorial import FlujoEditorial
from src.integraciones.publicador_x_falso import PublicadorXFalso
from src.integraciones.x_publisher import (
    aprobar_x, publicar_aprobado,
)
from src.modelos.articulo import ArticuloEditorial
from src.modelos.consolidado import AnalisisConsolidado
from src.modelos.seleccion import Noticia
from src.proveedores.contrato import ProveedorFalso, validar_respuesta


def test_modelos_rechazan_datos_invalidos_y_conservan_originales():
    with pytest.raises(ValueError):
        Noticia(0, "")
    noticia = Noticia(0, "body", title="título", extras={"nuevo": 1})
    assert noticia.title == "título"
    assert noticia.extras["nuevo"] == 1
    with pytest.raises(ValueError):
        AnalisisConsolidado("tema", "ahora", 0)


def test_news_editor_rechaza_salida_incompleta():
    proveedor = ProveedorFalso([{"titular": "Solo titular"}])
    with pytest.raises(ErrorProveedor):
        redactar({"tema": "tema"}, [], proveedor)


def test_aprobacion_x_se_invalida_si_cambia_version_o_texto():
    publicador = PublicadorXFalso("cuenta")
    texto = "texto"
    aprobacion = aprobar_x(texto, 1, "cuenta")
    publicar_aprobado({"texto": texto, "version": 1}, aprobacion, publicador)
    with pytest.raises(ValueError):
        publicar_aprobado({"texto": texto + " editado", "version": 1}, aprobacion, publicador)


def test_indeterminado_no_se_reintenta():
    publicador = PublicadorXFalso("cuenta", respuesta="indeterminado")
    texto = "texto"
    aprobacion = aprobar_x(texto, 1, "cuenta")
    registro = {}
    primero = publicar_aprobado({"texto": texto, "version": 1}, aprobacion, publicador, registro)
    segundo = publicar_aprobado({"texto": texto, "version": 1}, aprobacion, publicador, registro)
    assert primero.estado == segundo.estado == "indeterminado"
    assert publicador.intentos == 1


def test_logica_no_importa_streamlit():
    for ruta in (
        "src/editorial/flujo_editorial.py",
        "src/seleccion/matching.py",
        "src/persistencia/analisis_historico.py",
    ):
        arbol = ast.parse(open(ruta, encoding="utf-8").read())
        assert not any(
            isinstance(n, ast.Import) and any(a.name == "streamlit" for a in n.names)
            for n in ast.walk(arbol)
        )


def test_configuracion_de_publicacion_no_guarda_secretos_en_resultado():
    publicador = PublicadorXFalso("cuenta", respuesta="error")
    aprobacion = aprobar_x("texto", 1, "cuenta")
    resultado = publicar_aprobado({"texto": "texto", "version": 1}, aprobacion, publicador)
    assert "SECRETO" not in repr(resultado)
