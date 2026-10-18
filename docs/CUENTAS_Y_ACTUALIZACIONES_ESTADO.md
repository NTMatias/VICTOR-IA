# Cuentas y actualizaciones obligatorias

## Implementado en el código fuente

- Comprobación de versión antes del acceso a la cuenta.
- Descarga automática de actualizaciones obligatorias, progreso tanto en el arranque como en la app y botón de reintento.
- Bloqueo de nuevas órdenes y cancelación de voz, agentes y control remoto al detectar una versión obligatoria en ejecución.
- Firma Ed25519, SHA256, conservación de datos, instalador separado y reinicio automático. Se corrigió la ausencia del argumento de reinicio y el lanzamiento en carpetas con espacios.
- Política estricta de Internet en las distribuciones `--public`, que no permite saltarse la comprobación de versión. El feed se consulta cada cinco minutos mientras la app sigue abierta.
- Publicación obligatoria por defecto al firmar; `--optional` es una excepción explícita. El firmador rechaza paquetes de fuentes, paquetes sin política estricta y claves públicas que no coincidan.
- Registro por correo, contraseña de 12–256 caracteres, confirmación, inicio de sesión, perfiles por cuenta, recuperación de contraseña y reenvío de confirmación. El remitente SMTP es una configuración de Supabase, no una clave distribuida dentro de VICTOR.

## Comprobado en los servicios reales

Supabase tiene el registro por correo activado y exige confirmarlo. Las consultas anónimas a perfiles y accesos reciben 401. La página pública de confirmación/recuperación responde 200 y tiene el formulario esperado. La URL de redirección de Supabase apunta a esa página.

El 17 de octubre de 2026 se verificó que el SMTP personalizado está activado y guardado en Supabase: la configuración persiste después de recargar el panel, con host `smtp.gmail.com`, puerto `587` y nombre de remitente VICTOR.IA. El titular completó personalmente la entrada y guardado de la contraseña de aplicación; no se recuperó ni guardó esa clave en el repositorio. Brevo se sustituyó por Gmail debido a la verificación telefónica pendiente. Todavía falta una prueba real de entrega y del enlace de confirmación/recuperación; que la configuración esté guardada no demuestra que Gmail acepte el envío. Gmail aplica límites y el panel advierte sobre posibles problemas de entrega al usar correo personal para mensajes transaccionales.

El feed oficial de GitHub responde **404**: los releases públicos actuales no incluyen `update.json`. Por ese motivo no se activó un bloqueo en la configuración del equipo de desarrollo. El constructor público sí prepara el bloqueo para los clientes que se distribuyan; esos paquetes necesitan su manifiesto publicado antes de utilizarlos.

## Validación

48 pruebas controladas de cuentas, cliente, interfaz y actualizador pasaron, sin fallos. Incluyen paquetes temporales con el instalador real de PowerShell, conservación de datos ficticios, firma incorrecta, versión incorrecta, descarga interrumpida, inicio automático sin duplicados, bloqueo sin Internet, recuperación/reenvío sin autenticar y bloqueo de órdenes durante una actualización obligatoria. No se enviaron correos reales ni se crearon usuarios de prueba en producción.

No se construyó ni publicó una distribución nueva. Los ZIP anteriores de `build/v8-cloud-draft` no se consideran actualizados con estos cambios.

## Pasos pendientes para activar el servicio

1. Probar la entrega SMTP ya configurada y el enlace de confirmación/recuperación con una dirección de prueba autorizada por su titular.
2. Construir la nueva versión pública completa, verificarla en Windows y firmar el ZIP con la clave privada del publicador (que nunca se distribuye).
3. Publicar el ZIP y `update.json` juntos en el release oficial; verificar desde un cliente temporal la descarga e instalación.
4. Entregar una vez la nueva distribución a quienes tengan versiones sin el actualizador. Desde esa base, las versiones posteriores aplican la política obligatoria.

Documentación oficial: [SMTP en Supabase](https://supabase.com/docs/guides/auth/auth-smtp), [Gmail con Supabase](https://supabase.com/docs/guides/troubleshooting/using-google-smtp-with-supabase-custom-smtp-ZZzU4Y), [contraseñas de aplicación de Google](https://support.google.com/accounts/answer/185833?hl=es).
