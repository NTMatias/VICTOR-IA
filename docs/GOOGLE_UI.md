# Tu espacio Google — rediseño QML

Fecha: 16 de octubre de 2026.

Se adapta la pantalla Google a la referencia proporcionada: encabezado compacto, navegación de conexiones, bloque de cuenta, tarjetas con degradados de Gmail y Drive, accesos a Calendario/Contactos/Keep/Tareas y paneles inferiores de archivos y agenda. SVG locales para logos y decoración; sin descargas de imágenes ni procesos adicionales. Temas claro y oscuro, columnas adaptables y desplazamiento vertical en ventanas estrechas.

## Funciones y datos

- Conectar reutiliza la autorización Google existente.
- Redactar abre el formulario de correo existente, con sus confirmaciones.
- Bandeja consulta los mensajes sin leer y permite abrirlos en Gmail. El contador muestra mensajes **cargados**, no afirma representar un total de toda la cuenta.
- La búsqueda Drive reutiliza `google_drive_search`; los filtros de documentos, hojas y presentaciones actúan sobre los resultados recibidos. Abrir un archivo conserva la ruta de acción existente.
- Actualizar agenda reutiliza `google_events`; muestra los eventos recibidos con sus enlaces.
- Administrar permisos y los accesos web abren URLs oficiales mediante el ejecutor existente. **Subir archivo y Crear carpeta continúan en Drive en el navegador**, no incorporan una API nueva de escritura. Contactos, Keep y Tareas también son accesos web, no nuevas sincronizaciones locales.
- No se muestra correo de cuenta, cuota Drive ni contenido inventado. La existencia de caché solo se presenta como «Sesión guardada», no como conexión comprobada.

`quick_google.py` presenta los modelos de listas existentes. Recibe tanto `tool_result` como `panel_result`, incluidos errores. Las inserciones/borrados de las listas se agrupan mediante un temporizador de una sola ejecución; no hay sondeo periódico adicional. Los accesos de Calendario/Drive del centro de conexiones desplazan la nueva vista a su sección. El controlador original permanece oculto como adaptador y alternativa ante fallos gráficos. Las vistas se descargan al cerrar antes de destruir el motor compartido.

## Archivos

- `victor/gui/quick_google.py`
- `victor/gui/qml/GoogleSpace.qml`, `GoogleService.qml`, `GoogleRows.qml`
- SVG nuevos en `victor/gui/assets/`: Google, Gmail/Drive a color, accesos y decoraciones.
- Integración acotada en `app.py`, `quick_home.py`, `premium.py`.
- Pruebas: `tests/test_google_quick_ui.py` y adaptación de `ServiceViews` a la superficie QML real.

## Verificación

Cinco pruebas nuevas de Google pasan; la tanda de integración nativa en Windows suma **16 pruebas, sin fallos ni omisiones**. Incluye carga del motor compartido, botones reales, búsqueda, filtros, eventos de resultados/errores, rutas externas acotadas, navegación, recuperación gráfica y cierre. Tras ajustar el desplazamiento de secciones se repitieron las cinco pruebas Google con éxito.

Capturas de perfiles temporales en `C:/Users/User/Documents/Codex/victor-google-final`, `victor-google-125` y `victor-google-150`: temas claro/oscuro a 1366×768, 1600×900 y 1920×1080, escalas 100/125/150 %, y ventana estrecha. Ningún contenedor comprobado presenta desplazamiento horizontal. Se inspeccionó visualmente la composición de escritorio y la ventana estrecha. Las capturas pobladas se generan con `--google-fixture` y sus filas dicen FICTICIO; la aplicación no carga esas muestras al iniciarse.

No se abrieron cuentas personales, no se enviaron correos, no se subieron archivos y no se cambió la lógica de servicios ni credenciales. No se reconstruyó el ejecutable portable ni se midió rendimiento. El diseño reproduce la composición de la referencia, no constituye una comparación píxel por píxel certificada.
