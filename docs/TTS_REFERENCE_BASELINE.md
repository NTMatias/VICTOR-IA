# Voz local de VICTOR.IA — estado de implementación

Actualizado: 13 de octubre de 2026. Implementación gradual, con comprobaciones estructurales y pruebas de integración. **No es una certificación de calidad de voz ni de rendimiento en 4 GB.**

## Qué quedó implementado

- Chatterbox LATAM exacto, con T3 especializado y decodificador V3. No se sustituye por Turbo, el modelo multilingüe genérico, Edge TTS o SAPI.
- Un único proceso de inferencia, reutilizado entre respuestas, separado del proceso de PySide6. Torch permanece fuera del intérprete de la interfaz.
- Texto recibido mediante streaming, segmentación incremental y reproducción progresiva **por frases completas**. No se promete streaming de muestras dentro de una frase.
- Cola de frases limitada, cola de audio de dos elementos, caché de ocho frases y hasta 16 MiB. PCM mono de 24 kHz, bloques de reproducción de 40 ms.
- Detener descarta las colas, interrumpe la reproducción y termina el proceso cuando está generando. Si el modelo está inactivo, se conserva para la siguiente respuesta. El cierre libera el proceso y sus archivos temporales.
- Precarga diferida únicamente con voz activada, archivos instalados y memoria admitida. Hilos de CPU limitados dinámicamente a un máximo de cuatro.
- Límite de memoria de proceso mediante Job Object de Windows y vigilancia de RAM disponible. Ante presión de memoria se termina solamente el trabajador TTS; no se cierra Whisper ni otra aplicación.
- Se conserva la activación por VICTOR, la interrupción, la espera de respuesta y la bajada progresiva de volumen. La reproducción comienza después de la bajada de música.
- Inferencia sin red: no acepta conexiones salientes ni usa APIs TTS. La instalación inicial sí requiere Internet.

```mermaid
flowchart LR
    A[Streaming de la IA] --> B[Segmentación y cola limitada]
    B --> C[Un trabajador Chatterbox LATAM]
    C --> D[Cola PCM y caché limitada]
    D --> E[Reproducción fuera de Qt]
    F[RAM disponible y Job Object] --> C
    G[Detener o interrupción por VICTOR] --> C
    G --> E
```

## La única identidad vocal

Se reutilizan las características incorporadas `conds.pt` del repositorio oficial, sin grabaciones nuevas ni voces de terceros añadidas. No hay selector de voces. Sus características se cargan una vez por trabajador.

**Todavía no se ha escuchado ni certificado que esta identidad incorporada sea masculina, natural y latinoamericana.** El ajuste LATAM no demuestra por sí solo el género de la voz condicionada. No se debe presentar esta versión como la voz masculina definitiva ni distribuirla como validada hasta hacer la audición. Si la identidad incorporada no cumple, se necesitará una referencia masculina con permiso comprobable; no se activará silenciosamente otro motor o identidad. Tampoco se tomó el audio predeterminado femenino de la demo oficial ni una muestra masculina de licencia no comprobada.

## Instalación y distribución

Desde la raíz del proyecto, con Python 3.12 de 64 bits:

```powershell
.venv\Scripts\python.exe -m victor.voice.tts_setup --install
```

También existe «Instalar voz local» en Ajustes → Voz. La descarga se ejecuta fuera del hilo de interfaz y puede cancelarse. La instalación de esta PC ya descargó y verificó los archivos; no es necesario repetirla.

Archivos necesarios:

| Directorio | Contenido |
|---|---|
| `data/tts_latam/` | T3 LATAM, V3, encoder, características vocales, tokenizer y recibo SHA-256 |
| `data/tts_runtime/source/` | Código LATAM oficial fijado, encabezados de licencias y licencia MIT |
| `data/tts_runtime/source_verified.json` | Revisión y huellas del código instalado |
| `data/tts_runtime/requirements-lock.txt` | Versiones efectivamente instaladas |
| `data/tts_runtime/env/` | Entorno CPU separado para desarrollo |
| `data/tts_runtime/python/` | Intérprete relativo de 64 bits creado por el empaquetador portátil |

