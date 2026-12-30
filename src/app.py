# app.py
import streamlit as st
import json
from datetime import datetime
from topic import Topic
from providers import analizar as analizar_con_proveedor
from providers.modelos import MODELOS
from instagram.hashtags import texto_con_hashtags
from utils import (
    cargar_noticias,
    cargar_tags,
    filtrar_noticias,
    buscar_noticias_por_titulo,
    guardar_analisis,
    cargar_analisis_historico,
    buscar_analisis_por_titulo,
    eliminar_analisis
)



# Configuración de la página
st.set_page_config(
    page_title="Análisis de Noticias - El Panorama",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Estilos CSS personalizados
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


# Título principal
st.markdown('<p class="main-header">🔍 Análisis Objetivo de Noticias Multi-Medio</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Selecciona tags y define el tema para generar un análisis con IA</p>', unsafe_allow_html=True)


# Sidebar con información
with st.sidebar:
    st.header("ℹ️ Información")
    st.markdown("""
    **El Panorama** - Análisis de Noticias
    
    Esta herramienta permite elegir el modelo para el análisis:
    - Analizar objetivamente noticias de múltiples medios españoles
    - Comparar hechos, coincidencias, divergencias y omisiones
    - Resumir la cobertura y las fuentes de cada medio
    
    ---
    
    **Claves necesarias en el entorno:**
    - `GROQ_API_KEY` para Groq
    - `GEMINI_API_KEY` para Gemini
    
    ---
    
    **Datos**: El Panorama News DB
    """)
    
    st.divider()
    
    modelo_seleccionado = st.selectbox(
        "Modelo de análisis",
        options=list(MODELOS),
        format_func=lambda nombre: f"{nombre} · {MODELOS[nombre]['proveedor']}",
    )
    configuracion_modelo = MODELOS[modelo_seleccionado]
    if not configuracion_modelo["puede_generar_analisis"]:
        st.warning(
            "Este Prompt Guard clasifica texto, pero no genera el análisis TOON. "
            "Selecciona un modelo Gemini para continuar."
        )

# Inicializar estado de sesión
if 'noticias' not in st.session_state:
    st.session_state.noticias = None
if 'tags_disponibles' not in st.session_state:
    st.session_state.tags_disponibles = []
if 'analisis_resultado' not in st.session_state:
    st.session_state.analisis_resultado = None
if 'analisis_historico' not in st.session_state:
    try:
        st.session_state.analisis_historico = cargar_analisis_historico()
    except Exception as e:
        # Un histórico corrupto no debe bloquear el análisis ni tratarse como vacío.
        st.session_state.analisis_historico = []
        st.error(
            f"No se pudo cargar el histórico. No se sobrescribirán sus datos: {e}"
        )
if 'topic' not in st.session_state:
    st.session_state.topic = None
if 'analisis_pendiente_guardar' not in st.session_state:
    st.session_state.analisis_pendiente_guardar = False


# Cargar datos
if st.session_state.noticias is None:
    with st.spinner("📡 Cargando noticias y etiquetas desde GitHub..."):
        try:
            st.session_state.noticias = cargar_noticias()
            st.session_state.tags_disponibles = cargar_tags()
            st.success(f"✅ **{len(st.session_state.noticias)}** noticias cargadas con **{len(st.session_state.tags_disponibles)}** tags disponibles")
        except Exception as e:
            st.error(f"❌ Error al cargar noticias o etiquetas: {str(e)}")
            st.stop()


# Formulario de configuración
with st.container():
    st.subheader("1️⃣ Configuración del Análisis")
    tags_seleccionados = st.multiselect(
        "🏷️ Selecciona los tags del tema a analizar:",
        options=st.session_state.tags_disponibles,
        help="Cada tag seleccionado debe aparecer en los tags o en el texto de la noticia.",
        max_selections=10,
    )
    busqueda_titulo = st.text_input(
        "🔎 Buscar noticias por título (opcional):",
        placeholder="Escribe una palabra o frase del título",
        help="Puedes seleccionar estos resultados aunque no coincidan con los tags.",
    )
    titulo_tema = st.text_input(
        "📝 Define el título del tema:",
        placeholder="Ej: Caso Ábalos y relación con Pedro Sánchez",
        help="Este será el título del análisis generado",
        max_chars=200
    )
    contexto_adicional = st.text_area(
        "🧭 Contexto para orientar el análisis (opcional):",
        placeholder="Indica qué aspecto, periodo o pregunta quieres que la IA tenga especialmente en cuenta.",
        help="Se enviará al modelo junto con los artículos seleccionados.",
        max_chars=2000,
    )


noticias_por_tags = (
    filtrar_noticias(st.session_state.noticias, tags_seleccionados, limite=30)
    if tags_seleccionados
    else []
)
noticias_por_titulo = (
    buscar_noticias_por_titulo(
        st.session_state.noticias, busqueda_titulo, limite=30
    )
    if busqueda_titulo.strip()
    else []
)
indices_por_identidad = {
    id(noticia): indice
    for indice, noticia in enumerate(st.session_state.noticias)
}
indices_por_tags = {
    indices_por_identidad[id(noticia)] for noticia in noticias_por_tags
}
indices_candidatos_ordenados = list(dict.fromkeys(
    [
        *(indices_por_identidad[id(noticia)] for noticia in noticias_por_tags),
        *(indices_por_identidad[id(noticia)] for noticia in noticias_por_titulo),
    ]
))

st.subheader("2️⃣ Selecciona las noticias")
noticias_seleccionadas = []
if not indices_candidatos_ordenados:
    st.info("Selecciona tags o busca una palabra/frase del título para ver noticias.")
else:
    st.caption(
        f"{len(indices_candidatos_ordenados)} noticias disponibles. "
        "Las que coinciden con los tags aparecen seleccionadas inicialmente."
    )
    for indice in indices_candidatos_ordenados:
        noticia = st.session_state.noticias[indice]
        clave_checkbox = f"noticia_seleccionada_{indice}"
        if clave_checkbox not in st.session_state:
            st.session_state[clave_checkbox] = indice in indices_por_tags

        with st.container(border=True):
            st.checkbox(
                f"{noticia.get('title', 'Noticia sin título')} · "
                f"{noticia.get('newspaper', 'Medio desconocido')}",
                key=clave_checkbox,
            )
            fecha = noticia.get("date")
            if fecha:
                try:
                    fecha_dt = datetime.fromisoformat(
                        str(fecha).replace("Z", "+00:00")
                    )
                    formato_fecha = (
                        "%d/%m/%Y %H:%M %Z"
                        if fecha_dt.tzinfo
                        else "%d/%m/%Y %H:%M"
                    )
                    fecha_legible = fecha_dt.strftime(formato_fecha).strip()
                except (TypeError, ValueError):
                    fecha_legible = str(fecha)
                st.caption(f"📅 {fecha_legible}")
            url = noticia.get("url")
            if url:
                st.markdown(f"[Abrir noticia original]({url})")
            with st.expander("Leer cuerpo de la noticia"):
                cuerpo = noticia.get("body") or noticia.get("content") or "Sin cuerpo disponible."
                st.write(
                    texto_con_hashtags(
                        cuerpo,
                        noticia,
                        diccionario_tags=st.session_state.get("tags_disponibles"),
                    )
                )

        if st.session_state[clave_checkbox]:
            noticias_seleccionadas.append(noticia)

    medios_seleccionados = sorted(
        {
            noticia.get("newspaper", "").strip()
            for noticia in noticias_seleccionadas
            if isinstance(noticia, dict)
            and isinstance(noticia.get("newspaper"), str)
            and noticia.get("newspaper", "").strip()
        }
    )
    if len(noticias_seleccionadas) > 30:
        st.warning("Puedes seleccionar como máximo 30 noticias para el análisis.")
    if noticias_seleccionadas and len(medios_seleccionados) < 2:
        st.warning(
            "Se necesitan noticias de al menos 2 periódicos distintos para generar un análisis comparativo. "
            f"Se ha detectado {len(medios_seleccionados)} periódico."
        )
    if noticias_por_tags and noticias_por_titulo:
        coincidencias_adicionales = sum(
            indices_por_identidad[id(noticia)] not in indices_por_tags
            for noticia in noticias_por_titulo
        )
        st.caption(
            f"{len(noticias_por_tags)} coincidencias por tags; "
            f"{coincidencias_adicionales} resultados adicionales por título."
        )


# Verificar si existe análisis previo
if titulo_tema:
    analisis_existente = buscar_analisis_por_titulo(titulo_tema)
    if analisis_existente:
        st.info("ℹ️ Ya existe un análisis con este título. Si guardas el nuevo resultado, actualizará el registro existente.")


# Botón de análisis
st.divider()


col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])


