# VICTOR.IA

Asistente de escritorio para **Windows 10/11 de 64 bits**. Combina conversación con IA, herramientas supervisadas del PC, voz, música, conexiones y agentes de programación.

## VICTOR.IA 8 · Nueva interfaz única

La nueva versión preliminar utiliza **Tauri 2 + React** para toda la navegación,
el acceso a la cuenta, el chat y las pantallas de configuración. El motor Python
conserva las funciones y sus controles de seguridad. Incluye logos locales de
los servicios, terminales Codex/Claude, integración de Spotify/WhatsApp y datos
separados por cuenta. El inicio normal ya no abre la ventana principal anterior.

Instala la app y ábrela desde **VICTOR.IA** en el escritorio o en Inicio. El acceso
directo ejecuta **VICTOR.IA.exe**, sin archivos BAT ni ventana de consola.
Para compilar desde el código consulta [la guía de la interfaz nueva](https://github.com/NTMatias/VICTOR-IA/blob/premium-ui-2/docs/TAURI_REACT.md).

**VICTOR.IA 8 es una preview.** Las integraciones con cuentas reales siguen
pendientes de validación manual. Esta edición no impone actualizaciones a las
instalaciones existentes; v7 continúa disponible como versión estable histórica.

[**Descargar instalador para Windows x64**](https://github.com/NTMatias/VICTOR-IA/releases/download/v8.0.0-react-preview/VICTOR.IA-Setup-8.0.0-React-Preview-x64.exe) · [**Novedades y descargas**](https://github.com/NTMatias/VICTOR-IA/releases/tag/v8.0.0-react-preview) · [**Todas las versiones**](https://github.com/NTMatias/VICTOR-IA/releases)

![Nueva interfaz, sin cuentas ni datos personales](https://raw.githubusercontent.com/NTMatias/VICTOR-IA/v8.0.0-react-preview/docs/desktop_preview/react-inicio.png)

## Instalar y abrir

1. Descarga **VICTOR.IA-Setup-8.0.0-React-Preview-x64.exe** desde el release 8.
2. Ejecuta el instalador y elige la carpeta y los accesos directos.
3. Abre **VICTOR.IA** desde el escritorio o el menú Inicio y entra con tu cuenta.

Incluye Python 3.12, bibliotecas, WebView2, Node.js, los agentes y Whisper base.
No necesitas instalar Python, Node.js ni VS Code. Claude Code requiere Git Bash.
Se instala para tu usuario, de forma predeterminada en `%LOCALAPPDATA%\Programs\VICTOR.IA`.
Los servicios online requieren Internet y configuración propia. No se distribuyen
claves, sesiones, conversaciones ni contactos del desarrollador.

Para actualizar, cierra VICTOR y ejecuta el nuevo instalador sobre la misma carpeta.
Se conservan `.env`, la configuración y los datos creados por los usuarios. Para
desinstalar, usa **Configuración de Windows → Aplicaciones → VICTOR.IA**. Los datos
personales se conservan; la desinstalación no los elimina automáticamente.

El instalador todavía no tiene una firma comercial de editor: Windows puede
mostrar un aviso de reputación. Comprueba el origen y el SHA256 publicado antes de
ejecutarlo. También permanece disponible el ZIP portátil como alternativa.

## Qué incluye VICTOR.IA 8

| Área | Funciones |
| --- | --- |
| Conversación | Streaming, Markdown, historial y memoria local; OpenAI, Anthropic, Gemini y Ollama. |
| Voz | Whisper local o transcripción OpenAI con clave; activación por «VICTOR», petición tras saludo, interrupción, reducción de ruido/eco y volumen progresivo de música. |
| Spotify | Reproductor integrado, carátula, biblioteca, búsquedas, controles y coincidencia aproximada por título y artista. |
| WhatsApp | Página oficial integrada con la paleta Grafito, vinculación QR y conversaciones recientes en Inicio. |
| Google y Telegram | Correos y eventos dentro de la app; listado y detalles de Drive con OAuth; Telegram con usuarios autorizados. |
| Control remoto | Emparejamiento local HTTPS por QR, pantalla, ratón táctil y teclado incremental. |
| Imágenes | Elección OpenAI/Gemini, generación cancelable, visualización en el chat, historial, ampliar y guardar. |
| Programación | Secciones Codex y Claude Code con terminales de sus CLIs oficiales, selección de proyecto y herramientas propias de cada agente. |
| Escritorio | Abrir aplicaciones, archivos, búsquedas, volumen y capturas, con confirmaciones según el riesgo. |

## Configurar tus servicios

Abre **Ajustes → Inteligencia artificial**. Guarda las claves de los proveedores que quieras utilizar; las claves introducidas en la interfaz se protegen localmente mediante Windows DPAPI. También puedes usar `.env` siguiendo `.env.example`; ese archivo es texto local y no debe compartirse.

- **OpenAI:** clave API o conexión oficial de cuenta ChatGPT cuando la cuenta y el servicio sean elegibles. Los modelos disponibles se consultan; no todos están disponibles para todas las cuentas. [Panel API oficial](https://platform.openai.com/api-keys).
- **Gemini:** exclusivamente API key. [Obtener clave en Google AI Studio](https://aistudio.google.com/apikey). No incluye inicio de sesión Google mediante Gemini CLI.
- **Anthropic:** clave API. [Claude Console](https://platform.claude.com/).
- **Ollama:** servidor local instalado y modelo descargado por el usuario; no necesita clave API.

Generar imágenes requiere una **clave API propia con permisos y cuota**, aunque uses cuenta ChatGPT para conversar. La prueba real de Gemini durante el desarrollo devolvió un error 429 de cuota; no se presenta como una generación exitosa. Los servicios pueden cobrar según sus condiciones. Spotify integrado necesita Premium y configuración OAuth. Gmail/Calendar/Drive necesitan un cliente OAuth de Google independiente de Gemini. WhatsApp se vincula desde su QR oficial.

La voz empieza en modo manual y sin escucha automática. Para activación por nombre,
prepara el micrófono y selecciona escucha continua. Drive solo tiene permisos de
metadatos: leer o editar el contenido requiere permisos adicionales. Contactos,
Keep y Tareas todavía no tienen lectura integrada. La autorización inicial de
Google se realiza en el navegador oficial. La reducción de ruido y eco depende
del hardware y de la posición de los altavoces.

## Ejecutar desde el código fuente

La rama **main** contiene el código actual. Las etiquetas históricas conservan
las versiones anteriores y la etiqueta `v8.0.0-react-preview` identifica la base
de esta preview.

1. Instala Python 3.12 x64 en Windows y descarga el ZIP de fuentes o clona el repositorio.
2. Ejecuta `instalar.bat`. Instala dependencias y compila los hosts de Spotify y WhatsApp desde C# y un SDK WebView2 oficial con SHA256 verificado.
3. Asegúrate de tener [WebView2 Runtime oficial](https://developer.microsoft.com/microsoft-edge/webview2/) instalado.
4. Compila la interfaz siguiendo la guía de Tauri/React y ejecuta `iniciar.bat`.
   Los BAT son herramientas de desarrollo; el instalador utiliza un acceso EXE.

Para los agentes, instala Node.js LTS y Git para Windows/Git Bash. Ejecuta en la raíz del proyecto:

```powershell
npm install --prefix data/agent_cli --ignore-scripts --no-audit --no-fund @openai/codex@0.162.1 @anthropic-ai/claude-code@2.1.197
```

Los ejecutables oficiales mantienen sus propios permisos y autenticación. Cada usuario conecta su cuenta o clave desde el flujo oficial; VICTOR no incluye credenciales de los agentes ni saldo. Para construir solo los hosts:

```powershell
.venv\Scripts\python.exe tools\build_webview2.py
```

## Versiones e historia

La **versión 8 React Preview** está publicada junto con las siete etapas anteriores,
desde v1.0.0 hasta v7.0.0. Las versiones 1–6 se importaron de sus ZIP reales
conservados; sus commits registran la importación, no fechas originales simuladas.
Cada release describe sus avances y limitaciones. Los paquetes históricos pueden
necesitar el entorno descrito en su documentación.

[Historia por etapas](docs/HISTORIA.md) · [Changelog](CHANGELOG.md) · [Procedencia y hashes de las copias originales](docs/SNAPSHOTS.json) · [Registro detallado de desarrollo](docs/REGISTRO_DESARROLLO.md).

## Verificación y datos locales

Consulta [VERIFICACION.md](VERIFICACION.md) para distinguir pruebas automatizadas, fixtures y comprobaciones reales. Las pruebas que necesitan servicios externos son optativas; el resto no envía mensajes ni usa cuentas personales.

`.env`, `data/`, `workspace/`, sesiones, bases de datos, cachés, entornos y binarios compilados están excluidos de Git. El portátil distribuye dependencias separadas del historial del código. Revisa [avisos de terceros](THIRD_PARTY_NOTICES.md). VICTOR.IA es un proyecto independiente y no está afiliado a los proveedores integrados.
