# VICTOR.IA — Auditoría defensiva de seguridad

Fecha: 17 de octubre de 2026. Objetivo: `C:\Users\User\Desktop\VICTOR_IA`.

## Resumen ejecutivo

La revisión dirigida de las diez áreas solicitadas encontró **7 problemas de seguridad/integridad confirmados y 1 error funcional confirmado**: 1 de gravedad alta y 7 de gravedad media. No se confirmó una vulnerabilidad crítica ni ejecución de comandos arbitrarios desde Internet sin autenticación. Esto no demuestra que no existan otros problemas.

El principal fallo es que bloquear VICTOR no detiene las terminales de programación. También hay una carrera que puede reactivar el estado interno de autenticación después de bloquearlo, un endpoint Spotify que sigue entregando tokens mientras la app está bloqueada, dos problemas del instalador, una consulta de diagnóstico que pierde el aislamiento por cuenta y una separación insegura entre validar DNS y conectar. Las herramientas de archivos, además, no funcionan con el espacio de trabajo predeterminado de una cuenta en la nube.

**15 pruebas nuevas terminaron correctamente, sin omisiones.** En las pruebas de reproducción, «OK» significa que se reprodujo el fallo esperado; no significa que esté corregido. Las pruebas usan directorios temporales, claves generadas para la prueba, cuentas ficticias y llamadas simuladas. Dos pruebas ejecutan el instalador PowerShell real exclusivamente sobre instalaciones desechables. Otra prueba usa un servidor HTTP en loopback con un token ficticio. No se contactó Supabase, Telegram, WhatsApp, Google ni proveedores IA. No se leyeron credenciales, sesiones, conversaciones ni bases de datos reales.

No se aplicaron correcciones de seguridad ni cambios de producción durante esta auditoría. La optimización y limpieza se documentarán por separado para no alterar la evidencia.

## Método, alcance y límites

Se utilizó la skill `security-best-practices`, sus referencias de FastAPI y JavaScript general, y lectura directa del código. La skill no incluye una guía específica de PySide6/Qt Quick ni C# WebView2: esas partes se revisaron por sus fronteras de confianza y controles observables. Este informe es una auditoría manual con pruebas propias; no es un resultado completado del complemento Codex Security Deep Scan, cuyo intento anterior no pudo iniciarse.

Lenguajes/componentes encontrados: Python, PySide6 Widgets y Qt Quick/QML, FastAPI/Starlette/Uvicorn para LAN, JavaScript del reproductor y páginas de cuenta, C# WinForms/WebView2, PowerShell del actualizador y SQL de Supabase/PostgreSQL. Se revisaron los módulos de autenticación, núcleo, registro de herramientas, políticas, archivos, comandos Windows, automatización, control remoto, Telegram, OAuth, almacenamiento de credenciales, WebView2, terminales, actualizador y construcción pública. Se contrastaron entradas, controles y destinos, no solo patrones de texto.

Se excluyeron del contenido leído `.env`, `deployment.json` real, datos de cuentas, tokens, perfiles de navegador, claves privadas, bases de datos e historial. Los tamaños de esas carpetas se obtuvieron únicamente mediante metadatos. El contenido de paquetes externos no se auditó exhaustivamente; solo se inspeccionó el código del transporte DNS relevante. No se consultaron historiales Git ni infraestructura de producción. El SQL se revisó como fuente, sin ejecutar PostgreSQL ni comprobar las políticas desplegadas. Los hosts C# se revisaron estáticamente; no se inició WhatsApp ni se verificó que los binarios existentes correspondan al fuente.

El análisis presupone un usuario normal de Windows. La contraseña de la app y DPAPI no constituyen una barrera frente a malware con los mismos permisos del usuario de Windows. Esa limitación no se presenta como una vulnerabilidad remota.

Evidencia reproducible, fuera de producción:

