from datetime import datetime, timedelta, timezone

from src.fuentes.noticias import es_noticia_reciente, filtrar_noticias_ultimas_24h


AHORA = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)


def noticia(date, **extra):
    return {"date": date, **extra}


def iso(momento):
    return momento.isoformat().replace("+00:00", "Z")


def test_solo_admite_fechas_validas_con_menos_de_24_horas():
    assert es_noticia_reciente(noticia(iso(AHORA - timedelta(seconds=1))), AHORA)
    assert es_noticia_reciente(
        noticia(iso(AHORA - timedelta(hours=23, minutes=59))), AHORA
    )
    assert not es_noticia_reciente(
        noticia(iso(AHORA - timedelta(hours=24))), AHORA
    )
    assert not es_noticia_reciente(
        noticia(iso(AHORA - timedelta(hours=24, seconds=1))), AHORA
    )
    assert not es_noticia_reciente(noticia(iso(AHORA + timedelta(seconds=1))), AHORA)
    assert not es_noticia_reciente(noticia(iso(AHORA - timedelta(hours=48))), AHORA)


def test_fechas_invalidas_ausentes_o_no_textuales_se_excluyen():
    for valor in (None, "", "no es fecha", 123):
        assert not es_noticia_reciente(noticia(valor), AHORA)
    assert not es_noticia_reciente({}, AHORA)
    assert es_noticia_reciente(noticia("2026-12-09T11:00:00"), AHORA)


def test_fechas_con_zona_horaria_se_comparan_en_utc():
    hace_una_hora = (AHORA - timedelta(hours=1)).astimezone(timezone(timedelta(hours=1)))
    assert es_noticia_reciente(noticia(hace_una_hora.isoformat()), AHORA)


def test_filtrado_conserva_la_noticia_original_completa():
    reciente = noticia(iso(AHORA - timedelta(minutes=5)), id="n1", body="todo", title="T")
    antigua = noticia(iso(AHORA - timedelta(hours=25)), id="n2")
    resultado = filtrar_noticias_ultimas_24h([reciente, antigua], AHORA)
    assert resultado == [reciente]
    assert resultado[0] is reciente
