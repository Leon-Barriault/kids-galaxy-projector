; Native Kids Galaxy Houston installer.
; Program files: C:\Program Files\Kids Galaxy\Houston\
; Room data: %ProgramData%\KidsGalaxy\

#define MyAppName "Kids Galaxy Houston"
#define MyAppVersion "1.7.0"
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
; Windows 10 1903 is the first with the .NET that the small windows need.
MinVersion=10.0.18362
OutputDir=output
OutputBaseFilename=KidsGalaxyServer-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\host\kids-galaxy.ico
SetupIconFile=kids-galaxy.ico
; The files of the old version are gone at that moment. A second run repairs, half a one does not.
AllowCancelDuringInstall=no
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
english.ForgetPin=Forget the manager PIN
french.ForgetPin=Oublier le NIP de gestion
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
english.CouldNotStop=The old Kids Galaxy Houston could not be stopped, so nothing was changed. Restart this computer, then run setup again.
french.CouldNotStop=L'ancien Kids Galaxy Houston n'a pas pu être arrêté, donc rien n'a changé. Redémarrez cet ordinateur, puis relancez l'installation.
english.SetupFailed=Kids Galaxy Houston setup failed. See ProgramData\KidsGalaxy\logs\install.log.
french.SetupFailed=L'installation de Kids Galaxy Houston a échoué. Consultez ProgramData\KidsGalaxy\logs\install.log.
english.KeepOldRoom=This computer still has a Kids Galaxy room from before: its planets, settings and tablets.%n%nDo you want to keep it? Choose No to start with an empty room.
french.KeepOldRoom=Cet ordinateur a encore une salle Kids Galaxy d'avant : ses planètes, ses réglages et ses tablettes.%n%nVoulez-vous la garder? Choisissez Non pour commencer avec une salle vide.
english.EraseOldRoomSure=Every planet, setting and linked tablet of the old room will be erased. This cannot be undone, and each tablet has to be linked again.%n%nErase the old room?
french.EraseOldRoomSure=Toutes les planètes, tous les réglages et toutes les tablettes associées de l'ancienne salle seront effacés. C'est définitif, et chaque tablette devra être associée de nouveau.%n%nEffacer l'ancienne salle?
english.EraseRoomToo=Do you also want to erase the room: its planets, settings and linked tablets?%n%nThis cannot be undone. Choose No to keep the room for a later installation.
french.EraseRoomToo=Voulez-vous aussi effacer la salle : ses planètes, ses réglages et ses tablettes associées?%n%nC'est définitif. Choisissez Non pour garder la salle pour une prochaine installation.
english.CouldNotErase=The room could not be erased completely. Restart this computer, then delete the folder ProgramData\KidsGalaxy.
french.CouldNotErase=La salle n'a pas pu être effacée au complet. Redémarrez cet ordinateur, puis supprimez le dossier ProgramData\KidsGalaxy.

[Files]
; Setup stops the old Houston with its own script: an older one may not know every window.
Source: "stage\scripts\kids-galaxy-houston-common.ps1"; Flags: dontcopy
Source: "stage\scripts\kids-galaxy-houston-stop.ps1"; Flags: dontcopy
Source: "stage\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; Room data is in ProgramData. Only an adult who says so erases it, see [Code]. These folders hold only the program:
; without this, an upgrade mixes the libraries of two versions, and an uninstall leaves files.
[InstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\houston"
Type: filesandordirs; Name: "{app}\nginx"
Type: filesandordirs; Name: "{app}\openssl"
Type: filesandordirs; Name: "{app}\scripts"
Type: filesandordirs; Name: "{app}\host"
Type: filesandordirs; Name: "{app}\apps"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\houston"
Type: filesandordirs; Name: "{app}\nginx"
Type: filesandordirs; Name: "{app}\openssl"
Type: filesandordirs; Name: "{app}\service"
Type: filesandordirs; Name: "{app}\scripts"
Type: filesandordirs; Name: "{app}\host"
Type: filesandordirs; Name: "{app}\apps"
Type: dirifempty; Name: "{app}"
Type: dirifempty; Name: "{autopf}\Kids Galaxy"

[Icons]
Name: "{group}\{cm:OpenSetup}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-open-setup.ps1"""; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:LinkTablet}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-enroll.ps1"""; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:OpenWall}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-open-wall.ps1"""; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:OpenManager}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-open-manager.ps1"""; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:ForgetPin}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-forget-pin.ps1"" -Show"; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:StartHouston}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-start.ps1"" -Show"; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:StopHouston}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-stop.ps1"" -Show"; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{group}\{cm:ServiceStatus}"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-status.ps1"" -Show"; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"
Name: "{commonstartup}\Kids Galaxy Houston"; Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-STA -File ""{app}\scripts\kids-galaxy-houston-tray.ps1"""; WorkingDir: "{app}"; IconFilename: "{app}\host\kids-galaxy.ico"

