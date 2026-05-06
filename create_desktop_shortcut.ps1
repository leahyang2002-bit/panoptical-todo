$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$desktopPath = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktopPath "Panoptical To-Do Widget.lnk"
$targetPath = Join-Path $projectRoot "launch_todo_widget.bat"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $targetPath
$shortcut.WorkingDirectory = $projectRoot
$shortcut.IconLocation = (Join-Path $projectRoot ".venv\Scripts\pythonw.exe") + ",0"
$shortcut.Description = "Launch the Panoptical To-Do desktop widget"
$shortcut.Save()

Write-Host "Shortcut created at: $shortcutPath"