with col_btn2:
    analizar_btn = st.button(
        "🚀 Generar Análisis con IA",
        type="primary",
        disabled=(
            not (noticias_seleccionadas and titulo_tema)
            or len(noticias_seleccionadas) > 30
            or len(medios_seleccionados) < 2
            or not configuracion_modelo["puede_generar_analisis"]
        ),
        use_container_width=True
    )


if analizar_btn:
    noticias_filtradas = noticias_seleccionadas
    medios_unicos = len(medios_seleccionados)
    st.info(
        f"📊 Analizando **{len(noticias_filtradas)}** noticias de "
        f"**{medios_unicos}** medios diferentes..."
    )
    
    topic = Topic.from_selection(
        titulo_tema,
        tags_seleccionados,
        noticias_filtradas,
    )
    st.session_state.topic = topic

    # Análisis con el proveedor seleccionado.
    progress_placeholder = st.empty()
    
    def actualizar_progreso(mensaje):
        progress_placeholder.info(f"🤖 {mensaje}")
    
    with st.spinner(f"🤖 Analizando con {configuracion_modelo['proveedor']}..."):
        try:
            analisis = analizar_con_proveedor(
                modelo_seleccionado,
                *topic.to_provider_inputs(),
                callback_progreso=actualizar_progreso,
                contexto_adicional=contexto_adicional,
            )
            
            # Guardar en sesión
            st.session_state.analisis_resultado = analisis
            st.session_state.topic = topic.with_result(analisis)
            st.session_state.analisis_pendiente_guardar = True

            # La generación no persiste el resultado: el usuario decide si lo guarda.
            progress_placeholder.empty()
            
        except Exception as e:
            progress_placeholder.empty()
            st.error(f"❌ Error en el análisis: {str(e)}")
            st.stop()


