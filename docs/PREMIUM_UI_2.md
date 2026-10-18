# VICTOR.IA Premium UI 2.0

La referencia principal es la última imagen de Inicio enviada por el propietario: fondo oscuro azulado, acentos violetas, saludo, conversación central y panel derecho. Las 14 PNG y maquetas HTML del ZIP se usan como referencias secundarias. Ninguna imagen sustituye una pantalla funcional ni se distribuye como fondo de la interfaz.

## Respaldo y alcance

Rama de trabajo: `premium-ui-2`. Antes de editar se guardó un ZIP externo del código, incluyendo los cambios locales que ya existían. No se revirtieron esos cambios ni se copiaron datos personales al respaldo visual o a las capturas de prueba. No se publicaron estos cambios como release ni se modificaron las cuentas de nube.

## Inventario de las 14 pantallas

| Referencia | Vista / ubicación real | Implementación y conservación |
|---|---|---|
| 01 Inicio y chat | `GUIManager`, `widgets`, `chat_text`, `code_blocks` | Saludo con usuario real, tres accesos rápidos, respuestas progresivas, texto seleccionable, Markdown, código de solo lectura y copia. Panel de rendimiento, agenda, actividad y Spotify. |
| 02 Voz | `VoicePanel` | Orbe pintado por Qt que recibe niveles reales de entrada/salida. Manual, pulsar para hablar y continua, detener, silenciar, salida de voz, transcripción y autorizaciones. |
| 03 Historial | `Sections.build_history` | Búsqueda y selección existentes; vista previa Markdown con recursos externos bloqueados, continuar, nueva conversación y eliminación con su confirmación. |
| 04 Memoria | `Sections.build_memory` | Recuerdos a la izquierda y editor a la derecha. Búsqueda, alta y borrado mediante las herramientas existentes. |
| 05 Spotify | `Sections.build_spotify`, `SpotifyMiniPlayer`, `SpotifyEmbed` | Carátula, controles de transporte, posición y volumen reales. Se conserva biblioteca, búsqueda y recomendaciones del reproductor integrado. Mini reproductor lateral en Inicio y compacto en otras vistas. |
| 06 Google | `Sections.build_google`, `build_mail` | Gmail, Drive y Calendario conservan sus consultas y formularios. Accesos directos a Drive y Calendario desde Conexiones. |
| 07 WhatsApp | `WhatsAppEmbed`, `WhatsAppRecent` | Se conserva WhatsApp Web y su puente funcional. Paleta adaptada sin cambiar conversaciones, contactos ni envío. Recientes siguen usando las instantáneas recibidas. |
| 08 Telegram | `Sections.build_telegram` | Estado del bot, vinculación y usuarios autorizados originales; misma ejecución y confirmaciones. |
| 09 Control remoto | `Sections.build_remote` | Servidor, vinculación, sesiones y revocación originales. Las reglas de acceso no cambian. |
| 10 Codex | `AgentPage('codex')` | Terminal oficial conservada, proyecto, modelo, interrupción, cierre, copia y adjuntos. Controles adaptables a ventanas pequeñas. |
| 11 Claude Code | `AgentPage('claude')` | Terminal oficial conservada con sus propios permisos y sesión. Misma composición visual que Codex. |
| 12 Seguridad | `SettingsManager`, grupo `security` | Interruptores, valores visibles en español y confirmaciones originales. Las claves internas de configuración se conservan. |
| 13 Diagnóstico | `MaintenancePanel` dentro de `Page` | Conserva comprobaciones, preparación de voz, auditoría y estados de error. Hereda el tema y se alcanza desde Seguridad o Actividad. |
| 14 Ajustes e IA | `SettingsManager` | Proveedores y API keys, modelos, respaldo, voz, personalidad, visión, Ollama y preferencias. Tarjetas avanzadas desplegables y guardado original. |

## Componentes reutilizables

- `premium_theme.ThemeManager`: propietario del tema de cada ventana; `QPalette`, una hoja QSS generada y cambios de tema del sistema.
- `tokens`: alias semánticos de superficies, texto, foco, selección, marca y estados. Los colores de marca son personalización de VICTOR, no valores oficiales atribuidos a Microsoft.
- `Page`, `card`, `Columns`, `ResponsiveButtons`: superficies y layouts que respetan el ancho disponible.
- `Disclosure`: sección expandible por teclado y ratón, conservando sus controles, señales y valores.
- `ValueCombo`: etiqueta comprensible en español, con el valor interno original para slots y almacenamiento.
- `CodeBlocks`, `CodeBlock`, `Syntax`: bloques de código reales, seleccionables y con copia exacta. Los bloques terminados se reutilizan durante el streaming del párrafo siguiente.
- `ResizeHandles`: ocho zonas que delegan el redimensionamiento al sistema mediante `startSystemResize`.

Los controles cubren reposo, hover, pulsación, selección, desactivación y foco visible. Campos inválidos tienen una variante semántica. Se conserva la prevención de ejecuciones duplicadas de cada controlador. La voz y los indicadores usan niveles/estados medidos; no se generan animaciones de actividad ficticia.

## Cambios de navegación

El menú principal contiene Inicio, Voz, Historial, Memoria, Conexiones, Agentes de programación, Seguridad y Ajustes. La sección independiente Herramientas se retira del menú; sus implementaciones y permisos permanecen. Windows, Archivos, Pantalla e Internet se alcanzan desde el menú de vistas de la cabecera, búsqueda de comandos, ajustes avanzados y chat/voz.

Se sustituyen las barras anchas de pestañas de Conexiones y Ajustes por selectores compactos. Conexiones tiene un panel de tarjetas con entradas directas a cada integración. El modelo activo de la cabecera abre un menú real de proveedores configurados y permite abrir su configuración.

