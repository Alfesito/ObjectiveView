import pytest

from src.integraciones.x_publisher import aprobar_x, restricciones_x


def test_aprobacion_x_es_exacta_y_humana():
    aprobacion = aprobar_x("texto", 2, "cuenta")
    assert aprobacion["texto_aprobado"] == "texto"
    assert aprobacion["version"] == 2
    with pytest.raises(ValueError):
        aprobar_x("texto", 2, "cuenta", humano=False)


def test_restricciones_x_no_modifica_el_texto():
    assert restricciones_x(" hola ", 6)
    with pytest.raises(ValueError):
        restricciones_x("demasiado largo", 3)
