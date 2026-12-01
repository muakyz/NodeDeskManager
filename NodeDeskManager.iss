; Version is passed by build_release.py from version.txt.
#ifndef AppVersion
  #error AppVersion is required
#endif
[Setup]
AppId={{F7D3F77B-9C88-49DE-9478-BD403B01A7D2}
AppName=NodeDesk Manager
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\NodeDesk Manager
DefaultGroupName=NodeDesk Manager
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=NodeDeskManager-Setup
SetupIconFile=nodedesk.ico
UninstallDisplayIcon={app}\NodeDeskManager.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur"; Flags: unchecked
[Files]
Source: "dist\NodeDeskManager.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\NodeDesk Manager"; Filename: "{app}\NodeDeskManager.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\NodeDesk Manager"; Filename: "{app}\NodeDeskManager.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\NodeDeskManager.exe"; Description: "NodeDesk Manager'ı başlat"; Flags: nowait postinstall skipifsilent
Filename: "{app}\NodeDeskManager.exe"; Flags: nowait skipifnotsilent
