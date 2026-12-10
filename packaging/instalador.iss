[Setup]
AppId={{7B1E4C2A-9D3F-4A6B-8E51-2C0F5A9D7E34}
AppName=Solvex
AppVersion=0.1.0
DefaultDirName={autopf}\Solvex
DefaultGroupName=Solvex
OutputDir=..\dist
OutputBaseFilename=Solvex-Setup

[Files]
Source: "..\dist\Solvex\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\Solvex"; Filename: "{app}\Solvex.exe"
Name: "{autodesktop}\Solvex"; Filename: "{app}\Solvex.exe"
