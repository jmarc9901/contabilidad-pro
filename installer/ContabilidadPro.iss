; Inno Setup script — Contabilidad Pro (Windows, 1 PC)
; Requiere: Inno Setup 6+ y el .exe generado con PyInstaller en dist\

#define MyAppName "Contabilidad Pro"
#define MyAppVersion "2.1.1"
#define MyAppPublisher "Juan Marcos Bravo Medina (JMarc)"
#define MyAppExeName "Contabilidad Pro.exe"

[Setup]
AppId={{A8C3E1F2-9B4D-4C7A-8E21-CONTAPROCU01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\installer_output
OutputBaseFilename=ContabilidadPro_Setup_{#MyAppVersion}
SetupIconFile=logo.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoVersion=2.1.1.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Contabilidad simple, offline y en español
VersionInfoCopyright=© 2026 Juan Marcos Bravo Medina (JMarc)

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear icono en el escritorio"; GroupDescription: "Iconos adicionales:"

[Files]
; El ejecutable one-file de PyInstaller
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\logo.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README_USUARIO.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\CHANGELOG.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\MANUAL.md"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Manual de usuario"; Filename: "{app}\docs\MANUAL.md"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Iniciar Contabilidad Pro"; Flags: nowait postinstall skipifsilent

[Code]
// Los datos del usuario viven en %LOCALAPPDATA%\ContabilidadPro
// y NO se borran al desinstalar (backup / BD del negocio).
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    MsgBox('La aplicación se desinstaló. Sus datos (base de datos y backups) permanecen en:' + #13#10 +
           ExpandConstant('{%LOCALAPPDATA}\ContabilidadPro') + #13#10 +
           'Bórrelos manualmente si ya no los necesita.', mbInformation, MB_OK);
  end;
end;
