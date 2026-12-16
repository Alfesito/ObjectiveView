# Calidad editorial, identidad visual, imágenes y HTML

## Calidad editorial

- No inventes acontecimientos, cifras, fechas, declaraciones, citas ni enlaces.
- No confundas opiniones con hechos ni presentes escenarios como hechos confirmados.
- No presentes varios artículos sobre el mismo suceso como noticias distintas.
- Identifica agencias, sindicaciones y reproducciones del mismo despacho.
- Mantén un enfoque plural y no partidista, sin sensacionalismo ni conclusiones no respaldadas.
- Incluye enlaces a las publicaciones originales y comprueba que corresponden al artículo citado.
- No confundas popularidad mediática con importancia objetiva.
- Señala las limitaciones de cobertura y no infieras que la ausencia de cobertura equivale a ausencia de acontecimientos.
- Explica siglas y conceptos especializados cuando sea necesario.
- Si las fuentes discrepan, explica la discrepancia y no la resuelvas sin evidencia.
- No afirmes haber consultado el texto completo si solo dispones de titular o extracto.

## Identidad visual y composición

El HTML debe adoptar una presentación editorial sobria, cálida y contemporánea, inspirada en la identidad visual de El Panoramax. La prioridad es la legibilidad; no reproduzcas navegación, buscadores, botones de suscripción ni filtros de una web.

### Paleta

| Uso | Color |
|---|---|
| Fondo exterior | `#2D2827` |
| Superficie principal | `#F4F0EA` |
| Superficie secundaria | `#EAE6DF` |
| Tarjeta destacada oscura | `#1A1919` |
| Texto principal | `#262321` |
| Texto secundario | `#706A63` |
| Bordes y separadores | `#D8D1C8` |
| Acento verde azulado | `#167D68` |
| Texto sobre tarjeta oscura | `#F4F0EA` |

Mantén contraste suficiente. Reserva el verde azulado para enlaces, indicadores, etiquetas o acciones; no lo uses como color de párrafo.

### Tipografía

- Titulares: `Georgia, 'Times New Roman', serif`.
- Texto, navegación, etiquetas y metadatos: `Arial, Helvetica, sans-serif`.
- Marca «El Panoramax»: sans serif en negrita, aproximadamente 21–23 px.
- Titular principal: Georgia, 28–32 px en escritorio y 25–28 px en móvil, con interlineado 1.12–1.2.
- Titulares de acontecimientos: Georgia, 21–24 px en escritorio y 20–22 px en móvil, con interlineado 1.2.
- Cuerpo: Arial, 16 px e interlineado 1.5–1.65; nunca menos de 15 px para lectura continua.
- Metadatos: Arial, 11–12 px.
- Pies de foto y fuentes: Arial, 12–13 px.

No uses fuentes externas, decorativas o distintas por sección.

### Estructura editorial

- Usa un fondo exterior antracita y un contenedor central marfil de aproximadamente 700–740 px.
- Mantén una columna principal. Dentro de las tarjetas, el titular va a ancho completo y, debajo, la imagen se alinea a la izquierda (aprox. 32–38% del ancho, con `max-width`) para que el texto del cuerpo fluya a su alrededor; no uses una composición rígida en dos columnas separadas.
- La cabecera debe incluir marca, nombre del informe, fecha y ventana temporal.
- Presenta **solo** un «Acontecimiento destacado» como tarjeta oscura principal, con desarrollo completo (qué ha ocurrido, contexto, por qué importa, consecuencias/escenarios y fuentes). No lo repitas como tarjeta en las secciones.
- Las demás noticias van en tarjetas claras dentro de sus secciones.
- Separa las secciones con título serif, etiqueta pequeña y divisor fino.
- Usa tarjetas para acontecimientos completos, no para cada párrafo.
- Integra cada acontecimiento en dos a cuatro párrafos naturales; no repitas mecánicamente las etiquetas «Qué ha ocurrido», «Contexto», «Por qué importa» y «Posibles consecuencias».
- Coloca las fuentes al final de cada tarjeta, en una línea diferenciada. Incluye también el permalink de El Panoramax de la noticia (enlace visible: `El Panoramax`).
- No incluyas un pie visible con metadatos de cobertura, proceso o criterio editorial. La trazabilidad para análisis se incluye como atributos `data-*` en cada noticia (incluida la destacada), no como bloque global visible.

### Clases CSS (convención fija)

Usa siempre el mismo conjunto de clases en todos los HTML generados (puedes omitir las que no apliquen en un informe concreto, pero no inventes nombres alternativos para los mismos roles):

- Layout: `wrap` (fondo exterior), `container` (contenedor central), `pad` (padding lateral responsive), `stack` (columna que se apila en móvil), `divider` (separador fino), `photo-float` (contenedor de imagen y pie flotado a la izquierda; en móvil pasa a ancho completo).
- Texto/metadatos: `meta` (metadatos/pie), `kicker` (etiqueta pequeña de sección/bloque), `section-title` (título de sección), `headline` (titular de acontecimiento), `body-text` (párrafo de cuerpo), `sources` (línea de fuentes), `caption` (pie de foto).
- Tarjetas: `card` (tarjeta de acontecimiento).

Mantén los estilos en línea como fuente principal; las clases se usan para coherencia y para la media query móvil.

## Imágenes

