# Instalador de VICTOR.IA 8 React Preview

El instalador Inno Setup incluye una distribución pública limpia. Instala por
usuario en `%LOCALAPPDATA%\Programs\VICTOR.IA`, registra la desinstalación en
Windows y crea accesos directos que ejecutan `VICTOR.IA.exe`.

Ese lanzador gráfico C# inicia `victor-desktop.exe` con el directorio de trabajo
correcto y la ruta al WebView2 incluido. No ejecuta BAT, comandos arbitrarios ni
solicita permisos de administrador. El motor conserva su Python incluido.
En Windows 10, el instalador concede a los contenedores de aplicaciones lectura
y ejecución únicamente sobre el runtime WebView2 distribuido, como el portátil.

`.env` y `data/config.json` se instalan solo si no existen y no se desinstalan.
Las cuentas, perfiles, chats y archivos creados por el usuario no pertenecen a la
lista de archivos del instalador y permanecen tras una reinstalación o
desinstalación. No se borra recursivamente la carpeta de la aplicación.
No se fuerza el cierre de procesos con posibles cambios sin guardar.

## Compilar

Instala Inno Setup desde su página oficial y prepara el portátil público limpio.
La preview debe mantener las actualizaciones automáticas desactivadas.

```powershell
.venv\Scripts\python.exe -B tools\build_installer.py --payload releases\v8-react-preview-20261018\VICTOR.IA --iscc RUTA\ISCC.exe
```

El resultado y su SHA256 se escriben en `releases/`. No incluyen credenciales ni
datos del perfil de desarrollo. Los fuentes del instalador están en
`tools/installer/`.

## Comprobar

```powershell
.venv\Scripts\python.exe -B -m unittest tests.test_installer_launcher
.venv\Scripts\python.exe -B tools\installer\verify_installer.py releases\VICTOR.IA-Setup-8.0.0-React-Preview-x64.exe
```

La segunda comprobación instala, reinstala y desinstala en una carpeta nueva bajo
`build/`, con datos ficticios y sin accesos directos. Se niega a ejecutarse si ya
hay una instalación registrada de VICTOR para el usuario de Windows.
Comprueba los runtimes y que la configuración y los documentos ficticios se
conserven. El resultado queda en `build/installer-verification.json`.

Estas comprobaciones no sustituyen una prueba de hardware real con Windows 10,
4 GB de RAM o integraciones externas. El instalador no tiene firma comercial;
el SHA256 comprueba integridad, pero no equivale a una firma de editor.

Validación realizada el 18 de octubre de 2026: las tres pruebas del lanzador
pasaron. La instalación, comprobación de Python/Whisper/agentes, reinstalación y
desinstalación reales en la carpeta de prueba finalizaron correctamente y
conservaron los cuatro archivos ficticios de configuración, entorno, historial
y documento. La compilación final solo actualiza el README incluido respecto al
paquete utilizado en ese ciclo de instalación.