- `C:\Users\User\Documents\Codex\2026-09-23\act-a-como-un-cto-arquitecto\audit-victor-20261017\validate_audit.py`
- En el mismo directorio: `validation_results.json`, `inventory_before.json`, `benchmark_isolated.py` y `performance_baseline.json`.
- Ejecución: `.venv\Scripts\python.exe -B -X utf8 <ruta-a-validate_audit.py>` desde la raíz del proyecto. Requiere Windows/PowerShell y las dependencias actuales. Las pruebas de vulnerabilidad deben cambiar de expectativa cuando se implementen las correcciones.

## Hallazgos confirmados, ordenados por gravedad

### 01 — Los agentes siguen trabajando después de bloquear la app

- **Gravedad:** alta. Frontera afectada: bloqueo de sesión frente a procesos con capacidad de modificar archivos/ejecutar herramientas.
- **Archivo y líneas:** `victor/gui/app.py:517–527`, `victor/gui/app.py:825–834`; `victor/gui/agents.py:25`, `victor/gui/agents.py:77–82`; `victor/agents/terminal.py:67–89`.
- **Explicación:** el bloqueo detiene voz, herramientas ordinarias, remoto y vistas de WhatsApp/Spotify. No detiene las terminales Codex/Claude. Sus procesos y el puente de entrada no dependen de `core.registry.access_check`.
- **Evidencia técnica:** `lock_session()` no recorre `agent_pages`; `stop()` tampoco. En cambio, el manejo de actualización obligatoria sí hace `for page in self.agent_pages.values(): page.backend.stop()` en `app.py:1091`. La ejecución ConPTY tiene su propio ciclo, detenido únicamente por `self.stopped`.
- **Consecuencias:** un trabajo iniciado antes del bloqueo puede seguir alterando el proyecto, accediendo a archivos autorizados por el CLI o consumiendo cuota. El usuario puede creer que el candado suspende todas las acciones. No se demostró que un atacante externo pueda iniciar un agente desde una sesión bloqueada.
- **Comprobación:** `test_02` ejecutó el método real de bloqueo extraído del AST con servicios ficticios: se llamó al cierre remoto y hubo **cero** llamadas a detener agentes. No se arrancó ningún CLI ni se ejecutaron comandos reales de un agente.
- **Solución recomendada:** cancelar/detener ambos backends al bloquear, esperar su cierre de forma asíncrona y comprobar autenticación/actualización en `AgentPage.start` y `TerminalBridge.input`. Definir si el bloqueo suspende o cancela el trabajo y mostrar el resultado. Una bandera de UI por sí sola no detiene procesos ya iniciados.

### 02 — Una renovación tardía puede reactivar una sesión bloqueada

- **Gravedad:** media; afecta el estado de autorización que consumen núcleo y herramientas.
- **Archivo y líneas:** `victor/cloud_auth.py:58–76`, `victor/cloud_auth.py:90–94`; consumidores en `victor/gui/app.py:44–45`.
- **Explicación:** `_refresh()` inicia una petición y después acepta su respuesta sin comprobar que siga perteneciendo a la misma generación de sesión. `lock_session()` borra el estado pero no invalida respuestas pendientes. `_accept()` vuelve a poner `authenticated=True`.
- **Evidencia técnica:** el bloqueo no comparte una operación atómica/generación con la renovación. El `RLock` de `_accept()` no cubre la petición ni invalida su resultado. Dos renovaciones tampoco se serializan.
- **Consecuencias:** después de pulsar Bloquear, los controles internos pueden volver a considerar autenticado al usuario sin una nueva contraseña. La pantalla puede permanecer en login: **no se demostró un cambio automático a la pantalla principal**. Las renovaciones concurrentes también pueden provocar errores con tokens rotatorios, según el proveedor.
- **Comprobación:** `test_01` pausó una respuesta ficticia de renovación, bloqueó y luego la liberó: el estado pasó de `False` a `True`. `test_15` confirmó dos usos concurrentes del mismo refresh token ficticio. No se accedió a una cuenta real ni se comprobó revocación en Supabase.
- **Solución recomendada:** contador de generación de sesión invalidado por bloqueo/logout; aceptar respuestas solo si coinciden generación, propietario y token esperado. Serializar la renovación, publicar el resultado atómicamente y rechazar callbacks viejos de login/restauración. Añadir pruebas de bloquear/cerrar durante una petición pendiente.

