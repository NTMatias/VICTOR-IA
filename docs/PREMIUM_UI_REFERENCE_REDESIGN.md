# VICTOR.IA — composición de interfaz según la referencia

Fecha: 16 de octubre de 2026. Implementación nativa en PySide6/Qt Widgets.

## Cambios de composición

- **Inicio:** navegación lateral de 220–244 píxeles, marca, búsqueda de comandos, perfil, cabecera única, saludo, acceso al editor, tres tarjetas de acciones y conversación. La columna derecha contiene métricas, agenda, actividad y el mismo mini reproductor existente. Se oculta cuando el ancho disponible no permite leer cómodamente el chat.
- **IA:** cuatro tarjetas de proveedores; modelo integrado en un bloque compacto; parámetros alineados con valores numéricos editables; segmentos Bajo/Medio/Alto; editor de una clave API por proveedor. Respaldo y cuenta ChatGPT conservan sus controles en secciones desplegables. La configuración continúa guardando los valores internos originales.
- **Spotify:** reproducción a la izquierda y navegador de música a la derecha en escritorio; apilamiento en ventanas pequeñas. Carátula, tiempos, reproducción, volumen y mini reproductor conservan sus manejadores originales. La biblioteca y las recomendaciones siguen perteneciendo al navegador musical existente.
- **Conexiones:** pestañas de servicios visibles, con selección exclusiva y navegación original.
- **Ajustes y seguridad:** filas de configuración adaptables; opciones adicionales desplegables. Los recursos autorizados siguen disponibles en Seguridad.
- **Historial y memoria:** estados vacíos que explican qué aparecerá, manteniendo las listas y sus modelos originales. El editor de memoria deja de estirar una tarjeta vacía.
- **Sistema visual:** tokens compartidos, degradados, tarjetas, iconos vectoriales, foco, selección y tema claro/oscuro. Arcos decorativos estáticos en Inicio, sin animación, desenfoque ni proceso adicional.

Los estados y contenidos de las capturas de validación son ficticios y están identificados. La aplicación no incorpora canciones, actividad, cuentas conectadas o métricas inventadas para parecerse a la referencia.

## Archivos de esta composición

Componentes nuevos:

- `victor/gui/ai_settings.py`
- `victor/gui/home_components.py`
- `victor/gui/spotify_page.py`

Integración y presentación:

- `victor/gui/app.py`
- `victor/gui/panels.py`
- `victor/gui/premium.py`
- `victor/gui/premium_theme.py`
- `victor/gui/spotify_player.py`
- `victor/gui/widgets.py`

Verificación:

- `tests/test_premium_ui.py`
- `tools/preview_premium_ui.py`
- `docs/PREMIUM_UI_REFERENCE_VALIDATION.json`

No se cambiaron motores de IA, reconocimiento, síntesis, credenciales, permisos, autenticación, actualizaciones ni protocolos de servicios en esta revisión visual.

## Validación

Se comprobaron navegación, acciones sin pasar por la IA, guardado de proveedor/modelo/parámetros, edición de claves, restricciones del modo cuenta, copia de código, reproductor, confirmaciones, cierre y superficies nativas de Spotify/WhatsApp. Las pruebas usan perfiles temporales y datos ficticios.

El lote de integración terminó con **21 pruebas: 20 aprobadas y una prueba online opcional omitida**. La prueba adicional de teclado para proveedores y razonamiento también pasó: **21 comprobaciones aprobadas en total**. Una ejecución anterior de la reconexión de Spotify falló; pasó aisladamente y en el lote posterior sin cambiar el mecanismo de reconexión. No se afirma que esa comprobación sea inmune a intermitencias de WebView2.

La matriz visual cubre 17 páginas, dos temas, tres resoluciones y escalas 100 %, 125 % y 150 %. El JSON adjunto registra los resultados reales. Las capturas offscreen no verifican cuentas ni servicios externos; la integración de ventanas WebView2 se comprobó por separado sobre Windows.

Quedan para revisión manual las preferencias visuales del propietario, Narrador y la interacción en monitores físicos con escalas distintas. No se agregaron dependencias de interfaz.

## Uso y distribución

Los cambios corresponden al código fuente del proyecto. Una instancia abierta conserva los módulos que ya cargó: hay que cerrarla y volver a iniciarla desde el proyecto. Los ejecutables y ZIP distribuidos anteriormente no se recompilaron ni publicaron durante esta tarea de interfaz.
