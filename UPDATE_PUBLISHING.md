# Publicación de actualizaciones VICTOR.IA

## 1. Preparar la versión

1. Actualiza `victor/version.py` con una versión nueva, mayor que la anterior.
2. Ejecuta las pruebas y `compileall` antes de empaquetar.
3. Genera la distribución portátil con `tools/build_portable.py --public` (más los argumentos de destino/runtime indicados por su ayuda). La copia pública activa las cuentas y la comprobación obligatoria de versión; la configuración del equipo de desarrollo no se cambia.

## 2. Firmar y publicar

1. Genera las claves una sola vez con:

   ```powershell
   .venv\Scripts\python.exe tools\sign_update.py --init-keys
   ```

2. Firma el ZIP oficial:

   ```powershell
   .venv\Scripts\python.exe tools\sign_update.py --version 8.1.0 --asset VICTOR_IA_v8.1.0_Windows_x64.zip --url https://github.com/NTMatias/VICTOR-IA/releases/download/v8.1.0/VICTOR_IA_v8.1.0_Windows_x64.zip --minimum-version 8.1.0 --notes-file novedades.txt --output update.json
   ```

3. Publica juntos el ZIP y `update.json` en el mismo release de GitHub.
4. Copia únicamente el contenido de `data/update_signing/public.hex` a `deployment.json`. La clave privada cifrada nunca se publica ni se incluye en el paquete.

## 3. Actualizaciones obligatorias

- **Por defecto, `sign_update` publica una actualización obligatoria:** establece la versión mínima igual a la nueva versión. `--optional` permite publicar una excepción opcional; no se combina con `--minimum-version`.
- El cliente está bloqueado cuando su versión instalada es **menor** que `minimum_version`. Una versión igual ya está al día.
- La comprobación ocurre antes del inicio de sesión y antes de crear la interfaz principal o activar herramientas, agentes e integraciones.
- El paquete público usa `updates.require_check: true`: sin poder verificar el feed, ofrece reintentar o salir, sin un botón para saltarse la comprobación.
- Una actualización obligatoria empieza a descargarse automáticamente. Se verifica, se instala después del cierre y se reinicia VICTOR; solo entonces se permite entrar con la versión nueva.
- Mientras la app está abierta, se consulta el feed cada cinco minutos. Cuando se conoce un bloqueo obligatorio, se cancelan las órdenes, se detienen agentes y control remoto y se bloquean nuevos trabajos.
- El cliente guarda el último manifiesto firmado. Si no hay Internet y ese manifiesto conocido marca la versión instalada como bloqueada, la actualización sigue siendo obligatoria.
- Las instalaciones de desarrollo sin `require_check` conservan el modo sin conexión cuando no existe un bloqueo firmado conocido.

Antes de distribuir, publica el ZIP y su `update.json` firmado en un release oficial. El feed actual es `https://github.com/NTMatias/VICTOR-IA/releases/latest/download/update.json`. Mientras falte ese archivo, una distribución pública estricta no permitirá entrar. No publiques el ZIP de fuentes como paquete de actualización ni reutilices un ZIP antiguo con actualizaciones desactivadas: el firmador ahora lo rechaza.

Las instalaciones antiguas que nunca incluyeron este actualizador necesitan recibir manualmente la primera distribución que lo contiene. El registro de una cuenta no puede modificar por sí solo un programa antiguo o un equipo apagado. Los siguientes cambios se distribuyen al abrir la app o en su siguiente comprobación con Internet. Esto es una política del cliente oficial; no garantiza impedir el uso de una copia manipulada.

## 4. Instalación y datos

- El cliente descarga el ZIP, comprueba SHA256 y verifica la firma Ed25519.
- El instalador externo espera a que VICTOR cierre, vuelve a comprobar el hash y aplica el paquete.
- Se conservan `data/config.json`, `data/profiles/`, `data/updates/`, `data/update_signing/`, credenciales cifradas, `.env` y `workspace/`.
- Antes de sobrescribir, el instalador crea una copia de respaldo en `data/updates/backup-...`.
- Si falla la copia, restaura automáticamente los archivos sobrescritos y escribe el estado en `data/updates/update-VERSION.json`.

## 5. Recuperación

1. Abre el último `data/updates/update-VERSION.json` y revisa `status` y `error`.
2. Si el estado es `failed`, el respaldo `data/updates/backup-VERSION-...` contiene los archivos anteriores que fueron tocados.
3. Vuelve a abrir VICTOR y pulsa «Reintentar» en el panel de actualización.
4. Si Windows se apagó durante la instalación, ejecuta `ABRIR VICTOR.bat`; el instalador no borra datos personales y puede reintentarse.

## 6. Seguridad

- El feed solo acepta HTTPS desde el repositorio oficial.
- El manifiesto debe estar firmado con Ed25519 y el paquete debe coincidir con su hash SHA256.
- La versión dentro de `victor/version.py` del ZIP debe coincidir con la versión publicada.
- No distribuyas ni publiques `data/update_signing/private.dpapi`; guárdalo solo en el equipo usado para firmar.
