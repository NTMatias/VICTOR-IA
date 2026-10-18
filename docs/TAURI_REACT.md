# VICTOR.IA 8 · Interfaz única Tauri + React

Estado del código: 18 de octubre de 2026.

La entrada normal de la aplicación utiliza exclusivamente la ventana Tauri con
React/TypeScript. Inicio, acceso a la cuenta, historial, voz, memoria,
herramientas, conexiones, agentes y ajustes tienen presentadores React.
Navegar ya no muestra la ventana principal antigua.

## Arquitectura

- Tauri 2 aloja React y conserva un único proceso Python por ventana.
- Python conserva el motor, los controles de seguridad, la base de datos y los
  controladores existentes. Parte de esos controladores todavía usa objetos
  internos Qt; sus páginas Widgets/QML no se muestran como interfaz alternativa.
- El acceso y el registro React reutilizan el mismo controlador de autenticación.
  El perfil se elige sólo después de autenticar el UUID del usuario.
- Los diálogos de autorización, actualización obligatoria y selección de archivos
  conservan sus controles nativos. No abren el escritorio antiguo.
- Spotify y WhatsApp alojan sus superficies WebView2 en el área de la nueva ventana.
  El HWND del padre se obtiene en Rust, nunca de una ruta o identificador elegido
  por el renderer. Python verifica que pertenezca a su proceso antecesor.
- Codex y Claude Code se ejecutan mediante sus CLIs y ConPTY originales. xterm se
  carga sólo al abrir Agentes. Cada CLI conserva sus propias cuentas y permisos.
- No hay un puerto HTTP para el motor: las acciones viajan por stdin/stdout
  heredados. Sólo Vite de desarrollo usa el puerto local 1420.

## Ejecutar y compilar

En esta instalación se instalaron Rust y Microsoft C++ Build Tools 2022 con
MSVC/SDK. No hace falta VS Code para ejecutar la aplicación.

1. Abre `iniciar.bat` o `iniciar_moderno.bat`.
2. Ambos prefieren el ejecutable compilado. `main.py` también dirige a Tauri.
3. Para desarrollo desde código: `npm ci` y `npm run desktop` en `desktop`.
   El lanzador añade el Cargo del perfil al PATH de esa terminal.
4. Para el frontend: `npm run build`.
5. Para la aplicación final: `npm run tauri build -- --no-bundle` con
   `%USERPROFILE%\.cargo\bin` en el PATH de esa terminal.
6. El ejecutable está en
   `desktop/src-tauri/target/release/victor-desktop.exe`.
   Debe permanecer dentro de la instalación del proyecto o copiarse a la raíz
   como `VICTOR.IA.exe`; necesita el motor Python de la aplicación.
7. `tools/build_portable.py` requiere ese ejecutable y lo incluye junto al
   runtime Python. No empaqueta Cargo, node_modules ni el árbol de compilación.
   El empaquetado completo y su publicación como release son pasos separados.

La compilación final usa `custom-protocol`: los archivos React van dentro del
ejecutable y no requiere Vite ni el puerto 1420. En desarrollo se reutiliza
sólo un servidor Vite identificado como perteneciente a esta instalación.
No se termina un proceso ajeno para liberar el puerto.

## Presentación

- Gradientes, jerarquía compacta, navegación y estados de interacción.
- Logos locales SVG de Spotify, Google, WhatsApp, Telegram y los proveedores
  OpenAI, Anthropic, Gemini y Ollama. No se descargan logos al abrir la app.
- Google ocupa la tarjeta superior; los demás servicios forman filas equilibradas.
- Proveedores seleccionables, parámetros y razonamiento Bajo/Medio/Alto.
- Claves API de entrada protegida; sus valores guardados no se exportan a React.
- Ajustes completos, incluidos opciones de voz, personalidad, Ollama y seguridad.
- Acceso, registro, recuperación, cambio de cuenta y cambio de contraseña.
- Administración de usuarios condicionada a la autorización del servidor.
- Chat progresivo, código copiable y tarjetas musicales independientes del
  reproductor. Vista de historial y recuerdos editables de la cuenta activa.
- Respeta movimiento reducido y pausa animaciones CSS cuando está oculto.
- Conserva selección de tema oscuro, claro o según el sistema.

## Comprobaciones y límites

- TypeScript/Vite compilados correctamente.
- 55 pruebas Python: puente, acceso, cambio de cuenta, actualizaciones y recorrido
  de las secciones con perfiles temporales.
- 11 pruebas React: protocolo, tratamiento seguro del contenido, logos reales y
  limpieza del borrador al cerrar sesión o cambiar de cuenta.
- Revisión npm: cero vulnerabilidades reportadas en esta ejecución.
- El shell nativo de desarrollo compiló y arrancó su backend ficticio por IPC.
- La compilación optimizada de Windows también terminó correctamente; su
  ejecutable ocupa aproximadamente 8,9 MB, sin contar el motor Python.
- La vista visual de Conexiones y Proveedores se inspeccionó en el navegador.
  Sus capturas son vistas previas sin cuentas reales, no pruebas de conectividad.
- No se enviaron mensajes, correos, órdenes remotas ni peticiones de IA de pago
  a cuentas reales durante las pruebas. El acceso, reproducción y emparejamiento
  externos todavía requieren verificación manual con las cuentas del usuario.
- La prueba de fixture sólo existe en el shell debug; no autoriza ni sustituye
  la autenticación del ejecutable final.
- Conservar los controladores Qt tiene un coste de memoria. No se afirma una
  mejora medida de RAM ni compatibilidad verificada en hardware real de 4 GB.
- Los informes de seguridad anteriores siguen documentando asuntos pendientes;
  la migración visual no equivale a resolver toda la auditoría.

## Seguridad de la distribución

CSP restrictiva, navegación del shell limitada a su origen, comandos con lista
permitida, tamaños acotados y verificaciones de sesión en cada operación.
El renderer no recibe credenciales guardadas ni puede elegir un ejecutable.
Las herramientas conservan validación de argumentos, rutas y autorizaciones.

Los reportes de máquina, grabaciones, perfiles, archivos de sesión y capturas con
datos reales se excluyen del repositorio. Las únicas capturas nuevas admitidas
para publicación corresponden al diseño con datos ficticios o sin conexión.

El ejecutable compilado se conserva en la raíz como `VICTOR.IA.exe`. La caché
temporal de compilación puede retirarse sin afectar su ejecución. Los requisitos
de Rust/MSVC son de compilación, no requisitos para el usuario de un portátil
completo ya empaquetado.

## Espacios Google y Spotify

La nueva vista Google consulta la bandeja de entrada (20 mensajes), los próximos
eventos y los archivos recientes en segundo plano, con una sola consulta agrupada
activa. Los mensajes se leen como texto dentro de la app; no ejecutan HTML,
imágenes remotas ni scripts. Los eventos y los metadatos de Drive se abren en
un panel interno. No se amplían los permisos OAuth actuales: Drive permite
metadatos, no editar o previsualizar contenido. Contactos, Keep y Tareas conservan
su tarjeta pero indican que su lectura integrada está pendiente. El consentimiento
OAuth inicial sigue en el navegador oficial de Google.

Spotify muestra carátula, canción, controles, posición, volumen y acceso al mini
reproductor junto a su biblioteca integrada. La barra superior identifica la sección
correcta con su logo.

Validación adicional: 7 pruebas Python de lectura segura y presentación con datos
ficticios, y 3 pruebas React de navegación interna y controles. No se han consultado
correos, eventos ni archivos reales durante esta validación.
