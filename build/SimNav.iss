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
; O pacote de cartas é um único arquivo já comprimido (WebP). Compressão lzma2
; sobre ele só gastaria tempo sem reduzir o download; ele entra sem compressão.
#define ChartPackRel "app\versions\" + Version + "\_internal\simnav\static\chart_tiles\tiles.pack"

[Setup]
AppId={{3C6B2A73-6D6B-4A53-9C7B-6E2D7B7D7F61}
AppName={#AppName}
AppVersion={#Version}
AppPublisher=SimNav
AppPublisherURL=https://github.com/simnavapp-source/simnav
AppSupportURL=https://github.com/simnavapp-source/simnav/issues
AppUpdatesURL=https://github.com/simnavapp-source/simnav/releases
DefaultDirName={localappdata}\Programs\SimNav
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=no
UsePreviousAppDir=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
; Windows 10 1809+ (x64). O WebView2 e o .NET 4.7.2 já são suportados.
MinVersion=10.0.17763
OutputDir=release
OutputBaseFilename=SimNav-{#Version}-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=SimNav.ico
SetupLogging=yes
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\{#AppExe}

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Files]
Source: "{#AppSource}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "{#ChartPackRel}"
Source: "{#AppSource}\{#ChartPackRel}"; DestDir: "{app}\app\versions\{#Version}\_internal\simnav\static\chart_tiles"; Flags: ignoreversion nocompression
; Extraído só na hora de instalar, se o WebView2 estiver faltando.
Source: "redist\MicrosoftEdgeWebview2Setup.exe"; Flags: dontcopy

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir o {#AppName}"; Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
const
  WebView2ClientGuid = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  WebView2DownloadUrl = 'https://developer.microsoft.com/microsoft-edge/webview2/';

function GetWebView2Version(): String;
var
  Version: String;
begin
  Result := '';
  // Instalação por máquina (x64 e visão 32 bits) e por usuário.
  if RegQueryStringValue(HKLM,
       'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\' + WebView2ClientGuid,
       'pv', Version) and (Version <> '') then
    Result := Version
  else if RegQueryStringValue(HKLM,
       'SOFTWARE\Microsoft\EdgeUpdate\Clients\' + WebView2ClientGuid,
       'pv', Version) and (Version <> '') then
    Result := Version
  else if RegQueryStringValue(HKCU,
       'Software\Microsoft\EdgeUpdate\Clients\' + WebView2ClientGuid,
       'pv', Version) and (Version <> '') then
    Result := Version;
end;

function IsWebView2Installed(): Boolean;
begin
  Result := GetWebView2Version() <> '';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Bootstrapper: String;
  ResultCode: Integer;
begin
  Result := '';
  if IsWebView2Installed() then
    Exit;

  Bootstrapper := ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe');
  ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');

  // O app é instalado por usuário; só o runtime do WebView2 pede elevação.
  // O --silent evita qualquer janela do instalador da Microsoft.
  if not ShellExec('runas', Bootstrapper, '/silent /install', '',
                   SW_HIDE, ewWaitUntilTerminated, ResultCode) then
  begin
    Result :=
      'O SimNav precisa do Microsoft Edge WebView2, que não está instalado.' + #13#10 +
      'Não foi possível iniciar a instalação automática (o UAC foi cancelado?).' + #13#10#13#10 +
      'Instale manualmente em:' + #13#10 + WebView2DownloadUrl + #13#10 +
      'Depois execute o instalador do SimNav novamente.';
    Exit;
  end;

  if ResultCode <> 0 then
  begin
    Result :=
      'A instalação do Microsoft Edge WebView2 terminou com código ' +
      IntToStr(ResultCode) + '.' + #13#10#13#10 +
      'Instale manualmente em:' + #13#10 + WebView2DownloadUrl + #13#10 +
      'Depois execute o instalador do SimNav novamente.';
    Exit;
  end;

  if not IsWebView2Installed() then
  begin
    Result :=
      'O WebView2 foi instalado, mas o Windows ainda não o reconheceu.' + #13#10 +
      'Reinicie o computador e execute o instalador do SimNav novamente.';
  end;
end;

