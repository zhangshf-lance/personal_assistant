param(
    [Parameter(Mandatory=$true)][string]$SignalDir,
    [Parameter(Mandatory=$true)][string]$Title
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

New-Item -ItemType Directory -Force -Path $SignalDir | Out-Null
$restoreFile = Join-Path $SignalDir 'restore.signal'
$exitFile = Join-Path $SignalDir 'exit.signal'

$notifyIcon = New-Object System.Windows.Forms.NotifyIcon
$notifyIcon.Text = $Title
$notifyIcon.Icon = [System.Drawing.SystemIcons]::Application
$notifyIcon.Visible = $true

$menu = New-Object System.Windows.Forms.ContextMenuStrip
$restoreItem = $menu.Items.Add('Restore')
$exitItem = $menu.Items.Add('Exit')
$notifyIcon.ContextMenuStrip = $menu

$restoreAction = {
    Set-Content -LiteralPath $restoreFile -Value ([DateTime]::Now.ToString('o')) -Encoding UTF8
}
$exitAction = {
    Set-Content -LiteralPath $exitFile -Value ([DateTime]::Now.ToString('o')) -Encoding UTF8
    $notifyIcon.Visible = $false
    [System.Windows.Forms.Application]::Exit()
}

$notifyIcon.add_Click($restoreAction)
$notifyIcon.add_DoubleClick($restoreAction)
$restoreItem.add_Click($restoreAction)
$exitItem.add_Click($exitAction)

[System.Windows.Forms.Application]::Run()

$notifyIcon.Visible = $false
$notifyIcon.Dispose()