### 03 — El servidor Spotify entrega tokens con VICTOR bloqueado

- **Gravedad:** media; requiere conocer la capability aleatoria de esa ejecución.
- **Archivo y líneas:** `victor/integrations/spotify_web.py:60–75`, `victor/integrations/spotify_web.py:93–98`; `victor/gui/app.py:517–527`; renovación en `victor/integrations/spotify.py:156–162`.
- **Explicación:** el servidor HTTP valida Host, Origin y la ruta secreta, pero `/token` no consulta el bloqueo de VICTOR. Bloquear cierra el WebView visible, pero no llama a `spotify_web.stop()`. El endpoint `ready` también invoca directamente al manager sin pasar por el registro.
- **Evidencia técnica:** `self.reply(200, {'token':owner.manager.streaming_token()})` se ejecuta fuera del registro de herramientas. `streaming_token()` puede renovar la credencial OAuth. La capability no se invalida al bloquear.
- **Consecuencias:** una página previamente autorizada o un proceso local que conozca la capability puede seguir obteniendo el token OAuth mientras la app está bloqueada. El token tiene los scopes de la integración, no una capacidad limitada por la contraseña de VICTOR. **No** se demostró acceso desde una web arbitraria sin la capability; el servidor escucha solo en loopback.
- **Comprobación:** `test_06` arrancó el servidor real con un manager ficticio, ejecutó el método de bloqueo y consultó `/token` localmente: devolvió HTTP **200** y únicamente el token sintético de prueba.
- **Solución recomendada:** política de acceso compartida antes de cualquier endpoint sensible, detener/inutilizar el servidor al bloquear, limpiar solicitudes y rotar la capability al desbloquear. Mantener Host/Origin/loopback; cerrar el WebView no equivale a revocar el servidor.

### 04 — La protección de datos del instalador distingue mayúsculas en un sistema que no lo hace

- **Gravedad:** media, integridad de datos durante actualización.
- **Archivo y líneas:** `tools/apply_update.ps1:29–35`, `tools/apply_update.ps1:73–92`.
- **Explicación:** `.StartsWith('data/')` y `.StartsWith('workspace/')` usan comparación sensible a mayúsculas. En Windows/NTFS habitual, `DATA` y `data` identifican la misma carpeta. Una entrada `DATA/personal.txt` no se considera protegida y se copia sobre el archivo personal.
- **Evidencia técnica:** se compara una ruta relativa de ZIP sin normalizar la comparación conforme al sistema de archivos. El problema también aplica a variantes de `workspace` y a la excepción de modelos/agentes.
- **Consecuencias:** un paquete de actualización mal construido puede sobrescribir preferencias, perfiles u otros datos que se prometía conservar. No es un bypass de Ed25519: un atacante de red no puede instalar un paquete sin firma; el problema aparece al instalar un paquete aceptado.
- **Comprobación:** `test_04` ejecutó el instalador real sobre una carpeta temporal: `data/personal.txt` pasó de contenido ficticio personal a contenido ficticio del paquete `DATA/personal.txt`; el instalador devolvió éxito.
- **Solución recomendada:** normalizar segmentos y usar comparación ordinal sin distinguir mayúsculas; validar destino final dentro de la raíz y rechazar reparse points. Sustituir exclusiones amplias por una lista de destinos de programa permitidos, conservando datos por diseño. Probar `DATA`, `Data`, `WORKSPACE` y combinaciones de separadores.

### 05 — La reversión de actualización deja archivos nuevos de una instalación fallida

