; Installer Grizzly Player (Inno Setup 6)
; Construire:  ISCC.exe /DAppDir=<folderul dist\GrizzlyPlayer> installer.iss

#ifndef AppDir
  #define AppDir "dist\GrizzlyPlayer"
#endif
#ifndef AppVer
  #define AppVer "1.2"
#endif

[Setup]
AppId={{4C37A7D1-0552-4B43-9158-D7507CF7D798}
AppName=Grizzly Player
AppVersion={#AppVer}
AppPublisher=urs-maro
AppPublisherURL=https://github.com/urs-maro/grizzly-player
DefaultDirName={autopf}\Grizzly Player
DefaultGroupName=Grizzly Player
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=GrizzlyPlayer-Setup-{#AppVer}
SetupIconFile=player.ico
UninstallDisplayIcon={app}\GrizzlyPlayer.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#AppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Grizzly Player"; Filename: "{app}\GrizzlyPlayer.exe"
Name: "{autodesktop}\Grizzly Player"; Filename: "{app}\GrizzlyPlayer.exe"; Tasks: desktopicon

[Registry]
; apare in "Deschide cu" pentru fisiere video, audio si subtitrari (fara sa schimbe programul implicit)
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Grizzly Player"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\shell\open\command"; ValueType: string; ValueData: """{app}\GrizzlyPlayer.exe"" ""%1"""
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\DefaultIcon"; ValueType: string; ValueData: "{app}\GrizzlyPlayer.exe,0"
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mkv"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mkv\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mp4"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mp4\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".avi"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.avi\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mov"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mov\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".wmv"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.wmv\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".flv"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.flv\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".webm"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.webm\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".m4v"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.m4v\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mpg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mpg\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mpeg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mpeg\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".ts"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.ts\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".m2ts"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.m2ts\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mts"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mts\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".vob"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.vob\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".3gp"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.3gp\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".ogv"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.ogv\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".rmvb"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.rmvb\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".divx"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.divx\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".mp3"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.mp3\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".flac"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.flac\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".wav"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.wav\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".aac"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.aac\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".m4a"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.m4a\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".ogg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.ogg\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".opus"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.opus\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\GrizzlyPlayer.exe\SupportedTypes"; ValueType: string; ValueName: ".wma"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\.wma\OpenWithList\GrizzlyPlayer.exe"; Flags: uninsdeletekey

[Run]
Filename: "{app}\GrizzlyPlayer.exe"; Description: "{cm:LaunchProgram,Grizzly Player}"; Flags: nowait postinstall skipifsilent
