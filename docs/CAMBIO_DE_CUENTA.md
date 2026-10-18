# Cerrar sesión y cargar los datos de otra cuenta

Implementado el 17 de octubre de 2026 en el código fuente.

## Uso

1. Abre el menú de tu cuenta en la parte inferior izquierda y selecciona **Cerrar sesión y cambiar de cuenta**. La misma acción está en **Ajustes → Preferencias generales → Acceso a la aplicación**.
2. VICTOR cierra la sesión local, detiene sus tareas y vuelve a abrir el formulario de inicio de sesión. El reinicio breve es intencional para no reutilizar widgets, bases de datos, WebViews o resultados de la cuenta anterior.
3. Entra con otra cuenta de VICTOR. Si tiene activado «Recordar sesión», el cierre explícito igualmente impide volver a entrar automáticamente a la cuenta anterior.

En instalaciones con acceso local, sin cuentas cloud habilitadas, la acción se llama **Cerrar sesión** y permite volver a entrar al perfil local existente. No crea un sistema nuevo de múltiples cuentas locales.

## Datos separados por cuenta en esta PC

El UUID verificado de la sesión cloud selecciona `data/profiles/<UUID>/`. No se usa el correo como nombre de carpeta, de modo que cambiar el correo no cambia la ubicación del perfil.

- `config.json`: preferencias guardadas, modelos, tema, voz, orbe y permisos.
- `victor.db`: conversaciones, historial y recuerdos.
- `generated_images/`: imágenes adjuntas propias.
- `ai_keys.dpapi` y `accounts/`: claves personales y sesiones ChatGPT administradas por VICTOR.
- Cachés OAuth de Google/Spotify y perfiles WebView2 dentro de la carpeta propia.
- `workspace/`: espacio de trabajo propio, ahora funcional sin abrir acceso a credenciales ni perfiles vecinos.
- `victor.log`: registro de actividad del perfil. El diagnóstico recibe la misma ruta del usuario conectado.

Al entrar una cuenta nueva se cargan sus preferencias existentes o los valores iniciales si nunca se usó aquí. Al volver a la primera cuenta aparecen sus datos guardados. No se borran ni se copian los datos de otro perfil.

Esto es **almacenamiento local separado por cuenta**, no sincronización de chats/ajustes en la nube ni entre computadoras. Supabase sigue gestionando autenticación y los datos mínimos de administración. No se añadió una subida de conversaciones o claves.

Los archivos antiguos que están directamente en `data/` o el workspace compartido se conservan y no se asignan automáticamente a la primera cuenta que entre. Las aplicaciones/CLIs externos conservan su propia administración de cuentas fuera de los almacenes de VICTOR; este cambio no mueve credenciales externas de Windows, Codex o Claude. La configuración de instalación, incluido un token Telegram definido globalmente en `.env`, sigue siendo común; sus permisos/emparejamientos guardados en VICTOR son por perfil. No se anuncia aislamiento entre usuarios del sistema operativo.

## Cierre y seguridad

- El botón bloquea nuevas herramientas de inmediato y limpia la sesión recordada.
- Detiene agentes, voz, control remoto, Telegram y vistas/servidor Spotify antes del relanzamiento.
- La revocación del token cloud se intenta en segundo plano con timeout. Si no hay Internet, la salida local sigue funcionando; no se garantiza revocación del servidor hasta que acepte la petición.
- Se invalidan respuestas tardías de login/restauración/renovación mediante una generación de sesión. Una renovación no puede desbloquear una sesión cerrada.
- Se serializa la renovación de tokens y la escritura de la sesión recordada.
- La cuenta nueva se crea en un proceso nuevo. No se reutiliza el núcleo de la cuenta anterior.

## Validación

Pasaron **32 pruebas** locales de cuentas, UI, actualizaciones y acceso: 13 nuevas en `tests/test_account_switch.py` y 19 regresiones existentes. Sin cuentas reales, correos ni llamadas de proveedor.

Incluyen ciclo A → B → A con SQLite y preferencias reales de prueba, claves ficticias cifradas con DPAPI, separación de OAuth/ChatGPT, diagnóstico y log por perfil, validación de UUID, workspace utilizable, bloqueo de perfiles vecinos, salida offline, renovación concurrente, rechazo de resultados tardíos, presencia del botón, detención de backends y cierre limpio de una GUI Qt/QML en modo offscreen. El lanzamiento del proceso nuevo se comprobó con `Popen` simulado; no se cerró la sesión real del usuario durante las pruebas.

No se reconstruyó ni publicó un paquete portátil. Para ver el botón hay que reiniciar la ejecución del código fuente actualizado; una distribución antigua necesita incorporar estos cambios.