- **Gravedad:** media, consistencia/integridad del código instalado.
- **Archivo y líneas:** `tools/apply_update.ps1:83–92`, `tools/apply_update.ps1:101–124`.
- **Explicación:** la reversión restaura archivos que tenían backup, pero no elimina los que no existían antes. Un fallo después de copiarlos deja una mezcla de versiones. Incluso un fallo al reiniciar entra en esa reversión parcial.
- **Evidencia técnica:** `$updated` registra rutas pero no si eran nuevas. El catch solo ejecuta `Copy-Item` si existe `$backup`; los demás destinos permanecen.
- **Consecuencias:** módulos, DLL o recursos nuevos pueden permanecer con el código viejo y cargarse en el siguiente arranque, provocar cierres o invalidar la recuperación. No se afirmó que esos archivos se ejecutaran en la prueba ni que esto permita instalar software sin firma.
- **Comprobación:** `test_05` usó una instalación desechable sin intérprete de reinicio: salida **1**, estado `failed`, archivo anterior restaurado y archivo nuevo todavía presente.
- **Solución recomendada:** diario transaccional de archivos nuevos/reemplazados, rollback que elimine solo los nuevos de esa transacción y restaure los reemplazados; separar fallo de instalación de fallo de relanzamiento. Comprobar requisitos antes de modificar y ensayar interrupciones a mitad del proceso.

### 06 — El diagnóstico consulta el perfil global en lugar del usuario conectado

- **Gravedad:** media; aislamiento entre cuentas y uso de servicios.
- **Archivo y líneas:** `victor/gui/maintenance.py:145–152`; `victor/diagnostics.py:74–76`, `victor/diagnostics.py:24–41`; `victor/config.py:49–63`, `victor/config.py:194–197`.
- **Explicación:** el botón de diagnóstico pasa únicamente `config.root`. El proceso hijo construye `ConfigManager(root)` y selecciona `root/data`, aunque la app conectada esté usando `root/data/profiles/<UUID>`.
- **Evidencia técnica:** la ruta del perfil no aparece en los argumentos; el constructor pierde `profile_scoped`. El diagnóstico hace una petición IA y consulta integraciones si encuentra configuración global.
- **Consecuencias:** un usuario puede ver resultados de conectividad correspondientes al propietario o generar un pequeño consumo con credenciales globales en vez de las suyas, si existen. Si no existen, puede recibir errores falsos aun teniendo sus propias claves. No se recuperó ni mostró ninguna clave real.
- **Comprobación:** `test_07` ejecutó el método real extraído del AST con un QProcess simulado y comprobó la ruta enviada. Dos ConfigManager reales en un directorio temporal confirmaron que seleccionan almacenes distintos. No se ejecutaron consultas reales a servicios.
- **Solución recomendada:** pasar explícitamente el directorio de datos autorizado del usuario, validarlo contra su UUID y construir el diagnóstico con ese perfil. Impedir fallback a claves globales, limitar las sondas a la sesión vigente y cancelar resultados al bloquear.

### 07 — La dirección DNS validada no queda vinculada a la conexión web

- **Gravedad:** media; SSRF condicionado a DNS controlado por un atacante y a que la fuente aparezca en una búsqueda.
- **Archivo y líneas:** `victor/web/search.py:17–39`, `victor/web/search.py:74–82`.
- **Explicación:** primero se resuelve el dominio y se comprueba que sus IP sean públicas. Después `requests.get(url)` vuelve a conectar por el nombre, sin fijar la IP validada. Una segunda resolución puede devolver una dirección privada.
- **Evidencia técnica:** `public_url()` devuelve solo el string original, no un destino de conexión verificado. Se contrastó con el `urllib3.util.connection.create_connection` instalado, que vuelve a llamar a `socket.getaddrinfo` al conectar. Las redirecciones desactivadas no corrigen este cambio de DNS.
- **Consecuencias:** una fuente HTTP manipulada podría provocar peticiones GET a servicios locales/LAN y llevar parte de su respuesta HTML al contexto de IA. El lector admite HTTP y HTTPS; no se afirma que se pueda saltar la validación de certificados de HTTPS. No permite por sí sola comandos Windows ni envío de credenciales de la app. El atacante necesita controlar el DNS; los destinos privados escritos directamente sí se bloquean.
- **Comprobación:** `test_14` simuló una primera resolución pública y una segunda loopback; el transporte simulado consumió la segunda sin validación y el extractor aceptó la respuesta ficticia. **La vulnerabilidad del flujo está confirmada, pero no se realizó explotación de red real ni se midió comportamiento DNS de un atacante.**
- **Solución recomendada:** resolver/validar y conectar al mismo destino mediante un transporte que preserve Host/SNI y validación TLS; revisar el peer de conexión y cada reconexión/redirección. No desactivar verificación TLS. Como defensa adicional, negar egreso a loopback/LAN en el componente de lectura web.

