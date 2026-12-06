#ifndef FreezeRoot
  #error Pass /DFreezeRoot with the PyInstaller dist\BioHub path
#endif
#ifndef ReleaseRoot
  #error Pass /DReleaseRoot with the output directory
#endif
#ifndef BioHubVersion
  #error Pass /DBioHubVersion with the release version
#endif

[Setup]
AppId=BioHub.HCMUS.Desktop
AppName=BioHub
AppVersion={#BioHubVersion}
AppPublisher=BioHub project
DefaultDirName={localappdata}\Programs\BioHub
DefaultGroupName=BioHub
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UninstallDisplayIcon={app}\BioHub.exe
CloseApplications=yes
RestartApplications=no
WizardStyle=modern
OutputDir={#ReleaseRoot}
OutputBaseFilename=BioHub-Setup-{#BioHubVersion}-Windows-x64
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "{#FreezeRoot}\BioHub.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#FreezeRoot}\_internal\*"; DestDir: "{app}\_internal"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\BioHub"; Filename: "{app}\BioHub.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\BioHub.exe"; Description: "Launch BioHub"; Flags: nowait postinstall skipifsilent
