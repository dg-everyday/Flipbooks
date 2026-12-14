#Requires -Version 7.3
<#
.SYNOPSIS
    Commit everything on dailygrace.faith.v2 and push it live through main.

.DESCRIPTION
      1. stages every change (new, changed and deleted files; .gitignore still applies),
      2. shows the files and commits them with your message,
      3. pushes dailygrace.faith.v2,
      4. merges it into main (--no-ff) and pushes main, which deploys,
      5. returns to dailygrace.faith.v2.
    It runs only from dailygrace.faith.v2 and stops at the first git error.
    With nothing to commit it still pushes and merges what is already committed.

.PARAMETER Message
    The commit message. Also accepted as -m, or as the first argument.

.PARAMETER DryRun
    Show what would be committed, and the steps, without changing anything.

.EXAMPLE
    pwsh tools\commit-n-push.ps1 -m "Add the January verses"

.EXAMPLE
    pwsh tools\commit-n-push.ps1 "Add the January verses"

.EXAMPLE
    pwsh tools\commit-n-push.ps1 -m "Try it first" -DryRun
#>
param(
    [Parameter(Mandatory, Position = 0, HelpMessage = 'Commit message')]
    [Alias('m')]
    [string]$Message,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true   # any failing git command stops the script

$Branch = 'dailygrace.faith.v2'
$Main = 'main'

Set-Location (Split-Path $PSScriptRoot -Parent)

if ([string]::IsNullOrWhiteSpace($Message)) {
    Write-Host 'ERROR: the commit message is empty.' -ForegroundColor Red
    exit 1
}

$current = (git rev-parse --abbrev-ref HEAD).Trim()
if ($current -ne $Branch) {
    Write-Host "ERROR: you are on '$current'. Switch to $Branch first (git checkout $Branch)." -ForegroundColor Red
    exit 1
}

# ---- 1. Show and commit everything -----------------------------------------

$changes = @(git status --porcelain)
if ($changes.Count -eq 0) {
    Write-Host 'Nothing new to commit; pushing and merging what is already committed.' -ForegroundColor Yellow
}
else {
    Write-Host "Files to commit ($($changes.Count)):" -ForegroundColor Cyan
    $changes | ForEach-Object { Write-Host "  $_" }
}

if ($DryRun) {
    Write-Host ''
    Write-Host 'Dry run, nothing changed. Without -DryRun this would:' -ForegroundColor Yellow
    if ($changes.Count -gt 0) {
        Write-Host "  git add -A; git commit -m `"$Message`""
    }
    Write-Host "  git push origin $Branch"
    Write-Host "  git checkout $Main; git pull --ff-only; git merge --no-ff $Branch; git push origin $Main"
    Write-Host "  git checkout $Branch"
    exit 0
}

if ($changes.Count -gt 0) {
    git add -A
    # Never publish a secret: stop if a staged file looks like a token, key or password file.
    $secret = '(^|/)(\.env(\..*)?|.*token.*|.*secret.*|.*password.*|credentials.*|.*\.(pem|key|pfx|p12))$'
    $risky = @(git diff --cached --name-only | Where-Object { $_ -match $secret })
    if ($risky.Count -gt 0) {
        git reset --quiet
        Write-Host 'ERROR: these files look like secrets, so nothing was committed:' -ForegroundColor Red
        $risky | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
        Write-Host 'Add them to .gitignore (or rename them if they are not secret) and run again.' -ForegroundColor Red
        exit 1
    }
    git commit -m $Message
}
git push origin $Branch

# ---- 2. Merge into main and push (this starts the deploy) -------------------

try {
    git checkout $Main
    git pull --ff-only origin $Main
    git merge --no-ff $Branch -m "Merge $Branch into $Main"
    git push origin $Main
}
finally {
    # ---- 3. Always return to the working branch ------------------------------
    git checkout $Branch
}

Write-Host ''
Write-Host 'Done. The site updates about 10 minutes after the deploy finishes: https://dailygrace.faith/' -ForegroundColor Green