### 08 — El espacio de trabajo de las cuentas cloud está dentro de una ruta prohibida

- **Gravedad:** media. **Error funcional confirmado**, no un escape de permisos.
- **Archivo y líneas:** `victor/config.py:51–60`; `victor/security.py:126–140`; selección en `main.py:41–44`.
- **Explicación:** las cuentas cloud reciben `data/profiles/<UUID>/workspace` como raíz autorizada. La política prohíbe toda `config.data_dir`, incluida esa subcarpeta. Por tanto crear/listar/copiar archivos en el workspace predeterminado se rechaza.
- **Evidencia técnica:** la comprobación de rutas protegidas ocurre antes de la aceptación de raíces autorizadas y bloquea cualquier descendiente de `data_dir`.
- **Consecuencias:** se pierden funciones de archivos para usuarios registrados. Una corrección apresurada quitando la protección de todo `data_dir` expondría credenciales e historial; hay que conservar esa frontera.
- **Comprobación:** `test_03` aceptó `file.txt` en un workspace de instalación normal y rechazó la misma ruta relativa en el perfil cloud temporal con «Ruta protegida».
- **Solución recomendada:** ubicar workspaces por usuario fuera del árbol de datos sensibles o introducir una excepción estrecha únicamente para el workspace, protegiendo explícitamente credenciales, perfiles vecinos y código. Añadir pruebas positivas de uso normal y negativas de acceso a otros perfiles.

## Sospechas y límites pendientes — no se cuentan como vulnerabilidades confirmadas

### S1 — Prompt injection y salida de información mediante herramientas de bajo riesgo

`victor/core.py:184–215`, `victor/context.py:50–77`, `victor/tools/registry.py:61–76`, `victor/security.py:59–63`.

Los resultados web, correos, recuerdos y resúmenes pueden contener instrucciones hostiles. Existen advertencias de «datos, no instrucciones» y confirmaciones para acciones sensibles. Sin embargo, la política normal permite lecturas y búsquedas de riesgo bajo sin diálogo; no existe una política independiente que vincule cada consulta saliente a la intención original del usuario. Un modelo que obedeciera contenido externo podría combinar lectura de memoria y búsqueda con datos privados. **No se probó que el modelo real obedezca esa inyección ni se exfiltró información.** Requiere una batería de evals con modelo simulado y, después, pruebas consentidas de proveedor con secretos canario ficticios. Recomendación: separación de datos no confiables, permisos por turno y revisión de salida de datos, sin atribuir al prompt la capacidad de conceder permisos.

### S2 — Ventanas de carrera de archivos y reparse points

`victor/security.py:122–125`, `victor/system/files.py:28–44`, `tools/apply_update.ps1:78–91`.

Las comprobaciones de ruta y la apertura/copia son operaciones separadas. Un proceso local que pueda sustituir directorios entre ambas podría cambiar el destino. No se ejecutó una carrera ni se crearon junctions reales en datos del usuario. No se afirma escape confirmado; además, ese atacante requiere permisos locales relevantes. Validar con directorios temporales y handles ligados a identidad, no relajando las comprobaciones existentes.

### S3 — Límite de eventos de acceso cloud no atómico

`cloud/schema.sql:49–56`.

La comprobación «último minuto» y la inserción no usan un bloqueo por usuario; transacciones simultáneas podrían registrar más eventos de los previstos. No se ejecutó PostgreSQL ni se hicieron peticiones al RPC real. Validar en una instancia de prueba; si se reproduce, serializar por perfil o utilizar una restricción/bucket temporal. El cliente nunca debe poder concederse rol administrador.