[Run]
Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-File ""{app}\scripts\kids-galaxy-houston-open-setup.ps1"""; Description: "{cm:LaunchSetup}"; Flags: postinstall nowait skipifsilent
Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-STA -File ""{app}\scripts\kids-galaxy-houston-tray.ps1"""; Description: "{cm:StartTray}"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\host\KidsGalaxyHidden.exe"; Parameters: "-Wait -NonInteractive -File ""{app}\scripts\kids-galaxy-houston-uninstall.ps1"" -ProgramRoot ""{app}"""; Flags: runhidden waituntilterminated; RunOnceId: "RemoveHoustonServices"

[Code]
var
  PostInstallFailed: Boolean;
  EraseRoomToo: Boolean;

{ The planets, the settings, the cards of the tablets, and what the setup window remembers. }
function EraseRoom: Boolean;
begin
  DelTree(ExpandConstant('{localappdata}\KidsGalaxySetup'), True, True, True);
  DelTree(ExpandConstant('{commonappdata}\KidsGalaxy'), True, True, True);
  Result := not DirExists(ExpandConstant('{commonappdata}\KidsGalaxy'));
end;

{ An update keeps the room without a question. A room that an uninstall left behind is asked about. }
function OldRoomIsUnwanted: Boolean;
begin
  Result := False;
  if WizardSilent or FileExists(ExpandConstant('{app}\scripts\kids-galaxy-houston-install.ps1')) then
    Exit;
  if not FileExists(ExpandConstant('{commonappdata}\KidsGalaxy\certs\ca.crt')) then
    Exit;
  if MsgBox(ExpandConstant('{cm:KeepOldRoom}'), mbConfirmation, MB_YESNO) = IDNO then
    Result := MsgBox(ExpandConstant('{cm:EraseOldRoomSure}'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  ExtractTemporaryFile('kids-galaxy-houston-common.ps1');
  ExtractTemporaryFile('kids-galaxy-houston-stop.ps1');
  if not Exec('powershell.exe', '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\kids-galaxy-houston-stop.ps1') + '" -CloseWindows', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) or (ResultCode <> 0) then
    Result := ExpandConstant('{cm:CouldNotStop}')
  else if OldRoomIsUnwanted then
    if not EraseRoom then
      Result := ExpandConstant('{cm:CouldNotErase}');
end;

{ The services have let go of the room only after the uninstall. A silent one erases it
  with /ERASEROOM=yes, and never without. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    if UninstallSilent then
      EraseRoomToo := ExpandConstant('{param:ERASEROOM|no}') = 'yes'
    else
      EraseRoomToo := MsgBox(ExpandConstant('{cm:EraseRoomToo}'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
  end;
  if (CurUninstallStep = usPostUninstall) and EraseRoomToo then
    if not EraseRoom and not UninstallSilent then
      MsgBox(ExpandConstant('{cm:CouldNotErase}'), mbError, MB_OK);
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

{ The setup script writes one sentence about what went wrong, in the language of this setup. }
function WhatWentWrong: String;
var
  Lines: TArrayOfString;
  I: Integer;
begin
  Result := '';
  if LoadStringsFromFile(ExpandConstant('{commonappdata}\KidsGalaxy\logs\setup-problem.txt'), Lines) then
    for I := 0 to GetArrayLength(Lines) - 1 do
      Result := Result + Lines[I] + #13#10;
  if Result <> '' then
    Result := Result + #13#10;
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
      FailPostInstall(WhatWentWrong + ExpandConstant('{cm:SetupFailed}'));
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
