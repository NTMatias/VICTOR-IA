# Tamaño y rendimiento — 17 de octubre de 2026

Se completó primero la auditoría de `security_best_practices_report.md`. No se corrigió código de producción: el usuario pidió revisar los resultados antes de modificarlo.

## Limpieza realizada

Se envió **únicamente `build/v8-cloud-draft` a la Papelera de Windows**, después de comprobar su ruta absoluta, ausencia de enlaces/junctions y contenido esperado. Contenía un ZIP Windows borrador, un ZIP fuente y tres ficheros de verificación/manifiesto. El arranque y los módulos de ejecución no referencian esa carpeta. Los paquetes estaban desactualizados respecto al código actual; no se modificaron releases de GitHub ni la USB.

- Bytes lógicos retirados de la carpeta: **1.313.219.232** (1,31 GB decimales; 1,22 GiB).
- Tamaño lógico inicial: **4.922.965.893 bytes**, 4,92 GB.
- Tamaño lógico medido después: **3.610.195.896 bytes**, 3,61 GB, antes de añadir este pequeño documento.
- Se comprobaron SHA256 de **217 archivos de fuente/pruebas**: ninguno cambió.
- No se retiraron funciones, bibliotecas, modelos, CLIs, sesiones, credenciales ni datos personales.
- Es recuperable: restaurar `v8-cloud-draft` desde la Papelera. **No se vació la Papelera**, así que no se afirma que esos bytes ya estén libres en el disco del sistema.

El conteo por tamaño de archivo incluye hardlinks. El tamaño posterior contando cada identidad de archivo una sola vez fue 3.374.074.648 bytes; tampoco equivale a espacio asignado físico. No confundir ninguna de estas medidas con RAM.

## Medición de CPU y RAM

Se ejecutó una GUI Qt/QML real en un perfil temporal con cuenta ficticia. Renderizado offscreen, red prohibida, micrófono/TTS/navegadores/agentes desactivados o simulados. No se leyó `.env` ni se abrieron sesiones reales.

| Escenario | Ventana de medida | RSS GUI/árbol | CPU respecto a un núcleo lógico |
|---|---:|---:|---:|
| Visible en reposo | 5,563 s | 191.287.296 bytes, 182,4 MiB | 0,00 % registrado |
| Minimizada en reposo | 5,484 s | 192.757.760 bytes, 183,8 MiB | 0,00 % registrado |

El cierre fue limpio. Había 19 hilos y ningún hijo en los intervalos medidos. El cero refleja la resolución y la ventana de la medición, no una garantía de CPU nula. No se midió la app del usuario con servicios activos ni hardware real de 4 GB. No hubo cambios de CPU/RAM aplicados ni se presenta esta línea base como una mejora conseguida.

## Optimización de producción propuesta para después de revisar el informe

1. Activar el sondeo de cada terminal de agentes solo si tiene proceso o eventos pendientes. Actualmente hay dos timers de 40 ms aun sin agente activo (`victor/gui/agents.py:56`). Conservar el drenaje final al cerrar.
2. Reemplazar los sondeos generales de colas de 50/100/150 ms por notificación Qt o una frecuencia adaptativa; no introducir llamadas a widgets desde workers. Verificar latencia de texto, voz, Detener y cierre.
3. Mantener carga diferida de motores y vistas; no cargar Whisper cuando no se utiliza. No recortar QtWebEngine, Qt Quick, decodificadores de audio ni CLIs solo por tamaño.
4. Establecer presupuestos para cachés de navegador/audio con cierre previo del motor y limpieza selectiva de caché regenerable; nunca borrar todo el perfil de Chromium ni sus bases de sesión. Los metadatos mostraron aproximadamente 864,5 MB decimales en directorios de caché de navegador; no se tocaron porque pueden estar en uso y son datos del usuario.
5. Evitar copias de modelos/CLIs por cuenta compartiendo solo activos inmutables, manteniendo tokens e historial separados. Antes hay que resolver los fallos de aislamiento y workspace del informe.
6. Volver a medir con Spotify, WhatsApp, voz y cada agente por separado; registrar pico RSS del árbol, CPU, tiempo al primer texto/audio y cierre. La suma de RSS puede contar páginas compartidas varias veces.

## Evidencias

Directorio externo a producción:
`C:\Users\User\Documents\Codex\2026-09-23\act-a-como-un-cto-arquitecto\audit-victor-20261017`.

- `inventory_before.json`, `inventory_after.json`: tamaños, hashes e igualdad de fuente.
- `cleanup_results.json`, `cleanup_build_draft.py`: alcance preciso y limpieza recuperable.
- `performance_baseline.json`, `benchmark_isolated.py`: medición y escenario reproducible.
- `validation_results.json`, `validate_audit.py`: 15 pruebas controladas de seguridad.

Las correcciones y optimizaciones de código permanecen pendientes de revisión; esta limpieza solo reduce el peso de la carpeta del proyecto.
