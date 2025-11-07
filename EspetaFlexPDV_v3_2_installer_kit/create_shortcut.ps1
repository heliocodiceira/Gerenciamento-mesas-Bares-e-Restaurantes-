
param(
  [string]$ExePath = ".\dist\EspetaFlexPDV.exe",
  [string]$ShortcutName = "EspetaFlex PDV"
)
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcut = Join-Path $desktop "$ShortcutName.lnk"
$wsh = New-Object -ComObject WScript.Shell
$sc = $wsh.CreateShortcut($shortcut)
$sc.TargetPath = (Resolve-Path $ExePath)
$sc.IconLocation = (Join-Path (Split-Path $ExePath) "icon.ico")
if (-not (Test-Path $sc.IconLocation)) { $sc.IconLocation = $ExePath }
$sc.WorkingDirectory = (Split-Path $ExePath)
$sc.Save()
Write-Host "Atalho criado em: $shortcut"