El empaquetador `tools/build_portable.py` incluye los recursos TTS cuando están instalados, sus dependencias y este documento. No se generó ni probó un nuevo paquete portátil durante esta etapa. Copiar una carpeta de entorno virtual de desarrollo a otra PC no sustituye el empaquetado del intérprete relativo.

Dependencias principales probadas: Torch y torchaudio 2.8.0 **CPU**, NumPy 1.26.4, Transformers 4.46.3, diffusers 0.29.0, s3tokenizer 0.3.0, safetensors 0.5.3, librosa 0.10.2.post1, resemble-perth 1.0.1 y omegaconf 2.3.0. El instalador permite construir únicamente el paquete Python puro antlr4 4.9.3 cuando no hay rueda disponible. PySide6 y sounddevice siguen siendo dependencias de la aplicación.

Los cinco recursos de voz ocupan **3.206.769.963 bytes** en disco. El runtime CPU instalado ocupa aproximadamente 3,69 GiB adicionales. Estas cifras **no son el consumo de RAM del modelo**. No se instalaron componentes CUDA. Las licencias de las dependencias permanecen en sus paquetes; los encabezados Apache de los componentes derivados de CosyVoice se conservan.

## Memoria y hardware

La ruta de referencia sin cuantizar exige, como política conservadora, al menos 7 GiB instalados y 4,5 GiB disponibles para el trabajador después de reservar para Windows el mayor de 768 MiB o el 12 % de RAM total. El límite del trabajador no supera 5,5 GiB. Son **umbrales de protección**, no una medida obtenida de una inferencia real.

Se detectan RAM instalada y disponible, núcleos, arquitectura e instrucciones SSE2/AVX/AVX2. En Windows se rechaza esta ruta si no se detecta AVX. La herramienta de medición consulta adaptadores y memoria de NVIDIA sin cargar CUDA. El motor contempla usar una instalación Torch CUDA compatible y con VRAM suficiente, pero el runtime distribuido actualmente es CPU y **la aceleración GPU no está probada**. Detectar una GPU o Vulkan no garantiza que puedan ejecutar este modelo.

| Equipo | Estado real |
|---|---|
| 4 GB sin GPU | Perfil simulado rechazado antes de cargar; no probado en hardware real de 4 GB |
| 8 GB sin GPU | Admisión dependiente de RAM libre; todavía sin inferencia completa medida |
| Esta PC de unos 8 GB, GTX 1060 6 GB | Runtime CPU instalado; las mediciones rechazaron la carga por presupuesto insuficiente |
| 8–16 GB con GPU antigua | Compatibilidad y rendimiento no certificados |
| PC moderna | Ruta CPU preparada; requiere generación, audición y medición reales |

Whisper permanece funcional. El control usa la RAM libre real, incluyendo los demás procesos. No intenta simular más RAM con paginación ni forzar simultáneamente los dos modelos pesados. El límite del TTS no es un límite global de RAM del sistema ni de VRAM.

## GGUF y Q4_0: resultado de la investigación

La revisión evaluada de chatterbox.cpp es `ddca05fb69c2910b0d7b5eae420d360ed98c067b`. Tiene una ruta CLI multilingüe y cuantización, pero la API persistente `Engine` rechaza `t3_mtl`; su implementación persistente corresponde a Turbo. La vía `--input-file` tampoco debe asumirse compatible con el despacho multilingüe.

Los conversores esperan nombres de checkpoints genéricos V2/decoder antiguo. LATAM utiliza un checkpoint especializado y V3. **Renombrar archivos no demuestra compatibilidad de tensores, condicionamiento ni audio.**

`tools/convert_latam_gguf.py` prepara candidatos Q4_0 con los archivos LATAM exactos y revisiones fijadas, sin copiar los checkpoints completos: utiliza enlaces locales y marca la salida `UNVALIDATED_DO_NOT_ACTIVATE`. **No fue ejecutado ni integrado como motor.** Requiere una instalación de desarrollo con gguf, un checkout compatible y suficiente memoria; no requiere esas herramientas en las PCs destinatarias.

Antes de activar el motor nativo faltan: validar cobertura y dimensiones de la conversión V3, añadir una interfaz persistente multilingüe correcta en C++, comparar audio y la identidad fija contra la referencia, compilar Windows y medir RAM, latencia y estabilidad reales, especialmente con 4 GB. No se reutilizaron resultados de otras máquinas como resultados de VICTOR.IA.

