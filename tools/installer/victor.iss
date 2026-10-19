; ISCC /DPayload=... /DLauncher=... /DOutput=... /DIcon=...
#ifndef Payload
  #error Payload must point to a verified clean public distribution
#endif
#ifndef Readme
  #define Readme Payload + "\README.md"
#endif

[Setup]
AppId={{D9CF624F-BC7C-45A0-BE39-938BE2887F68}
AppName=VICTOR.IA
AppVersion=8.0.0
AppVerName=VICTOR.IA 8 React Preview
AppPublisher=VICTOR.IA
AppPublisherURL=https://github.com/NTMatias/VICTOR-IA
AppSupportURL=https://github.com/NTMatias/VICTOR-IA/issues
AppUpdatesURL=https://github.com/NTMatias/VICTOR-IA/releases
DefaultDirName={localappdata}\Programs\VICTOR.IA
DefaultGroupName=VICTOR.IA
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.10240
DisableProgramGroupPage=yes
DisableDirPage=no
UsePreviousAppDir=yes
OutputDir={#Output}
OutputBaseFilename=VICTOR.IA-Setup-8.0.0-React-Preview-x64
SetupIconFile={#Icon}
UninstallDisplayIcon={app}\VICTOR.IA.exe
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
LZMANumBlockThreads=2
LZMADictionarySize=16384
CloseApplications=no
RestartApplications=no
ChangesAssociations=no
VersionInfoVersion=8.0.0.1
VersionInfoDescription=Instalador de VICTOR.IA 8 React Preview

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Excludes: "VICTOR.IA.exe,.env,data\config.json,MANIFEST.json,README.md,ABRIR VICTOR.bat,COMPROBAR VICTOR.bat,iniciar_moderno.bat,LEEME_USB.txt"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Readme}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\VICTOR.IA.exe"; DestDir: "{app}"; DestName: "victor-desktop.exe"; Flags: ignoreversion
Source: "{#Launcher}"; DestDir: "{app}"; DestName: "VICTOR.IA.exe"; Flags: ignoreversion
Source: "{#Payload}\.env"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "{#Payload}\data\config.json"; DestDir: "{app}\data"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\VICTOR.IA"; Filename: "{app}\VICTOR.IA.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\VICTOR.IA"; Filename: "{app}\VICTOR.IA.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{sys}\icacls.exe"; Parameters: """{app}\runtime\webview2"" /grant *S-1-15-2-2:(OI)(CI)(RX) *S-1-15-2-1:(OI)(CI)(RX)"; Flags: runhidden waituntilterminated; Check: NeedsBrowserPermissions
Filename: "{app}\VICTOR.IA.exe"; Description: "Abrir VICTOR.IA"; Flags: nowait postinstall skipifsilent unchecked

[Code]
function NeedsBrowserPermissions: Boolean;
var Version: TWindowsVersion;
begin
  GetWindowsVersionEx(Version);
  Result := Version.Build < 22000;
end;
