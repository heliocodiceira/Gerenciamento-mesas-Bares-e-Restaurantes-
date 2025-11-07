
#define MyAppName "EspetaFlex PDV"
#define MyAppVersion "3.2"
#define MyAppPublisher "EspetaFlex"
#define MyAppExeName "EspetaFlexPDV.exe"

[Setup]
AppId={{B2F2B0C4-2D9F-4B2E-8E66-0C3EE6E0E3E1}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={pf}\EspetaFlex PDV
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=.
OutputBaseFilename=EspetaFlexPDV_Setup_v3_2
SetupIconFile=icon.ico
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
WizardStyle=modern

[Languages]
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"

[Files]
Source: "..\dist\EspetaFlexPDV.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "placeholder.txt"; DestDir: "{app}\data"; Flags: createallsubdirs
Source: "placeholder.txt"; DestDir: "{app}\exports"; Flags: createallsubdirs
Source: "icon.ico"; DestDir: "{app}"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos:"; Flags: checkedonce

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Iniciar {#MyAppName}"; Flags: nowait postinstall skipifsilent