### S4 — Aislamiento de las terminales oficiales y entorno heredado

`victor/agents/terminal.py:49–67` elimina algunas API keys del entorno, pero hereda el resto y ejecuta el CLI con los permisos del usuario. La UI avisa en `victor/gui/agents.py:54` que el agente tiene sus propios permisos. No se inspeccionaron credenciales del CLI ni su configuración efectiva de sandbox. No se afirma que las raíces de archivos de VICTOR limiten a Codex/Claude: **no las limitan**. Definir y probar una política propia de ejecución antes de anunciar un sandbox común; no tratar `cwd` como aislamiento.

## Controles comprobados y falsos positivos descartados

| Área | Evidencia | Resultado y límite |
|---|---|---|
| Herramientas ordinarias con sesión bloqueada/revocada | `tools/registry.py:39,71–76`; prueba 08 | Se denegaron sin ejecutar la función ficticia. Esto no cubre las rutas directas descritas en 01/03. |
| Terminal Windows del asistente | `system/windows_controller.py:63–69`, `tools/builtins.py:34–35` | Enum cerrado de cuatro diagnósticos, ruta System32, argumentos en lista y `shell=False`. No se confirmó inyección de shell en esta ruta. |
| Rutas ordinarias | `security.py:110–143`; prueba 09 | Traversal, UNC, ADS y código protegido rechazados. Quedan S2 y el error 08. |
| LAN | `local_remote.py:67–91,193–203`; prueba 10 | Origin ajeno rechazado; QR de un solo uso y expiración funcionan. Los tokens viajan en mensaje WebSocket, no en query. No se atacó un servidor de producción. |
| Telegram | `telegram_bot.py:54–65,155–185,264–279`; `security.py:54–55` | Revisión estática: chats privados e IDs permitidos, código efímero con cinco intentos, callbacks ligados a usuario/chat y acciones altas bloqueadas/confirmadas en PC. No se enviaron mensajes ni se probó una cuenta real. |
| SQL local | `memory.py:11–24`; prueba 11 | Cadenas con sintaxis SQL se guardan como datos; no se ejecutan como SQL. |
| Firma de actualización | `updates.py:34–68`; prueba 12 | Una firma efímera válida pasó; alterar payload sin refirmar fue rechazado. Los fallos 04/05 ocurren después de verificar un paquete. |
| Credenciales | `credentials.py:14–19,48–52`; `integrations/spotify.py:28–42`; prueba 13 | DPAPI cifró/recuperó un secreto ficticio; no estaba en claro en el blob. No se descifró ningún almacén real. |
| Roles cloud | `cloud/schema.sql:3–13,22–39,62–64` | El fuente usa RLS y tabla privada de administradores; no metadata editable del cliente. Despliegue real fuera del alcance de esta ejecución. La publishable key pública no es una contraseña ni una service-role key. |
| WhatsApp/WebView2 | `WhatsAppHost.cs:30–33,122–159`; `whatsapp_recent.js:3,56–65` | Origen HTTPS exacto, requests correlacionados, navegación limitada y pipe con ACL del usuario. No se encontró un puente web genérico hacia shell nativo. No hubo prueba dinámica ni auditoría del motor Edge. |
| Terminal QtWebEngine | `gui/agents.py:14–19,64–72`; `terminal/terminal.html:2`; `terminal/terminal.js:8–12` | Navegación local restringida, CSP, sin acceso remoto local-content y serialización JSON de salida. Interpretar VT en xterm no es por sí mismo `eval` de JavaScript. |
| Página de recuperación y chat | `cloud/account.js:9–29,32–55,82–89`; `gui/chat_text.py:34–69` | Texto mediante `textContent`, destino fijo, token solo en memoria, fragmento retirado y recursos HTML/imagen del chat deshabilitados. No se confirmó DOM XSS. |

No se añadió un hallazgo por «sin TLS» en loopback, por ausencia de HSTS ni por un certificado LAN autofirmado sin una cadena de ataque demostrada. No se declararon CVE solo por ver rangos amplios de dependencias.

