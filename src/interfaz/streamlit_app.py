"""Entrada Streamlit opcional; la lógica vive en ``editorial``."""

from html import escape

try:
    import streamlit as st
except ImportError:  # permite importar el paquete sin la dependencia visual
    st = None


CSS_RESPONSIVE = """
:root { color-scheme: light dark; }

html, body {
    width: 100%;
    max-width: 100%;
    overflow-x: hidden;
}

.stApp { min-height: 100vh; width: 100%; }

[data-testid="stMainBlockContainer"],
.block-container {
    box-sizing: border-box;
    width: 100%;
    max-width: 1600px;
    margin-inline: auto;
    padding: clamp(0.75rem, 3vw, 2rem);
    padding-top: clamp(1rem, 3vw, 2rem);
}

[data-testid="stHorizontalBlock"] {
    align-items: flex-start;
    flex-wrap: wrap;
    gap: clamp(0.75rem, 2vw, 1.5rem);
    width: 100%;
}

[data-testid="stColumn"] {
    box-sizing: border-box;
    flex: 1 1 320px;
    min-width: min(100%, 320px);
    max-width: 100%;
}

.st-key-noticia_detalle {
    box-sizing: border-box;
    max-width: 100%;
    overflow-wrap: anywhere;
    border-radius: 0.75rem;
    padding: clamp(0.5rem, 2vw, 1rem);
}

[data-testid="stCheckbox"] label,
[data-testid="stCheckbox"] p {
    overflow-wrap: anywhere;
    white-space: normal;
}

[data-testid="stButton"] button,
[data-testid="stFormSubmitButton"] button,
.open-newspaper {
    max-width: 100%;
    white-space: normal;
}

.open-newspaper {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-sizing: border-box;
    width: 100%;
    margin-block: 0.5rem;
    padding: 0.45rem 0.8rem;
    border: 1px solid rgba(128, 128, 128, 0.45);
    border-radius: 0.5rem;
    background: rgba(128, 128, 128, 0.12);
    color: inherit;
    font: inherit;
    text-align: center;
    text-decoration: none;
    cursor: pointer;
}

.open-newspaper:hover {
    background: rgba(128, 128, 128, 0.22);
    text-decoration: none;
}

textarea, input, select {
    box-sizing: border-box;
    max-width: 100%;
}

.st-key-noticia_detalle textarea {
    min-height: min(50vh, 400px) !important;
    max-width: 100%;
    resize: vertical;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

img, svg, video, iframe { max-width: 100%; height: auto; }

@media (min-width: 900px) {
    [data-testid="stColumn"]:first-child { flex-grow: 3; }
    [data-testid="stColumn"]:last-child { flex-grow: 2; }
    .st-key-noticia_detalle { position: sticky; top: 1rem; }
}

@media (max-width: 768px) {
    [data-testid="stHorizontalBlock"] { flex-direction: column; }

    [data-testid="stColumn"],
    .st-key-noticia_detalle {
        width: 100%;
        flex-basis: 100%;
        min-width: 0;
    }

    [data-testid="stButton"] button,
    [data-testid="stCheckbox"] { width: 100%; }

    .st-key-noticia_detalle textarea { min-height: 45vh !important; }
}

@media (max-width: 420px) {
    [data-testid="stMainBlockContainer"],
    .block-container { padding-inline: 0.65rem; }
    h1 { font-size: clamp(1.6rem, 8vw, 2rem); }
}
"""


def estado_inicial():
    from src.editorial.orquestador import EditorialOrchestrator
    from src.configuracion.ajustes import Configuracion
    try:
        from src.proveedores.ollama_cliente import cliente_ollama_desde_entorno
        proveedor = cliente_ollama_desde_entorno()
    except Exception:
        proveedor = None
    return EditorialOrchestrator(proveedor)


