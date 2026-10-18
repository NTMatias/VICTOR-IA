# Integración Qt Quick — VICTOR.IA

Fecha: 16 de octubre de 2026. Cambios de presentación sobre PySide6; no se sustituyen los clientes de IA, voz ni servicios.

## Alcance implementado

- **Inicio:** composición con saludo, ilustración SVG, acciones, conversación virtualizada, código seleccionable con resaltado y copia, imágenes y columna de estado/eventos/actividad/WhatsApp/Spotify.
- **IA:** proveedores seleccionables, modelo compacto, orden de respaldo, parámetros con valor editable, Bajo/Medio/Alto, editor de claves y conexión avanzada. Se conservan los valores y validaciones de los campos originales.
- **Spotify:** tarjeta de reproducción QML, controles y mini reproductor; el navegador integrado existente permanece junto a ella.
- **Google:** panel QML con tarjetas Gmail/Drive, accesos a servicios, bandeja de no leídos, búsqueda filtrable de archivos y agenda. Detalle de alcance en `GOOGLE_UI.md`.
- **Conexiones y Voz:** panel de servicios con tarjetas de marca y vista de voz con orbe, transcripción y controles originales. Detalle en `CONNECTIONS_VOICE_UI.md`.

Es una migración híbrida: Inicio, IA, Google, Conexiones, Voz y la tarjeta de Spotify usan QML. La navegación, cabecera y demás páginas siguen siendo Qt Widgets. No constituye una conversión completa de la aplicación ni una reproducción píxel por píxel de las referencias.

## Archivos y arquitectura

`victor/gui/quick_home.py`, `quick_ai.py`, `quick_google.py` y `quick_spotify.py` presentan los datos existentes mediante propiedades, señales y slots acotados. Las vistas comparten un único `QQmlEngine`. Componentes en `victor/gui/qml/`; decoraciones SVG estáticas en `victor/gui/assets/`.

Los controles originales de las superficies migradas permanecen ocultos como adaptadores de los controladores y vía de recuperación. No se crean sesiones adicionales de IA, audio, Spotify ni WhatsApp. El modelo de conversación actualiza las partes modificadas y conserva el editor de código al recibir texto posterior. Las notificaciones nativas del reproductor y WhatsApp actualizan las tarjetas QML.

El Markdown reutiliza el sanitizador existente; no habilita imágenes remotas ni enlaces de ejecución. Los slots de navegación/reproducción admiten acciones concretas. El estado de presentación de IA no contiene claves guardadas; el borrador de una clave nueva se mantiene separado y enmascarado. Guardar, quitar y probar reutilizan la lógica original.

## Instalación y distribución

- Python y dependencias habituales del proyecto.
- **PySide6 >= 6.9, < 7** por `QQuickWidget.setInitialProperties`. Entorno verificado con Qt 6.11.2.
- Incluir los tres módulos Python, todo `victor/gui/qml/` y los SVG de `victor/gui/assets/`.
- El constructor portable actual copia el paquete `victor` y las dependencias completas, por lo que incluye estos recursos. No se ha construido ni validado un nuevo ejecutable portable durante esta integración; un EXE anterior conserva la interfaz anterior.

## Compatibilidad gráfica y cierre

- `VICTOR_QML_SOFTWARE=1`: selecciona el renderizador por software antes de crear las vistas; no modifica preferencias persistentes.
- `VICTOR_WIDGETS_HOME=1`: inicia con las superficies compatibles originales.
- Ante `sceneGraphError`, las vistas se descargan y se restauran los controles originales con un aviso visible. Existe prueba controlada de esta recuperación; no se simuló un fallo real del controlador de vídeo.
- Al cerrar, se descargan primero las vistas consumidoras y después Inicio, propietario del motor compartido.

## Validación y límites

Resultados reproducibles en `QT_QUICK_UI_VALIDATION.json`. Las capturas usan perfiles temporales y datos ficticios, sin abrir micrófono, iniciar sesiones reales ni enviar mensajes.

Se comprueban carga QML, envío mediante el botón real, streaming y conservación del editor de código, resaltado, sanitización de Markdown, teclado en Windows, guardado de ajustes, claves ficticias, controles existentes de Spotify, instantáneas de WhatsApp, navegación, recuperación gráfica y cierre. Las capturas cubren temas claro/oscuro, resoluciones de escritorio y ventanas estrechas con distintas escalas. La ausencia de desbordamiento del contenedor no demuestra por sí sola que todos sus hijos sean visibles; se acompaña de inspección visual.

No se midió RAM/CPU ni se verificó hardware físico de 4 GB, Windows 10 o GPU antigua. QQuickWidget incorpora renderizado intermedio y los adaptadores ocultos tienen coste: no se promete una reducción de consumo por usar QML. Los navegadores reales, cuentas personales y Windows Snap Layouts no forman parte de estas pruebas. No se modificó la lógica de reconocimiento, inferencia, permisos, autenticación ni actualización.
