; Native Kids Galaxy Houston installer.
; Program files: C:\Program Files\Kids Galaxy\Houston\
; Room data: %ProgramData%\KidsGalaxy\

#define MyAppName "Kids Galaxy Houston"
#define MyAppVersion "0.3.4"
#define MyAppPublisher "Kids Galaxy"
#define MyAppExeName "KidsGalaxyServer-Setup.exe"

[Setup]
AppId={{6C2E9A14-7B31-4D8F-9E20-1A5C8B47D3E2}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Kids Galaxy\Houston
DefaultGroupName=Kids Galaxy
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=KidsGalaxyServer-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
CloseApplications=no
UsePreviousAppDir=yes
DirExistsWarning=no
LanguageDetectionMethod=uilanguage
ShowLanguageDialog=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[CustomMessages]
english.OpenSetup=Open the setup wizard
french.OpenSetup=Ouvrir l'assistant d'installation
english.LinkTablet=Link a tablet
french.LinkTablet=Jumeler une tablette
english.OpenWall=Open the projector wall
french.OpenWall=Ouvrir le mur du projecteur
english.OpenManager=Open the manager page
french.OpenManager=Ouvrir la page de gestion
english.StartHouston=Start Houston
french.StartHouston=Démarrer Houston
english.StopHouston=Stop Houston
french.StopHouston=Arrêter Houston
english.ServiceStatus=Service status and logs
french.ServiceStatus=État du service et journaux
english.LaunchSetup=Open the setup wizard now
french.LaunchSetup=Ouvrir l'assistant d'installation maintenant
english.StartTray=Start the Houston tray
french.StartTray=Démarrer la barre Houston
english.FinishedHint=Houston is ready. The setup page answers only on this computer.
french.FinishedHint=Houston est prêt. La page d'installation répond seulement sur cet ordinateur.
english.SetupCouldNotStart=Kids Galaxy Houston setup could not start.
french.SetupCouldNotStart=L'installation de Kids Galaxy Houston n'a pas pu démarrer.
english.SetupFailed=Kids Galaxy Houston setup failed. See ProgramData\KidsGalaxy\logs\install.log.
french.SetupFailed=L'installation de Kids Galaxy Houston a échoué. Consultez ProgramData\KidsGalaxy\logs\install.log.

[Files]
Source: "stage\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{cm:OpenSetup}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-open-setup.ps1"""; WorkingDir: "{app}"
Name: "{group}\{cm:LinkTablet}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-enroll.ps1"""; WorkingDir: "{app}"
Name: "{group}\{cm:OpenWall}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-open-wall.ps1"""; WorkingDir: "{app}"
Name: "{group}\{cm:OpenManager}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-open-manager.ps1"""; WorkingDir: "{app}"
Name: "{group}\{cm:StartHouston}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-start.ps1"""; WorkingDir: "{app}"
Name: "{group}\{cm:StopHouston}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-stop.ps1"""; WorkingDir: "{app}"
Name: "{group}\{cm:ServiceStatus}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-status.ps1"""; WorkingDir: "{app}"
Name: "{commonstartup}\Kids Galaxy Houston"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-STA -File ""{app}\scripts\kids-galaxy-houston-tray.ps1"""; WorkingDir: "{app}"

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\kids-galaxy-houston-open-setup.ps1"""; Description: "{cm:LaunchSetup}"; Flags: postinstall nowait skipifsilent
Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-STA -File ""{app}\scripts\kids-galaxy-houston-tray.ps1"""; Description: "{cm:StartTray}"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-Wait -NonInteractive -File ""{app}\scripts\kids-galaxy-houston-uninstall.ps1"" -ProgramRoot ""{app}"""; Flags: runhidden waituntilterminated; RunOnceId: "RemoveHoustonServices"

[Code]
var
  PostInstallFailed: Boolean;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
  StopScript: String;
  HiddenHost: String;
begin
  Result := '';
  StopScript := ExpandConstant('{autopf}\Kids Galaxy\Houston\scripts\kids-galaxy-houston-stop.ps1');
  HiddenHost := ExpandConstant('{autopf}\Kids Galaxy\Houston\host\KidsGalaxyHidden.exe');
  if FileExists(HiddenHost) and FileExists(StopScript) then
  begin
    Exec(HiddenHost, '-Wait -NonInteractive -File "' + StopScript + '"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end
  else if FileExists(StopScript) then
  begin
    Exec('powershell.exe', '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + StopScript + '"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end
  else
  begin
    Exec('sc.exe', 'stop KidsGalaxyGateway', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    Exec('sc.exe', 'stop KidsGalaxyHouston', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;

procedure SaveKidsGalaxyLanguage;
var
  ConfigDir: String;
  LanguageFile: String;
begin
  ConfigDir := ExpandConstant('{commonappdata}\KidsGalaxy\config');
  ForceDirectories(ConfigDir);
  LanguageFile := ConfigDir + '\ui-language.txt';
  SaveStringToFile(LanguageFile, ActiveLanguage, False);
end;

procedure FailPostInstall(const Msg: String);
begin
  PostInstallFailed := True;
  Log(Msg);
  if not WizardSilent then
    MsgBox(Msg, mbCriticalError, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
  Script: String;
begin
  if CurStep = ssPostInstall then
  begin
    SaveKidsGalaxyLanguage;
    Script := ExpandConstant('-Wait -NonInteractive -File "{app}\scripts\kids-galaxy-houston-install.ps1" -ProgramRoot "{app}"');
    if not Exec(ExpandConstant('{app}\host\KidsGalaxyHidden.exe'), Script, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
    begin
      FailPostInstall(ExpandConstant('{cm:SetupCouldNotStart}'));
      Exit;
    end;
    if ResultCode <> 0 then
      FailPostInstall(ExpandConstant('{cm:SetupFailed}'));
  end;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := PostInstallFailed and (PageID = wpFinished);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if PostInstallFailed and (CurPageID = wpFinished) then
    WizardForm.Close;
end;

function GetCustomSetupExitCode: Integer;
begin
  if PostInstallFailed then
    Result := 1
  else
    Result := 0;
end;

[Messages]
english.FinishedLabel=Kids Galaxy Houston is installed.%n%nOpen http://127.0.0.1:8000/setup on this computer to finish the room. That page answers only here.
french.FinishedLabel=Kids Galaxy Houston est installé.%n%nOuvrez http://127.0.0.1:8000/setup sur cet ordinateur pour terminer la salle. Cette page répond seulement ici.