# Mostrar resultados si existen
if st.session_state.analisis_resultado:
    analisis = st.session_state.analisis_resultado
    
    st.divider()
    st.header("📋 Resultados del Análisis")
    
    fecha_analisis = analisis.get('fecha_analisis')
    if fecha_analisis:
        st.caption(f"Fecha de análisis: {fecha_analisis}")

    if st.session_state.analisis_pendiente_guardar:
        st.info("Este análisis todavía no se ha guardado en el histórico.")
        if st.button("💾 Guardar análisis", type="primary", key="guardar_analisis_btn"):
            try:
                accion, total = guardar_analisis(analisis)
                st.session_state.analisis_historico = cargar_analisis_historico()
                st.session_state.analisis_pendiente_guardar = False
                if accion == "actualizado":
                    st.success(
                        f"Análisis actualizado en el histórico. Total: {total} análisis guardados."
                    )
                else:
                    st.success(
                        f"Análisis añadido al histórico. Total: {total} análisis guardados."
                    )
            except Exception as e:
                st.error(f"No se pudo guardar el análisis. El resultado sigue disponible en pantalla: {e}")

    # Tabs para organizar resultados
    tab1, tab2, tab3 = st.tabs([
        "📝 Resumen",
        "📊 Estadísticas",
        "💾 JSON Completo"
    ])
    
    with tab1:
        st.subheader(f"📰 {analisis['tema']}")
        secciones = analisis.get('secciones')
        if isinstance(secciones, dict) and secciones:
            titulos_secciones = {
                "contexto": "Contexto",
                "desarrollo": "Desarrollo",
                "cronologia": "Cronología",
                "situacion_actual": "Situación actual",
                "perspectivas_informativas": "Perspectivas informativas",
                "cuestiones_pendientes": "Cuestiones pendientes",
            }
            for clave, titulo in titulos_secciones.items():
                contenido = secciones.get(clave)
                if isinstance(contenido, str) and contenido.strip():
                    st.markdown(f"### {titulo}")
                    st.markdown(contenido)
        else:
            st.write(
                analisis.get(
                    'resumen',
                    analisis.get('resumen_objetivo', 'Sin resumen disponible.')
                )
            )

        if 'hechos_clave' in analisis:
            st.markdown("### 🔎 Hechos clave")
            for hecho in analisis.get('hechos_clave', []):
                st.markdown(f"- {hecho}")

        if 'coincidencias' in analisis or 'puntos_comunes' in analisis:
            st.markdown("### ✅ Coincidencias entre medios")
            coincidencias = analisis.get('coincidencias', analisis.get('puntos_comunes', []))
            for coincidencia in coincidencias:
                st.markdown(f"- {coincidencia}")

    with tab2:
        st.subheader("📊 Estadísticas y medios")
        estadisticas = analisis.get('estadisticas', {})
        medios = analisis.get('medios', {})
        col1, col2 = st.columns(2)
        col1.metric("Artículos analizados", estadisticas.get(
            'total_articulos', estadisticas.get('total_articulos_analizados', 0)
        ))
        col2.metric("Medios analizados", estadisticas.get('total_medios', len(medios)))

        if medios:
            for medio, datos in medios.items():
                with st.expander(f"📰 {medio}"):
                    enfoque = datos.get('enfoque', datos.get('enfoque_principal'))
                    if enfoque:
                        st.write(enfoque)
                    st.metric("Artículos", datos.get('articulos', datos.get('num_articulos', 0)))
                    for url in datos.get('urls', []):
                        st.markdown(f"- [{url}]({url})")
        else:
            for medio, datos in estadisticas.get('distribucion_por_medio', {}).items():
                with st.expander(f"📰 {medio}"):
                    st.metric("Artículos", datos.get('num_articulos', 0))
                    for url in datos.get('urls', []):
                        st.markdown(f"- [{url}]({url})")

    with tab3:
        st.subheader("💾 JSON Completo del Análisis")
        
        # Botón de descarga
        json_str = json.dumps(analisis, indent=2, ensure_ascii=False)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        titulo_safe = "".join(c if c.isalnum() or c in (' ', '_') else '_' for c in titulo_tema)[:50]
        filename = f"analisis_{titulo_safe}_{timestamp}.json"
        
        st.download_button(
            label="⬇️ Descargar JSON",
            data=json_str,
            file_name=filename,
            mime="application/json",
            use_container_width=True
        )
        
        # Mostrar JSON
        st.json(analisis)