El botón de cuenta mantiene acceso a preferencias y bloqueo. Presentación sigue disponible con F11 y en el menú de vistas. Ctrl+K muestra la búsqueda de comandos. El panel derecho se puede ocultar desde ese menú y se contrae automáticamente cuando falta espacio.

El mini reproductor usa una sola instancia y la cola original de órdenes de Spotify. Se desplaza entre el panel lateral de Inicio y el pie de otras vistas. Ofrece transporte, progreso, volumen desplegable y ocultar. Sin reproducción muestra una entrada a Spotify, sin inventar una canción ni afirmar que hay audio.

## Arquitectura visual y distribución

Archivos centrales nuevos: `victor/gui/premium_theme.py`, `premium.py`, `code_blocks.py` y dos SVG de interruptor. `theme.py` conserva la API pública anterior para los demás módulos. `typography.py` usa Segoe UI Variable/Segoe UI cuando están disponibles, con alternativas instaladas.

Las modificaciones de ventanas existentes se concentran en `gui/app.py`, `panels.py`, `widgets.py`, `chat_text.py`, `voice_panel.py`, `spotify_player.py`, `agents.py`, `login.py` y las superficies de Spotify/WhatsApp. Los documentos ya integrados de Spotify, WhatsApp y la terminal reciben la paleta equivalente. No se agrega un navegador ni una biblioteca de interfaz nueva. Se conserva la lógica de autenticación, voz, IA, ejecución y seguridad.

Las hojas locales antiguas de login y recientes de WhatsApp se retiraron. Las excepciones locales restantes son superficies HWND/WebView2, el formato HTML seguro del chat y componentes no migrados que ya usaban estilo propio. Los documentos web integrados requieren CSS propio: no heredan QSS de Qt. No se afirma que toda la aplicación previa haya quedado libre de estilos locales.

No hay nuevos modelos, descargas, fuentes externas ni dependencias visuales. Se retira el desenfoque de fondo de la vista integrada de Spotify. No se añaden sombras por tarjeta ni fondos animados. Los temporizadores del orbe se detienen cuando no hay nivel visible que animar. No se midió una mejora de CPU/RAM de la aplicación completa en hardware de 4 GB.

## Validación y límites

`tools/preview_premium_ui.py` crea un perfil temporal, bloquea el inicio de integraciones externas y genera capturas reales de widgets Qt, en temas oscuro/claro. La conversación de prueba y el reproductor ficticio están identificados como tales y nunca se insertan en el perfil del usuario. Las capturas no acreditan una reproducción real, un mensaje enviado ni una sesión de IA externa.

El ancho lógico se calcula dividiendo la resolución física entre el factor de escala. Por ejemplo, 1366×768 al 150 % se comprueba como una ventana de 911×512. Las páginas pueden desplazarse verticalmente; no deben forzar desplazamiento horizontal. Los primeros recortes detectados en los agentes se corrigieron con una botonera adaptable.

`tests/test_premium_ui.py` verifica navegación y conservación de herramientas, traducción de valores sin cambiar su almacenamiento, copia exacta y solo lectura del código, cola de control Spotify y geometría de las 14 vistas. Las pruebas existentes de diseño se actualizaron para las decisiones visuales nuevas, conservando sus verificaciones funcionales.

Las pruebas nativas de WebView2 deben ejecutarse con la plataforma Qt de Windows; no pueden acoplar un HWND al controlador offscreen. Los intentos iniciales en offscreen no prueban un fallo del servicio real. Los resultados consolidados se registran en `PREMIUM_UI_2_VALIDATION.json`.

Se dispone de modos claro, oscuro y seguir sistema. `VICTOR_HIGH_CONTRAST=1` proporciona una variante de alto contraste; se consulta la preferencia nativa si la versión de Qt la expone. `VICTOR_REDUCED_MOTION=1` omite las transiciones de ventana. `VICTOR_NATIVE_TITLEBAR=1` activa la barra nativa de respaldo.

Resultado final: compileall aprobado; 365 pruebas ejecutadas, cero fallos, cero errores y una prueba opcional omitida. Después de los últimos detalles de contraste y ancho del chat se ejecutaron otras seis comprobaciones de interfaz, todas aprobadas. Se comprobaron 306 combinaciones únicas de página, tema, resolución y escala, sin desbordamientos horizontales pendientes tras corregir los agentes. Los recorridos de captura cerraron sus ventanas y trabajadores correctamente.

Archivos adicionales del alcance visual: `gui/spotify_embed.py`, `gui/whatsapp_embed.py`, `gui/whatsapp_panel.py`, `gui/terminal/terminal.css`, `gui/terminal/terminal.js`, `gui/webview2/whatsapp_theme.js` y `integrations/spotify_web.html`. Las referencias de estos caminos parten de `victor/`. Los SVG nuevos son `gui/assets/switch-off.svg` y `gui/assets/switch-on.svg`.

Las verificaciones actualizadas están en `tests/test_design.py`, `test_gui_qt.py`, `test_service_update.py`, `test_spotify_embed.py`, `test_voice_and_credentials.py`, `test_whatsapp_embed.py` y el nuevo `test_premium_ui.py`. Los cambios anteriores encontrados en los módulos de actualización, núcleo, transcripción y servicios remotos se conservaron y no forman parte del rediseño.

La entrega modifica el código fuente. El ZIP portátil y el release público anteriores no se reconstruyeron en esta tarea; deben empaquetarse de nuevo para distribuir este diseño.

Pendiente de validación manual: cambios de monitor/DPI en caliente, Narrador de Windows, el menú flotante de Snap Layouts en Windows 11 y pruebas con cuentas reales de cada servicio. No se presenta la implementación como una copia exacta píxel a píxel: se adaptan dimensiones y controles a funciones reales y a la legibilidad.
