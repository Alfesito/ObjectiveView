# app.py
import streamlit as st
import json
from datetime import datetime
from src.topic import Topic
from src.providers import analizar as analizar_con_proveedor
from src.providers.modelos import MODELOS
from src.utils import (
    cargar_noticias,
    cargar_tags,
    filtrar_noticias,
    guardar_analisis,
    cargar_analisis_historico,
    buscar_analisis_por_titulo,
    eliminar_analisis,
    exportar_analisis_individual
)
from src.visualization_utils import (
    generar_resumen_ejecutivo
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
    st.session_state.analisis_historico = cargar_analisis_historico()
if 'topic' not in st.session_state:
    st.session_state.topic = None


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
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Selector de tags
        tags_seleccionados = st.multiselect(
            "🏷️ Selecciona los tags del tema a analizar:",
            options=st.session_state.tags_disponibles,
            help="Solo se analizarán noticias que incluyan todos los tags seleccionados.",
            max_selections=10
        )
    
    with col2:
        # Contador de noticias
        if tags_seleccionados:
            noticias_temp_todas = filtrar_noticias(
                st.session_state.noticias, tags_seleccionados, limite=None
            )
            total_encontradas = len(noticias_temp_todas)
            noticias_a_analizar = min(total_encontradas, 30)
            
            # Obtener medios de las 30 más recientes
            noticias_temp = filtrar_noticias(st.session_state.noticias, tags_seleccionados, limite=30)
            medios_diferentes = len(set([n['newspaper'] for n in noticias_temp]))
            
            st.metric("📰 Noticias encontradas", total_encontradas)
            
            if total_encontradas > 30:
                st.metric("🔍 Se analizarán", "30 (más recientes)", delta=f"-{total_encontradas - 30}")
                st.info(f"ℹ️ Se usarán las 30 noticias más recientes")
            else:
                st.metric("🔍 Se analizarán", noticias_a_analizar)
            
            st.metric("📺 Medios diferentes", medios_diferentes)
    
    # Input de título
    titulo_tema = st.text_input(
        "📝 Define el título del tema:",
        placeholder="Ej: Caso Ábalos y relación con Pedro Sánchez",
        help="Este será el título del análisis generado",
        max_chars=200
    )


# Verificar si existe análisis previo
if titulo_tema:
    analisis_existente = buscar_analisis_por_titulo(titulo_tema)
    if analisis_existente:
        st.info("ℹ️ Ya existe un análisis con este título. Si generas uno nuevo, se sobrescribirá.")


# Botón de análisis
st.divider()


col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])


with col_btn2:
    analizar_btn = st.button(
        "🚀 Generar Análisis con IA",
        type="primary",
        disabled=(
            not (tags_seleccionados and titulo_tema)
            or not configuracion_modelo["puede_generar_analisis"]
        ),
        use_container_width=True
    )


if analizar_btn:
    # Filtrar noticias (automáticamente limita a 30 más recientes)
    noticias_filtradas = filtrar_noticias(st.session_state.noticias, tags_seleccionados, limite=30)
    
    if len(noticias_filtradas) == 0:
        st.error("❌ No se encontraron noticias con los tags seleccionados")
        st.stop()
    
    # Contar total antes del límite
    total_sin_limite = len(
        filtrar_noticias(st.session_state.noticias, tags_seleccionados, limite=None)
    )
    
    medios_unicos = len(set([n['newspaper'] for n in noticias_filtradas]))
    
    if total_sin_limite > 30:
        st.info(f"📊 Analizando las **30 noticias más recientes** de {total_sin_limite} encontradas, de **{medios_unicos}** medios diferentes...")
    else:
        st.info(f"📊 Analizando **{len(noticias_filtradas)}** noticias de **{medios_unicos}** medios diferentes...")
    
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
                callback_progreso=actualizar_progreso
            )
            
            # Guardar en sesión
            st.session_state.analisis_resultado = analisis
            st.session_state.topic = topic.with_result(analisis)
            
            # Limpiar placeholder de progreso
            progress_placeholder.empty()
            
            # Guardar en archivo con persistencia
            try:
                accion, total = guardar_analisis(analisis)
                
                if accion == "actualizado":
                    st.success(f"✅ Análisis completado y **actualizado** en el histórico (Total: {total} análisis guardados)")
                else:
                    st.success(f"✅ Análisis completado y **añadido** al histórico (Total: {total} análisis guardados)")
                
                # Actualizar histórico en sesión
                st.session_state.analisis_historico = cargar_analisis_historico()
                
            except Exception as e:
                st.warning(f"⚠️ Análisis completado pero no se pudo guardar en archivo: {str(e)}")
            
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
    
    # Tabs para organizar resultados
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📝 Resumen",
        "📊 Estadísticas",
        "🚫 Omisiones",
        "🔄 Divergencias",
        "💾 JSON Completo"
    ])
    
    with tab1:
        st.markdown(generar_resumen_ejecutivo(analisis))
        st.markdown("---")
        st.subheader(f"📰 {analisis['tema']}")
        st.write(analisis.get('resumen', analisis.get('resumen_objetivo', 'Sin resumen disponible.')))

        st.markdown("### 🔎 Hechos clave")
        for hecho in analisis.get('hechos_clave', []):
            st.markdown(f"- {hecho}")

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
                    st.write(datos.get('enfoque', datos.get('enfoque_principal', '')))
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
        st.subheader("🚫 Omisiones relevantes")
        omisiones = analisis.get('omisiones_relevantes', analisis.get('omisiones_importantes', []))
        if omisiones:
            for omision in omisiones:
                informacion = omision.get('informacion', omision.get('informacion_omitida', ''))
                st.warning(f"**{omision.get('medio', 'Medio')}**: {informacion}")
        else:
            st.info("No se han identificado omisiones relevantes.")

    with tab4:
        st.subheader("🔄 Divergencias entre medios")
        divergencias = analisis.get('divergencias', analisis.get('divergencias_principales', []))
        if divergencias:
            for indice, divergencia in enumerate(divergencias, 1):
                with st.expander(f"{indice}. {divergencia.get('aspecto', 'Aspecto')}"):
                    perspectivas = divergencia.get(
                        'perspectivas', divergencia.get('perspectivas_medios', {})
                    )
                    if isinstance(perspectivas, dict):
                        for medio, perspectiva in perspectivas.items():
                            st.markdown(f"**{medio}:** {perspectiva}")
                    else:
                        st.write(perspectivas)
        else:
            st.info("No se han identificado divergencias relevantes.")

    with tab5:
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
                st.rerun()
            
            # Manejo de exportación
            if exportar_btn:
                try:
                    filename = exportar_analisis_individual(analisis_mostrar)
                    with open(filename, 'r', encoding='utf-8') as f:
                        contenido = f.read()
                    st.download_button(
                        label="⬇️ Descargar archivo exportado",
                        data=contenido,
                        file_name=filename.split('/')[-1],
                        mime="application/json",
                        key="download_export_btn"
                    )
                    st.success(f"✅ Análisis exportado correctamente")
                except Exception as e:
                    st.error(f"Error al exportar: {str(e)}")
            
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
