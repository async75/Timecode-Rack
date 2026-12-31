#ifndef Payload
#define Payload "dist\Timecode-Rack"
#endif
[Setup]
AppId=async75.TimecodeRack
AppName=Timecode Rack
AppVersion=0.2.0
AppPublisher=async75
AppPublisherURL=https://github.com/async75/Timecode-Rack
AppSupportURL=https://github.com/async75/Timecode-Rack/issues
DefaultDirName={localappdata}\Programs\Timecode Rack
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableWelcomePage=no
WizardStyle=modern
SetupIconFile=Timecode-Rack.ico
UninstallDisplayIcon={app}\Timecode-Rack.exe
OutputBaseFilename=Timecode-Rack-0.2.0-Setup-x64
VersionInfoVersion=0.2.0.0
Compression=lzma2/normal
SolidCompression=yes
CloseApplications=no
[Languages]
Name: "zh"; MessagesFile: "compiler:Default.isl,ChineseSimplified.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "notices\*"; DestDir: "{app}\notices"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\Timecode Rack"; Filename: "{app}\Timecode-Rack.exe"; AppUserModelID: "async75.TimecodeRack"
Name: "{userdesktop}\Timecode Rack"; Filename: "{app}\Timecode-Rack.exe"; Tasks: desktopicon; AppUserModelID: "async75.TimecodeRack"
[Run]
Filename: "{app}\Timecode-Rack.exe"; Description: "{cm:LaunchProgram,Timecode Rack}"; Flags: postinstall nowait skipifsilent
