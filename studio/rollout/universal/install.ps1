# AI Momentum Studio — optional global install for Claude Code and Codex (Windows PowerShell).
# Copies the skills in .\skills into ~\.claude\skills and ~\.codex\skills so they work in every project.
# Safe to re-run: replaces only folders named studio-*. Touches nothing else.
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Src = Join-Path $Here "skills"
if (-not (Test-Path $Src)) { Write-Host "No skills\ folder next to this script. Unzip AI_Momentum_Studio.zip fully first."; exit 1 }

foreach ($Target in @((Join-Path $env:USERPROFILE ".claude\skills"), (Join-Path $env:USERPROFILE ".codex\skills"))) {
  New-Item -ItemType Directory -Force -Path $Target | Out-Null
  $n = 0
  Get-ChildItem -Path $Src -Directory -Filter "studio-*" | ForEach-Object {
    $Dest = Join-Path $Target $_.Name
    if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
    Copy-Item -Recurse -Path $_.FullName -Destination $Dest
    $n++
  }
  Write-Host "Installed $n AI Momentum Studio skills into $Target"
}
Write-Host ""
Write-Host "Done. Open Claude Code or Codex in this folder and say: I'm new to AI Momentum Studio - set me up."
Write-Host "Your Studio File stays in this folder: $(Join-Path $Here 'STUDIO_FILE.md')"