Fuentes primarias consultadas: [Chatterbox oficial](https://github.com/resemble-ai/chatterbox), [modelo LATAM](https://huggingface.co/ResembleAI/Chatterbox-Multilingual-es-mx-latam), [API C++ fijada](https://github.com/gianni-cor/chatterbox.cpp/blob/ddca05fb69c2910b0d7b5eae420d360ed98c067b/src/chatterbox_engine.cpp) y [loader LATAM oficial](https://huggingface.co/spaces/ResembleAI/Chatterbox-Multilingual-TTS-es-mx-latam/blob/0d2648c4c1637eccfa8d45c7e192a0ad8d5b1fca/chatterbox/src/chatterbox/tts.py).

## Pruebas reproducibles y resultados

```powershell
.venv\Scripts\python.exe -m unittest tests.test_local_tts -v
data\tts_runtime\env\Scripts\python.exe -m tools.validate_latam_architecture
.venv\Scripts\python.exe -m victor.voice.tts_benchmark --run --repeats 10 --output docs/tts_benchmark_host.json
.venv\Scripts\python.exe -m victor.voice.tts_benchmark --run --memory-cap-gb 4 --output docs/tts_benchmark_simulated_4gb.json
.venv\Scripts\python.exe -m tools.tts_gui_probe
```

La medición registra RAM antes/después, carga inicial, pico de RSS del trabajador y del árbol de aplicación, tiempo hasta PCM disponible, generación, duración, RTF, CPU aproximada, repeticiones y errores. La suma de RSS puede contar páginas compartidas más de una vez. **PCM disponible no significa sonido ya escuchado:** la reproducción física y la bajada de música no están incluidas en ese tiempo. La deriva de memoria por sí sola no prueba una fuga.

Resultados guardados:

- `docs/tts_architecture_validation.json`: 292 tensores T3 y 2.488 del decoder; claves y formas coinciden. Los dos buffers faltantes del tokenizer son reconstruidos por la arquitectura. Validación sobre tensores meta: **sin inferencia ni audio**. Condicionamiento incorporado presente.
- `docs/tts_benchmark_host.json`: carga bloqueada por memoria. Sin resultados inventados de carga, RTF ni primer audio. La aplicación personal no estaba abierta durante esta medición.
- `docs/tts_benchmark_isolated_gui.json`: aplicación Qt con perfil temporal sin cuentas, micrófono ni reproducción. RSS inicial del árbol: **229.871.616 bytes**, aproximadamente 219 MiB. Carga del TTS bloqueada. Esta cifra no incluye un modelo cargado ni representa una sesión personal completa.
- `docs/tts_benchmark_simulated_4gb.json`: **solo simulación del perfil de admisión**, no restricción física de Windows ni prueba de hardware de 4 GB. Carga bloqueada.
- **25 pruebas seleccionadas pasaron**: 15 del sistema local y 10 regresiones de Qt, entrada/interrupción, eco y volumen. Las pruebas locales cubren segmentación, no duplicación, límites, cancelación, errores sin voz alternativa, persistencia entre turnos, doce turnos consecutivos con inferencia simulada, aislamiento de red y coordinación de volumen.
- Se comprobó realmente el Job Object en un hijo desechable: una asignación de 128 MiB quedó impedida por un límite de 64 MiB. No se presionó la memoria de Windows con el modelo pesado.
- Regresiones seleccionadas: ciclo de vida Qt y controles del chat, siete pruebas de entrada/interrupción, detección de eco y recuperación de volumen. No hubo cuentas, micrófono o audio personal en estas pruebas.

No se ejecutó estrés de inferencia real, audición, prueba de pérdidas de memoria del modelo, cuantización nativa, validación GPU ni distribución en otra PC. Los tests antiguos que simulan Edge/SAPI no validan este motor y requieren migración antes de usar una ejecución global como criterio de aceptación.

## Criterio pendiente para una versión final

No declarar terminada la voz masculina ni el soporte de 4 GB hasta completar la audición autorizada de la identidad fija, inferencia real y pruebas de cancelación/eco con sonido, benchmark calentado de varias conversaciones, validación GGUF y pruebas en PCs objetivo. La infraestructura está implementada y el modelo exacto instalado; las garantías de calidad y rendimiento siguen pendientes.