## Rendimiento observado, sin confundirlo con una mejora aplicada

El benchmark separado creó una GUI Qt/QML real con una cuenta local ficticia, renderizado **offscreen** y servicios online/micrófono/TTS/navegadores/agentes desactivados o simulados. Dos ventanas de unos 5,5 segundos registraron RSS de **191.287.296 bytes visible** y **192.757.760 bytes minimizada** (aprox. 182,4 y 183,8 MiB). El tiempo CPU registrado fue **0,00 % de un núcleo lógico a la resolución de la medición**, no una promesa de consumo cero. El cierre fue limpio. No fue una prueba en hardware de 4 GB ni de reproducción/audio activos.

Se observaron timers de 40 ms en ambas páginas de agentes aun sin procesos activos, y sondeos de 50/100/150 ms en otras partes. Esto justifica investigar sondeos por demanda; no demuestra por sí solo un consumo alto. `MetricsWorker` ya espacia muestras a 5/10 segundos. El tamaño lógico inicial fue **4.922.965.893 bytes**: `data` 2.471.785.316, `build` 1.313.219.232 y `.venv` 1.123.734.887. Estos números no representan RAM ni espacio físico exclusivo; hardlinks y bibliotecas compartidas pueden alterar el almacenamiento real.

La limpieza debe preservar modelos Whisper, Qt Quick, QtWebEngine/WebView2, credenciales, historial y CLIs. No se deben borrar DLLs o paquetes solo por ser grandes. El ZIP borrador de `build/v8-cloud-draft` es un candidato de limpieza recuperable, no una dependencia de ejecución; las cachés de navegadores no deben tocarse mientras estén en uso ni confundirse con sus sesiones.

## Plan de corrección por prioridades — todavía sin aplicar

1. **P0 — Cerrar todos los caminos al bloquear:** detener agentes (01), invalidar peticiones/callbacks viejos con generación de sesión (02), revocar servidor/capability Spotify (03). Probar bloqueo durante streaming, refresh, acciones pendientes y terminal activa; después verificar desbloqueo y relanzamiento normal.
2. **P1 — Proteger la distribución:** corregir comparaciones de rutas Windows (04) y hacer rollback completo (05). Pruebas de mayúsculas, archivos nuevos, error de copia, reinicio fallido, hash/firma incorrectos y preservación de datos ficticios.
3. **P1 — Aislamiento entre cuentas:** propagar perfil al diagnóstico (06) y separar workspace de datos sensibles (08). Probar dos UUID ficticios, workspace funcional, ausencia de fallback del propietario y rechazo de perfiles vecinos.
4. **P1 — Lectura web segura:** ligar resolución validada a conexión (07), manteniendo TLS y comprobando reconexiones. Probar DNS público/privado alterno enteramente en laboratorio.
5. **P2 — Validar sospechas:** evals de prompt injection con canarios, carreras de rutas en instalación desechable, concurrencia SQL en PostgreSQL de prueba y política efectiva de los CLIs. No elevar sospechas a «confirmadas» sin evidencia adicional.
6. **P2 — Optimización sin pérdida de funciones:** sondeo de agentes solo cuando hay eventos/proceso, pausar timers no necesarios cuando la app está minimizada, carga diferida de motores/vistas y cachés con presupuesto. Medir escenario idle, Spotify, WhatsApp, voz y agente por separado con RSS/CPU del árbol, latencia y cierre. Conservar los módulos compartidos que usan funciones activas.
7. **P2 — Distribución y mantenimiento:** separar productos de build del fuente, mantener una distribución pública reproducible con manifiesto firmado, inventario de dependencias y limpieza recuperable registrada. No publicar los borradores actuales como si incluyeran estas correcciones.

Antes de aplicar correcciones de producción, el propietario debe revisar este informe. Criterio de salida: pruebas que hoy reproducen fallos convertidas en regresiones que exijan bloqueo/preservación, más prueba funcional de chat, voz, archivos, Spotify, WhatsApp, Telegram en entorno de prueba, remoto y actualización. No basta con que un test de cadenas o la compilación pase.