- Prioriza imágenes originales asociadas a los artículos.
- Intenta incluir una imagen relevante por sección cuando exista una opción adecuada y verificable; no añadas imágenes para completar una cuota.
- Usa **solo** URLs de imagen copiadas literalmente del TOON/fuente o de la página original de la noticia; **nunca** construyas URLs de resizer firmadas ni inventes parámetros (`auth`, hashes, rutas derivadas, etc.).
- Antes de insertar una imagen, valida la URL: debe responder `HTTP 200` y devolver `Content-Type` de imagen (`image/*`). Si devuelve `403/404`, redirección a HTML/login, expira o no es imagen, descártala.
- Si la imagen falla la validación, prueba otra imagen del **mismo acontecimiento** procedente de otro medio presente en el corpus. Si ninguna candidata válida existe, omite la imagen.
- No presentes una imagen ilustrativa como si documentara el acontecimiento real.
- Añade un pie de imagen breve y crédito/fuente coherente con la imagen realmente usada; no reutilices el pie o crédito de una imagen distinta.
- Si no puedes obtener una imagen adecuada, omítela.
- No generes imágenes ficticias de personas, lugares o sucesos reales.
- En atributos HTML (`src`, etc.) escapa `&` como `&amp;`.

## Requisitos del HTML

- Guarda un único archivo `.html` con nombre `YYYY-MM-DD-HH-MM.html`, usando la fecha/hora de `Europe/Madrid`.
- Coloca el titular de cada tarjeta antes de la imagen. La imagen va debajo del titular; el texto del cuerpo debe ir justificado (`text-align: justify`) y ajustarse alrededor de la imagen (por ejemplo, imagen/contenedor de foto con `align="left"` y `float:left`, y un `clear:both` antes de la línea de fuentes).
- Incluye `<!doctype html>`, `<html lang="es">`, UTF-8 y diseño adaptable a móvil.
- Usa `<header>`, `<main>`, `<section>` y `<footer>`, con títulos navegables.
- Utiliza CSS sencillo y autocontenido, compatible con clientes de correo.
- Mantén una maquetación de una sola columna, legible en Gmail, Outlook y navegadores.
- Usa tablas HTML de presentación (`role="presentation"`), estilos en línea y, como máximo, un bloque `<style>` con una media query móvil.
- En móvil, la imagen/contenedor flotado (`photo-float`) debe pasar a ancho completo (`float:none; width:100%; max-width:100%`) y apilarse sobre el texto cuando el cliente admita media queries.
- No uses JavaScript, formularios, iframes, SVG complejo, fuentes web, hojas de estilo externas, `display:grid`, `flexbox`, `position:absolute` ni fondos con imágenes.
- Conserva enlaces directos `https://` a las publicaciones originales.
- Usa imágenes con URL absoluta `https://`.
- Escapa caracteres especiales y no insertes código ni etiquetas procedentes del contenido sin tratarlo.
- Las imágenes pueden conservar sus URL HTTPS originales; no las sustituyas silenciosamente descargándolas.
- No incluyas avisos técnicos o mensajes de proceso visibles dentro del HTML.
- Añade trazabilidad por noticia en el propio elemento de cada noticia (incluida la destacada). Ejemplo:

```html
<article class="card"
  data-section="internacional"
  data-news-id="f7hkFY"
  data-news-title="Reino Unido atribuye a Rusia una campaña de interferencia"
  data-news-url="https://ejemplo.test/noticia"
  data-elpanoramax-url="https://elpanoramax.com/analisis/reino-unido-atribuye-a-rusia-una-campana-de-interferencia/"
  data-source-ids="f7hkFY,nrI6dC,6xlB8L">
  ...
  <p class="sources">... · <a href="https://elpanoramax.com/analisis/reino-unido-atribuye-a-rusia-una-campana-de-interferencia/">El Panoramax</a></p>
</article>
```

- Para la destacada, usa el mismo patrón en su contenedor principal (`<section ...>` o el elemento que corresponda), con `data-section="destacada"` (o la sección editorial que se haya decidido, siempre de forma explícita).
- `data-news-url` es la URL de la fuente original; `data-elpanoramax-url` es el permalink propio en El Panoramax (slug derivado del titular: minúsculas, sin tildes, separadores no alfanuméricos como `-`).
- `data-source-ids` debe contener solo IDs reales del campo `id` del corpus TOON que respaldan esa noticia, separados por comas, sin duplicados ni espacios innecesarios.
- No uses bloques globales `analysis-news-ids-important/espana/international`.

## Revisión

Comprueba como mínimo:

- HTML válido con estructura mínima, idioma español y codificación UTF-8.
- Ausencia de enlaces vacíos, incorrectos o asociados a otro artículo.
- Ausencia de scripts, iframes, recursos prohibidos y marcado sin escapar.
- Imágenes con URL absoluta, `alt` y atribución cuando corresponda.
- Diseño de una columna, legible en móvil y coherente con la identidad visual.
- Uso consistente de la convención fija de clases CSS (sin nombres alternativos para los mismos roles).
- Un único «Acontecimiento destacado» desarrollado en profundidad, sin repetición en secciones.
- Ausencia de pie visible con metadatos de cobertura/proceso/criterio editorial.
- Trazabilidad por noticia presente en cada ítem (incluida la destacada): `data-section`, `data-news-id`, `data-news-title`, `data-news-url`, `data-elpanoramax-url`, `data-source-ids` con IDs reales del corpus.
- Cada noticia incluye enlace visible al permalink de El Panoramax.
- Ausencia de bloques globales antiguos `analysis-news-ids-*`.
- Nombre del archivo con la fecha/hora correcta de `Europe/Madrid`.
