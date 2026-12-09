from dataclasses import asdict, is_dataclass


def compactar_noticia(noticia):
    """Contexto editorial mínimo: solo los campos necesarios para el análisis."""
    campos = ("title", "subtitle", "body")
    return {campo: noticia[campo] for campo in campos if campo in noticia}


def serializar(valor):
    if is_dataclass(valor):
        return asdict(valor)
    if hasattr(valor, "model_dump"):
        return valor.model_dump()
    if hasattr(valor, "dict"):
        return valor.dict()
    if isinstance(valor, dict):
        return {clave: serializar(v) for clave, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [serializar(v) for v in valor]
    return valor


def compactar_consolidado(consolidado):
    datos = serializar(consolidado)
    if not isinstance(datos, dict):
        return datos
    copia = dict(datos)
    articulos = copia.pop("articulos_analizados", [])
    copia["referencias_articulos"] = [
        {
            clave: noticia[clave]
            for clave in ("_indice_original", "id", "newspaper", "date", "url")
            if clave in noticia
        }
        for noticia in articulos
        if isinstance(noticia, dict)
    ]
    return copia


def compactar_analisis_para_consolidacion(analisis):
    """Reduce los análisis individuales sin reenviar cuerpos ni metadatos."""
    resultado = []
    for individual in analisis:
        datos = serializar(individual)
        if not isinstance(datos, dict):
            continue
        afirmaciones = datos.get("afirmaciones") or []
        resultado.append({
            "resumen": datos.get("resumen"),
            "actores": (datos.get("actores") or [])[:5],
            "hechos": (datos.get("hechos") or [])[:5],
            "incertidumbres": (datos.get("incertidumbres") or [])[:5],
            "afirmaciones": [
                {
                    "claim_id": claim.get("claim_id"),
                    "texto": claim.get("texto"),
                    "tipo": claim.get("tipo"),
                }
                for claim in afirmaciones[:5]
                if isinstance(claim, dict)
            ],
        })
    return resultado