def ejecutar():
    if st is None:
        raise RuntimeError("Streamlit no está instalado.")
    st.set_page_config(
        page_title="Objective View",
        page_icon="📰",
        layout="wide",
        initial_sidebar_state="auto",
    )
    st.markdown(f"<style>{CSS_RESPONSIVE}</style>", unsafe_allow_html=True)
    st.title("Objective View")
    from src.configuracion.ajustes import Configuracion
    if (
        "flujo_editorial" not in st.session_state
        or not hasattr(st.session_state.flujo_editorial, "analisis_individuales")
    ):
        st.session_state.flujo_editorial = estado_inicial()
    flujo = st.session_state.flujo_editorial
    st.caption(f"Estado: {flujo.estado.value}")
    st.info("Flujo editorial supervisado: ninguna publicación se realiza automáticamente.")
    config = Configuracion.desde_entorno()
    titulo_editorial = st.text_input(
        "Título o tema editorial (opcional; solo aporta contexto al análisis)",
        value=flujo.titulo_editorial or "",
    )
    flujo.establecer_titulo_editorial(titulo_editorial)
    with st.expander("Configuración de fuentes"):
        st.write({"noticias_url": config.noticias_url, "tags_url": config.tags_url})
    from src.fuentes.transporte import cargar_json_url
    from src.fuentes.diccionario_tags import cargar_diccionario_tags
    from src.fuentes.noticias import cargar_noticias
    try:
        cache_diccionario = st.session_state.get("diccionario_cache")
        if cache_diccionario is None or cache_diccionario[0] != config.tags_url:
            cache_diccionario = (
                config.tags_url,
                cargar_diccionario_tags(
                    lambda _: cargar_json_url(config.tags_url, "diccionario de tags")
                ),
            )
            st.session_state.diccionario_cache = cache_diccionario
        diccionario = cache_diccionario[1]
        seleccionados = st.multiselect("Tags del diccionario", list(diccionario))
        if st.button("Consultar noticias") and seleccionados:
            noticias = cargar_noticias(
                lambda _: cargar_json_url(config.noticias_url, "fuente de noticias")
            )
            from src.fuentes.noticias import filtrar_noticias_ultimas_24h
            from src.seleccion.matching import buscar_noticias
            from src.seleccion.revision_noticias import RevisionNoticias
            noticias_24h = filtrar_noticias_ultimas_24h(noticias.noticias)
            resultado = buscar_noticias(
                noticias_24h, [diccionario[tag] for tag in seleccionados]
            )
            st.session_state.revision_noticias = RevisionNoticias(resultado)
        revision = st.session_state.get("revision_noticias")
        if revision is not None:
            st.metric("Noticias coincidentes", revision.resultado.total_unicas)
            izquierda, derecha = st.columns([2, 1])
            with izquierda:
                for candidata in revision.resultado.candidatas:
                    indice = candidata.referencia.indice_original
                    noticia = candidata.noticia
                    incluir = st.checkbox(
                        noticia.get("title") or f"Noticia {indice}",
                        value=indice in revision.incluidas,
                        key=f"incluir_{indice}",
                    )
                    if incluir:
                        revision.incluir(indice)
                    else:
                        revision.excluir(indice)
                    st.caption(
                        noticia.get("newspaper") or "Medio no disponible"
                    )
                    if st.button("Ver noticia", key=f"detalle_{indice}"):
                        st.session_state.noticia_detalle = noticia
            with derecha:
                detalle = st.session_state.get("noticia_detalle")
                if detalle:
                    with st.container(border=True, key="noticia_detalle"):
                        url_periodico = detalle.get("url")
                        if isinstance(url_periodico, str) and url_periodico.strip():
                            st.markdown(
                                f'<a class="open-newspaper" role="button" '
                                f'href="{escape(url_periodico, quote=True)}" '
                                f'target="_blank" rel="noopener noreferrer">'
                                f'Abrir en el periodico</a>',
                                unsafe_allow_html=True,
                            )
                        else:
                            st.button("Abrir en el periodico", disabled=True)
                        titulo = detalle.get("title") or ""
                        subtitulo = detalle.get("subtitle") or ""
                        cuerpo = detalle.get("body") or ""
                        contenido_noticia = "\n\n".join(
                            parte
                            for parte in (titulo, subtitulo, cuerpo)
                            if parte
                        )
                        st.text_area(
                            "Noticia",
                            value=contenido_noticia,
                            disabled=True,
                            height=400,
                            key="detalle_contenido",
                        )
            if st.button("Confirmar selección", disabled=not revision.incluidas):
                flujo.seleccionar(revision.confirmar())
                st.success("Selección congelada.")
        if flujo.estado.value == "NEWS_SELECTED":
            if st.button("Analizar noticias confirmadas"):
                flujo.analizar()
                st.success("Análisis individuales completados.")
        if flujo.estado.value == "ANALYSIS_COMPLETED":
            if st.button("Generar análisis consolidado"):
                flujo.consolidar(titulo_editorial)
                st.json(flujo.analisis_consolidado)
        if flujo.estado.value in {"CONSOLIDATED", "WRITING"}:
            if st.button("Redactar artículo"):
                flujo.redactar()
        if flujo.articulo is not None:
            st.subheader("Artículo editorial")
            st.write(flujo.articulo)
        if flujo.estado.value == "WAITING_FINAL_APPROVAL":
            st.subheader("Confirmación humana final")
            st.write("Revise el análisis consolidado y el artículo antes de guardarlo.")
            if st.button("Confirmar resultado editorial"):
                flujo.aprobar_resultado(True)
        if flujo.estado.value == "COMPLETED":
            if st.button("Guardar análisis consolidado"):
                flujo.persistir(config.ruta_historico)
                st.success("Análisis consolidado guardado en el histórico.")
    except Exception as exc:
        st.error(str(exc))
    st.caption("Ollama debe estar activo para ejecutar los agentes; no hay publicación automática.")


if __name__ == "__main__":
    ejecutar()