# Sección de Histórico de Análisis
st.divider()
st.header("📚 Histórico de Análisis Guardados")


analisis_historico = st.session_state.analisis_historico


if not analisis_historico:
    st.info("No hay análisis guardados todavía. Genera tu primer análisis arriba.")
else:
    st.write(f"**Total de análisis guardados:** {len(analisis_historico)}")
    
    # Selector de análisis histórico
    titulos_historico = [a['tema'] for a in analisis_historico]
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        analisis_seleccionado = st.selectbox(
            "Selecciona un análisis para ver:",
            options=[""] + titulos_historico,
            format_func=lambda x: "-- Selecciona --" if x == "" else x
        )
    
    if analisis_seleccionado and analisis_seleccionado != "":
        # Buscar el análisis completo
        analisis_mostrar = next((a for a in analisis_historico if a['tema'] == analisis_seleccionado), None)
        
        if analisis_mostrar:
            with col2:
                st.write("")
                st.write("")
                exportar_btn = st.button("📥 Exportar", key="export_btn")
                eliminar_btn = st.button("🗑️ Eliminar", key="delete_btn", type="secondary")
            
            # Compatibilidad con registros históricos anteriores al nuevo esquema.
            metadata = analisis_mostrar.get('metadata', {})
            col1, col2 = st.columns(2)
            fecha_guardado = metadata.get('guardado_en') or analisis_mostrar.get('fecha_analisis', 'N/A')
            col1.metric("Fecha", str(fecha_guardado)[:19])
            estadisticas_historico = analisis_mostrar.get('estadisticas', {})
            col2.metric("Artículos", estadisticas_historico.get(
                'total_articulos', estadisticas_historico.get('total_articulos_analizados', 'N/A')
            ))
            
            # Mostrar resumen compacto
            with st.expander("📋 Ver Resumen", expanded=True):
                st.write(analisis_mostrar.get(
                    'resumen', analisis_mostrar.get('resumen_objetivo', 'Sin resumen disponible.')
                ))
                
                col1, col2 = st.columns(2)
                col1.metric("Medios analizados", estadisticas_historico.get(
                    'total_medios', len(analisis_mostrar.get('medios', {}))
                ))
                col2.metric("Divergencias", len(analisis_mostrar.get(
                    'divergencias', analisis_mostrar.get('divergencias_principales', [])
                )))
            
            # Botón para ver completo
            if st.button("👁️ Ver Análisis Completo", key="view_full_btn"):
                st.session_state.analisis_resultado = analisis_mostrar
                st.session_state.analisis_pendiente_guardar = False
                st.rerun()
            
            # Manejo de eliminación
            if eliminar_btn:
                eliminados = eliminar_analisis(analisis_seleccionado)
                if eliminados > 0:
                    st.success(f"🗑️ Análisis '{analisis_seleccionado}' eliminado")
                    st.session_state.analisis_historico = cargar_analisis_historico()
                    st.rerun()
                else:
                    st.error("No se pudo eliminar el análisis")


# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #666; padding: 2rem;'>
    <p><strong>El Panorama</strong> - Análisis de Noticias con IA</p>
    <p>Powered by Gemini | Desarrollado por Alfesito</p>
    <p style='font-size: 0.8rem; margin-top: 0.5rem;'>Análisis gratuito sin límites de cuota</p>
</div>
""", unsafe_allow_html=True)
