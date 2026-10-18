# Conexiones, Voz y correcciones musicales

Fecha: 16 de octubre de 2026.

## Cambios

La tarjeta musical del chat descartaba el campo de imagen al convertir el estado de Spotify al modelo QML. Ahora conserva una imagen por canción, junto al título y artista, y mantiene esa imagen cuando llega una actualización sin carátula de la misma canción. No toma la imagen de otra canción del reproductor global. Si aún no hay imagen, muestra el logo de Spotify.

Las esquinas se recortan con alfa usando QPainter, tanto para la tarjeta como para el reproductor: `Rectangle.clip` por sí solo no recorta las esquinas redondeadas de una Image QML. La caché adicional de miniaturas guarda hasta 16 imágenes de 160×160. No usa shaders ni incorpora dependencias gráficas nuevas.

Los botones pequeños del mini reproductor tenían iconos mayores que su espacio interior. Se ajustaron padding y dimensiones al área disponible; una prueba comprueba que los iconos de abrir y cerrar quedan dentro de los límites de sus botones.

**Conexiones:** Google ocupa la tarjeta superior; Spotify, WhatsApp, Telegram y Control remoto forman una cuadrícula adaptable. Se usan logos locales, marcas de agua, degradados y botones con acentos del servicio. Los estados provienen de los controles existentes; una sesión guardada no se presenta como conexión comprobada. Los accesos llevan a las páginas y funciones existentes, no implementan servicios adicionales de resúmenes ni otras capacidades nuevas.

**Voz:** composición con orbe y ondas SVG, transcripción, respuesta, modos Manual/Pulsar para hablar/Continua y accesos a prueba/configuración. Conserva micrófono, pulsación mantenida, silenciar, Detener, activación de salida de voz, confirmaciones y respuestas musicales. Las barras centrales usan niveles de entrada/salida existentes, sin valores aleatorios ni animación perpetua de audio durante silencio. Las actualizaciones de nivel se agrupan hasta aproximadamente 30 por segundo y solo cuando la página relevante está activa; no se añade sondeo de micrófono ni otro motor de voz.

`quick_sections.py` comparte el motor QML de Inicio y presenta los controles originales. Estos quedan ocultos como adaptadores y se restauran junto con las otras páginas si falla la inicialización gráfica. Los componentes QML se descargan antes del motor al cerrar.

## Pruebas reales

- Cinco pruebas nuevas: imagen por canción/esquinas/caché, geometría de iconos, acciones y niveles de voz, estados/accesos de conexiones, tamaños y recuperación gráfica.
- Tanda nativa de **32 pruebas en Windows, sin fallos ni omisiones**, incluyendo Google, Inicio, IA, navegación y cierre. Duración: 128,217 s.
- Capturas con temas claro/oscuro a 1366×768, 1600×900 y 1920×1080, escala 100 %, además de capturas a 150 % de Voz/Conexiones y ventana estrecha. Los contenedores comprobados no presentan desplazamiento horizontal. Inspección visual de escritorio realizada; no es una comparación píxel por píxel certificada.
- Compilación Python y comprobación de espacios de diff sin errores.

Las capturas de `C:/Users/User/Documents/Codex/victor-sections-final` usan perfiles temporales y una carátula generada que dice PRUEBA, con título/artista ficticios. Las de `victor-sections-150` verifican el escalado. La opción `--music-fixture` pertenece únicamente a la herramienta de previsualización.

No se activó el micrófono real ni se enviaron mensajes durante las pruebas. No se cambió el reconocimiento, TTS, búsqueda de canciones, credenciales ni las integraciones de servicios. No se midió consumo ni se reconstruyó el portable; los cambios corresponden al código fuente.
