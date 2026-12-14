#Requires -Version 7.3
<#
.SYNOPSIS
    Publish assets/thanks.json: check it, commit it, and push it live through main.

.DESCRIPTION
    After you add supporters to assets/thanks.json by hand, run this script. It
      1. checks the file is valid JSON, with a name and a YYYY-MM-DD date per entry
         and nothing else (never amounts),
      2. shows who the Thank You page will list today (Philippine time),
      3. commits only assets/thanks.json on dailygrace.faith.v2 and pushes it,
      4. merges dailygrace.faith.v2 into main (--no-ff) and pushes main, which deploys,
      5. returns to dailygrace.faith.v2.
    It stops at the first problem, before anything is committed when the file is wrong.

.PARAMETER Message
    Commit message. Default: "Thank our supporters: update thanks.json".

.PARAMETER CheckOnly
    Only check the file and show who would be listed; commit and push nothing.

.EXAMPLE
    pwsh tools\thankyou.ps1

.EXAMPLE
    pwsh tools\thankyou.ps1 -CheckOnly

.EXAMPLE
    pwsh tools\thankyou.ps1 -Message "Thank Maria S. and John D."
#>
param(
    [string]$Message = "Thank our supporters: update thanks.json",
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true   # any failing git command stops the script

$Branch = 'dailygrace.faith.v2'
$Main = 'main'
$File = 'assets/thanks.json'

Set-Location (Split-Path $PSScriptRoot -Parent)

function Stop-WithError([string]$Text) {
    Write-Host "ERROR: $Text" -ForegroundColor Red
    exit 1
}

# ---- 1. Check the file ------------------------------------------------------

try {
    $thanks = Get-Content $File -Raw | ConvertFrom-Json
}
catch {
    Stop-WithError "$File is not valid JSON (look for a missing comma or quote).`n$($_.Exception.Message)"
}

if ($null -eq $thanks.PSObject.Properties['donors']) {
    Stop-WithError "$File has no `"donors`" list."
}
if ($thanks.donors -isnot [array]) {
    Stop-WithError '"donors" must be a list in square brackets: "donors": [ { "name": "...", "date": "YYYY-MM-DD" } ]'
}

# The Philippines has no daylight saving time, so UTC+8 is always Manila time.
$today = [datetime]::UtcNow.AddHours(8).Date
$monthBefore = $today.AddMonths(-1)   # clamps to the shorter month's last day, like thanks.js

$rows = @()
$problems = @()
$index = 0
foreach ($donor in @($thanks.donors)) {
    $index++
    $where = "entry $index"

    $extra = @($donor.PSObject.Properties.Name | Where-Object { $_ -notin @('name', 'date') })
    if ($extra.Count -gt 0) {
        $problems += "${where}: only `"name`" and `"date`" are allowed (found: $($extra -join ', ')). Never add amounts."
    }

    $name = [string]$donor.name
    if ([string]::IsNullOrWhiteSpace($name)) {
        $problems += "${where}: the name is empty."
    }
    else {
        $where = "entry $index ($name)"
    }

    # ConvertFrom-Json may already turn ISO dates into DateTime values.
    $raw = $donor.date
    if ($raw -is [datetime]) {
        $text = $raw.ToString('yyyy-MM-dd')
    }
    else {
        $text = [string]$raw
    }

    $date = [datetime]::MinValue
    $ok = $text -match '^\d{4}-\d{2}-\d{2}$' -and
        [datetime]::TryParseExact($text, 'yyyy-MM-dd', [cultureinfo]::InvariantCulture,
            [System.Globalization.DateTimeStyles]::None, [ref]$date)
    if (-not $ok) {
        $problems += "${where}: the date `"$text`" must be a real date written YYYY-MM-DD."
        continue
    }

    if ($date -gt $today) {
        $status = 'not yet (future date)'
    }
    elseif ($date -gt $monthBefore) {
        # Last day the name still shows: the last day whose month-before is earlier than the gift.
        $last = $date
        while ($date -gt $last.AddDays(1).AddMonths(-1)) {
            $last = $last.AddDays(1)
        }
        $status = "shown through $($last.ToString('yyyy-MM-dd'))"
    }
    else {
        $status = 'expired (over a month ago)'
    }
    $rows += [pscustomobject]@{ Name = $name; Date = $text; Status = $status }
}

if ($problems.Count -gt 0) {
    Write-Host "Fix these in $File, then run the script again:" -ForegroundColor Red
    $problems | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
    exit 1
}

Write-Host "Today in Manila: $($today.ToString('yyyy-MM-dd'))" -ForegroundColor Cyan
if ($rows.Count -eq 0) {
    Write-Host 'The donors list is empty: the Thank You page and its footer link stay hidden.' -ForegroundColor Yellow
}
else {
    $rows | Sort-Object Date -Descending | Format-Table -AutoSize | Out-Host
    $shown = @($rows | Where-Object { $_.Status -like 'shown*' }).Count
    if ($shown -eq 0) {
        Write-Host 'Nobody is inside the one-month window today: the page and its link stay hidden.' -ForegroundColor Yellow
    }
    else {
        Write-Host "$shown name(s) will be listed on the Thank You page." -ForegroundColor Green
    }
}

if ($CheckOnly) {
    exit 0
}

# ---- 2. Commit and push the working branch ---------------------------------

$current = (git rev-parse --abbrev-ref HEAD).Trim()
if ($current -ne $Branch) {
    git checkout $Branch
}

$staged = @(git diff --cached --name-only | Where-Object { $_ -and $_ -ne $File })
if ($staged.Count -gt 0) {
    Stop-WithError "Other files are already staged, so this script will not commit them by accident:`n  $($staged -join "`n  ")`nCommit or unstage them first (git restore --staged <file>)."
}

git add -- $File
# git diff --quiet exits 1 when there are changes; that is an answer, not a failure.
$PSNativeCommandUseErrorActionPreference = $false
git diff --cached --quiet -- $File
$changed = $LASTEXITCODE -ne 0
$PSNativeCommandUseErrorActionPreference = $true
if ($changed) {
    git commit -m $Message -- $File
}
else {
    Write-Host "$File has no new changes; pushing and merging what is already committed." -ForegroundColor Yellow
}
git push origin $Branch

# ---- 3. Merge into main and push (this starts the deploy) -------------------

try {
    git checkout $Main
    git pull --ff-only origin $Main
    git merge --no-ff $Branch -m "Merge $Branch into $Main"
    git push origin $Main
}
finally {
    # ---- 4. Always return to the working branch ------------------------------
    git checkout $Branch
}

Write-Host ''
Write-Host 'Done. The site updates about 10 minutes after the deploy finishes:' -ForegroundColor Green
Write-Host '  https://dailygrace.faith/apps/pages/thank-you.html'
