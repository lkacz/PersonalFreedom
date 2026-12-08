; Inno Setup Script for Personal Liberty - AI-Powered Focus Blocker
; Requires Inno Setup 6.3 or later: https://jrsoftware.org/isinfo.php

#define MyAppName "Personal Liberty"
#define MyAppVersion "6.0.45"
#define MyAppPublisher "Personal Liberty"
#define MyAppURL "https://github.com/lkacz/PersonalLiberty"
#define MyAppExeName "PersonalLiberty.exe"
#ifndef MyAppExeSource
  #define MyAppExeSource "dist\PersonalLiberty.exe"
#endif
#if GetFileVersion(MyAppExeSource) != (MyAppVersion + ".0")
  #error The executable is missing or has the wrong version. Build the matching release first
#endif

[Setup]
; NOTE: The value of AppId uniquely identifies this application
AppId={{8F3A2B1C-4D5E-6F7A-8B9C-0D1E2F3A4B5C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
VersionInfoVersion={#MyAppVersion}.0
VersionInfoProductVersion={#MyAppVersion}.0
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=LICENSE.txt
InfoBeforeFile=INSTALLER_INFO.txt
OutputDir=installer_output
OutputBaseFilename=PersonalLiberty_Setup_v{#MyAppVersion}
SetupIconFile=icons\app.ico
ArchitecturesAllowed=x64compatible
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
UninstallDisplayIcon={app}\app.ico
; Let the running app finish its session and save before replacing files.
AppMutex=PersonalLiberty_SingleInstance_Mutex
CloseApplications=yes
CloseApplicationsFilter=PersonalLiberty.exe
RestartApplications=no
; Suppress warning about admin install using per-user areas (expected: we create per-user desktop shortcuts)
UsedUserAreasWarning=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
; Autostart applies when Full Mode is selected
Name: "autostart"; Description: "Start with Windows as Administrator (recommended for Full Mode)"; GroupDescription: "Startup Options:"; Flags: unchecked

[Files]
; Main executable with AI bundled (includes tray functionality)
Source: "{#MyAppExeSource}"; DestDir: "{app}"; Flags: ignoreversion
; Icons (both .ico and .png for compatibility)
Source: "icons\app.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "icons\tray_ready.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "icons\tray_ready.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "icons\tray_blocking.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "icons\tray_blocking.ico"; DestDir: "{app}"; Flags: ignoreversion
; Documentation
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "QUICK_START.md"; DestDir: "{app}"; Flags: ignoreversion
; Helper scripts
Source: "run_as_admin.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "setup_autostart.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "setup_no_uac.bat"; DestDir: "{app}"; Flags: ignoreversion
; Cleanup script for uninstall
Source: "cleanup_hosts.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start with working shortcuts even if optional scheduled task registration fails.
Name: "{group}\{#MyAppName}"; Filename: "{code:GetLaunchTarget}"; Parameters: "{code:GetLaunchParameters}"; IconFilename: "{app}\app.ico"; WorkingDir: "{app}"; Comment: "Focus & Productivity Tool"
Name: "{group}\Quick Start Guide"; Filename: "{app}\QUICK_START.md"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{code:GetLaunchTarget}"; Parameters: "{code:GetLaunchParameters}"; IconFilename: "{app}\app.ico"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{code:GetLaunchTarget}"; Parameters: "{code:GetLaunchParameters}"; IconFilename: "{app}\app.ico"; WorkingDir: "{app}"; Tasks: quicklaunchicon

[Run]
Filename: "{code:GetLaunchTarget}"; Parameters: "{code:GetLaunchParameters}"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent runasoriginaluser shellexec

[Registry]
; Note: We use Task Scheduler instead of registry for admin autostart
; Registry entry removed - it doesn't support admin elevation

[UninstallRun]
; Older releases appended these RunOnceIds to the uninstall log. Retire the
; old taskkill and cleanup commands on in-place upgrades; cleanup is checked in [Code].
Filename: "{cmd}"; Parameters: "/D /C exit 0"; Flags: runhidden; RunOnceId: "KillMain"
Filename: "{cmd}"; Parameters: "/D /C exit 0"; Flags: runhidden; RunOnceId: "CleanupHosts"
Filename: "{sys}\schtasks.exe"; Parameters: "/delete /tn PersonalLibertyAutostart /f"; Flags: runhidden; RunOnceId: "RemoveTask"
Filename: "{sys}\schtasks.exe"; Parameters: "/delete /tn PersonalLibertyLauncher /f"; Flags: runhidden; RunOnceId: "RemoveNoUACTask"

[UninstallDelete]
; Remove startup shortcut if created manually via setup_autostart.bat
Type: files; Name: "{userappdata}\Microsoft\Windows\Start Menu\Programs\Startup\PersonalLiberty.lnk"
; Remove Quick Launch shortcut
Type: files; Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\Personal Liberty.lnk"
; Remove No-UAC desktop shortcut if created via setup_no_uac.bat
Type: files; Name: "{userdesktop}\Personal Liberty (No UAC).lnk"
; Remove log and temporary files (always cleaned - not user data)
Type: files; Name: "{app}\app.log"
Type: files; Name: "{app}\.session_state.json"
Type: files; Name: "{app}\installer_defaults.json"

[Code]
// ============================================================================
// Enforcement Mode Selection Variables
// ============================================================================
var
  EnforcementModePage: TWizardPage;
  FullModeRadio: TRadioButton;
  LightModeRadio: TRadioButton;
  FullModeDesc: TNewStaticText;
  LightModeDesc: TNewStaticText;
  ModeInfoLabel: TNewStaticText;
  SelectedEnforcementMode: String;
  RemoveProfileData: Boolean;

// ============================================================================
// Create the Enforcement Mode Selection Page
// ============================================================================
procedure CreateEnforcementModePage();
var
  TopPos: Integer;
begin
  EnforcementModePage := CreateCustomPage(
    wpSelectTasks,
    'Choose Blocking Mode',
    'Select how Personal Liberty should enforce focus sessions.'
  );

  TopPos := 8;

  // Introduction text
  ModeInfoLabel := TNewStaticText.Create(EnforcementModePage);
  ModeInfoLabel.Parent := EnforcementModePage.Surface;
  ModeInfoLabel.Left := 0;
  ModeInfoLabel.Top := TopPos;
  ModeInfoLabel.Width := EnforcementModePage.SurfaceWidth;
  ModeInfoLabel.Height := 40;
  ModeInfoLabel.WordWrap := True;
  ModeInfoLabel.Caption := 'This choice affects how effectively sites are blocked. You can change this later in Settings.';
  TopPos := TopPos + 50;

  // Full Mode radio button
  FullModeRadio := TRadioButton.Create(EnforcementModePage);
  FullModeRadio.Parent := EnforcementModePage.Surface;
  FullModeRadio.Left := 0;
  FullModeRadio.Top := TopPos;
  FullModeRadio.Width := EnforcementModePage.SurfaceWidth;
  FullModeRadio.Height := 20;
  FullModeRadio.Caption := 'Full Mode (Recommended)';
  FullModeRadio.Font.Style := [fsBold];
  FullModeRadio.Checked := True;
  SelectedEnforcementMode := 'full';
  TopPos := TopPos + 24;

  // Full Mode description
  FullModeDesc := TNewStaticText.Create(EnforcementModePage);
  FullModeDesc.Parent := EnforcementModePage.Surface;
  FullModeDesc.Left := 24;
  FullModeDesc.Top := TopPos;
  FullModeDesc.Width := EnforcementModePage.SurfaceWidth - 24;
  FullModeDesc.Height := 60;
  FullModeDesc.WordWrap := True;
  FullModeDesc.Caption := 
    '* Blocks listed hostnames through the Windows hosts file' + #13#10 +
    '* Requires running the app as Administrator' + #13#10 +
    '* Best for serious focus sessions and building discipline' + #13#10 +
    '* Modifies the Windows hosts file (cleaned up on uninstall)';
  TopPos := TopPos + 75;

  // Light Mode radio button
  LightModeRadio := TRadioButton.Create(EnforcementModePage);
  LightModeRadio.Parent := EnforcementModePage.Surface;
  LightModeRadio.Left := 0;
  LightModeRadio.Top := TopPos;
  LightModeRadio.Width := EnforcementModePage.SurfaceWidth;
  LightModeRadio.Height := 20;
  LightModeRadio.Caption := 'Light Mode (No Admin Required)';
  LightModeRadio.Font.Style := [fsBold];
  TopPos := TopPos + 24;

  // Light Mode description
  LightModeDesc := TNewStaticText.Create(EnforcementModePage);
  LightModeDesc.Parent := EnforcementModePage.Surface;
  LightModeDesc.Left := 24;
  LightModeDesc.Top := TopPos;
  LightModeDesc.Width := EnforcementModePage.SurfaceWidth - 24;
  LightModeDesc.Height := 60;
  LightModeDesc.WordWrap := True;
  LightModeDesc.Caption := 
    '* Shows reminder notifications when visiting blocked sites' + #13#10 +
    '* No administrator privileges needed' + #13#10 +
    '* Good for building awareness and habits' + #13#10 +
    '* Does NOT modify any system files - completely portable';
end;

// ============================================================================
// Update selected mode when radio buttons change
// ============================================================================
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  
  if CurPageID = EnforcementModePage.ID then
  begin
    if LightModeRadio.Checked then
      SelectedEnforcementMode := 'light'
    else
      SelectedEnforcementMode := 'full';
  end;
end;

// New profiles read this choice alongside the executable. Existing profiles and
// legacy data waiting for migration are owned by the application.
procedure SaveInstallerDefaults();
begin
  if not SaveStringToFile(ExpandConstant('{app}\installer_defaults.json'),
    '{"enforcement_mode":"' + SelectedEnforcementMode + '"}' + #13#10, False) then
    RaiseException('Could not save the selected blocking mode.');
end;

procedure InitializeWizard();
begin
  // Create the enforcement mode selection page
  CreateEnforcementModePage();
end;

function GetLaunchTarget(Param: String): String;
begin
  if SelectedEnforcementMode = 'full' then
    Result := ExpandConstant('{app}\run_as_admin.bat')
  else
    Result := ExpandConstant('{app}\{#MyAppExeName}');
end;

function GetLaunchParameters(Param: String): String;
begin
  if SelectedEnforcementMode = 'full' then
    Result := ''
  else
    Result := '--show';
end;

function QuotePowerShellString(Value: String): String;
begin
  StringChangeEx(Value, '''', '''''', True);
  Result := '''' + Value + '''';
end;

function RegisterAppTask(TaskName, Arguments: String; AtLogon: Boolean): Boolean;
var
  PSCommand: String;
  ResultCode: Integer;
begin
  PSCommand := '-NoProfile -NonInteractive -Command "' +
    '$ErrorActionPreference = ''Stop''; ' +
    '$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name; ' +
    '$action = New-ScheduledTaskAction -Execute ' + QuotePowerShellString(ExpandConstant('{app}\{#MyAppExeName}')) +
    ' -Argument ' + QuotePowerShellString(Arguments) + '; ' +
    '$principal = New-ScheduledTaskPrincipal -UserId $user -RunLevel Highest -LogonType Interactive; ' +
    '$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries ' +
    '-StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero); ';
  if AtLogon then
    PSCommand := PSCommand + '$trigger = New-ScheduledTaskTrigger -AtLogon -User $user; ';
  PSCommand := PSCommand + 'Register-ScheduledTask -TaskName ' + QuotePowerShellString(TaskName) +
    ' -Description ''Personal Liberty installer'' -Action $action -Principal $principal -Settings $settings';
  if AtLogon then
    PSCommand := PSCommand + ' -Trigger $trigger';
  PSCommand := PSCommand + ' -Force | Out-Null"';

  Result := Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    PSCommand, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
  if not Result then
    Log(Format('Could not register %s (result %d).', [TaskName, ResultCode]));
end;

procedure RemoveInstallerAutostart();
var
  PSCommand: String;
  ResultCode: Integer;
begin
  // The optional batch helper also uses this task name. Older installers
  // left the description and working directory empty and set StartWhenAvailable.
  PSCommand := '-NoProfile -NonInteractive -Command "' +
    '$ErrorActionPreference = ''Stop''; ' +
    '$exe = ' + QuotePowerShellString(ExpandConstant('{app}\{#MyAppExeName}')) + '; ' +
    '$task = Get-ScheduledTask -TaskPath ''\'' | Where-Object TaskName -eq PersonalLibertyAutostart; ' +
    'if (-not $task -or $task.Actions.Count -ne 1 -or $task.Triggers.Count -ne 1) { exit 0 }; ' +
    '$action = $task.Actions[0]; ' +
    'if ($task.Triggers[0].CimClass.CimClassName -ne ''MSFT_TaskLogonTrigger'' -or ' +
    '([string]$action.Execute).Trim([char]34) -ine $exe -or $action.Arguments -ne ''--minimized'') { exit 0 }; ' +
    '$legacy = -not $task.Description -and -not $action.WorkingDirectory -and $task.Settings.StartWhenAvailable; ' +
    'if ($task.Description -eq ''Personal Liberty installer'' -or $legacy) { ' +
    'Unregister-ScheduledTask -InputObject $task -Confirm:$false }"';
  if not (Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    PSCommand, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0)) then
    SuppressibleMsgBox('Could not verify or remove the previous Windows autostart task. ' +
      'Check PersonalLibertyAutostart in Task Scheduler.', mbError, MB_OK, IDOK);
end;

procedure UseRegisteredLauncher(ShortcutPath: String);
begin
  if not FileExists(ShortcutPath) then
    Exit;
  try
    CreateShellLink(ShortcutPath, 'Open Personal Liberty', ExpandConstant('{sys}\schtasks.exe'),
      '/run /tn PersonalLibertyLauncher', ExpandConstant('{app}'), ExpandConstant('{app}\app.ico'), 0, SW_SHOWMINNOACTIVE);
  except
    Log('Could not update shortcut: ' + GetExceptionMessage());
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep <> ssPostInstall then
    Exit;
  SaveInstallerDefaults();

  if (SelectedEnforcementMode = 'full') and WizardIsTaskSelected('autostart') then
  begin
    RegisterAppTask('PersonalLibertyAutostart', '--minimized', True);
    if RegisterAppTask('PersonalLibertyLauncher', '--show', False) then
    begin
      UseRegisteredLauncher(ExpandConstant('{group}\{#MyAppName}.lnk'));
      UseRegisteredLauncher(ExpandConstant('{autodesktop}\{#MyAppName}.lnk'));
      UseRegisteredLauncher(ExpandConstant('{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}.lnk'));
    end;
  end
  else
    RemoveInstallerAutostart();
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  CleanupScript, Params, DataDir: String;
  ResultCode: Integer;
begin
  DataDir := ExpandConstant('{userappdata}\PersonalLiberty');
  if CurUninstallStep = usUninstall then
  begin
    // Inno has confirmed uninstall and checked AppMutex. Abort before files
    // are removed if cleanup cannot verify that the managed blocks are gone.
    CleanupScript := ExpandConstant('{app}\cleanup_hosts.ps1');
    Params := '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' +
      CleanupScript + '" -Silent -Uninstall';
    if not FileExists(CleanupScript) then
      RaiseException('Uninstall stopped because the Personal Liberty cleanup script is missing. Repair the installation and retry.');
    if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      Params, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      RaiseException(SysErrorMessage(ResultCode));
    if ResultCode <> 0 then
      RaiseException('Uninstall stopped. Close Personal Liberty and resolve the hosts cleanup error before retrying.');

    if not UninstallSilent then
      RemoveProfileData := MsgBox('Keep your Personal Liberty settings, statistics and goals?' + #13#10#13#10 +
        'Choosing No deletes all profiles in ' + DataDir +
        ' and legacy profile files in ' + ExpandConstant('{app}') + '.',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON1) = IDNO;
  end
  else if (CurUninstallStep = usPostUninstall) and RemoveProfileData then
  begin
    DeleteFile(ExpandConstant('{app}\config.json'));
    DeleteFile(ExpandConstant('{app}\stats.json'));
    DeleteFile(ExpandConstant('{app}\goals.json'));
    DeleteFile(ExpandConstant('{app}\bypass_attempts.json'));
    if DirExists(DataDir) and not DelTree(DataDir, True, True, True) then
      RaiseException('Could not remove all profile files in ' + DataDir);
  end;
end;
