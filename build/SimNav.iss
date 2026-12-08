; Instalador do SimNav (Inno Setup 6).
;
; Compile depois de build/build_release.py:
;   iscc /DVersion=0.2.0 build/SimNav.iss
;
; Instala por usuário em %LOCALAPPDATA%\Programs\SimNav, sem exigir admin.
; Os dados do piloto ficam em %LOCALAPPDATA%\SimNav e não são removidos.

#ifndef Version
  #define Version "0.1.0"
#endif

#define AppName "SimNav"
#define AppExe "SimNav.exe"
#define AppSource "release\SimNav"

[Setup]
AppId={{3C6B2A73-6D6B-4A53-9C7B-6E2D7B7D7F61}
AppName={#AppName}
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\SimNav
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=release
OutputBaseFilename=SimNav-{#Version}-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#AppExe}

[Files]
Source: "{#AppSource}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir o {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
