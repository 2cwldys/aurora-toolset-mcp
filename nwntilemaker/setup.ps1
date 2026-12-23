<#
.SYNOPSIS
  Checks and sets up the NWN tile maker on a Windows PC. Safe to run repeatedly.

.DESCRIPTION
  Run setup.cmd, or this script directly. It reports on everything tileforge needs, installs
  the npm packages, creates .env from .env.example if it's missing, and runs the tests.
  It never overwrites .env, never prints your API key and never changes your hak folder.

.PARAMETER Install
  Use winget to install Node.js if it's missing.

.PARAMETER Build
  Also build every tileset, verify them and run the regression check. Takes a few minutes.

#>
param(
  [switch]$Install,
  [switch]$Build
)

$ErrorActionPreference = 'Continue'
$Root = $PSScriptRoot
Set-Location $Root
$script:Failed = 0
$script:Warned = 0

function Pass($text) { Write-Host "  [ok]   $text" -ForegroundColor Green }
function Warn($text) { Write-Host "  [warn] $text" -ForegroundColor Yellow; $script:Warned++ }
function Fail($text) { Write-Host "  [FAIL] $text" -ForegroundColor Red; $script:Failed++ }
function Section($text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }

function Find-Tool($name) {
  $tool = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($tool) { return $tool.Source }
  return $null
}

function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Install-WithWinget($id) {
  if (-not (Find-Tool 'winget')) { return $false }
  Write-Host "  Installing $id with winget..."
  & winget install --id $id --exact --silent --accept-package-agreements --accept-source-agreements
  Refresh-Path
  return ($LASTEXITCODE -eq 0)
}

function Read-EnvValue($name) {
  $file = Join-Path $Root '.env'
  if (-not (Test-Path $file)) { return $null }
  foreach ($line in Get-Content $file) {
    if ($line -match "^\s*$name\s*=\s*(.*?)\s*$") { return $Matches[1].Trim('"') }
  }
  return $null
}

Write-Host "NWN tile maker, by Gryphoth" -ForegroundColor White

# --- Node --------------------------------------------------------------------------------------
Section 'Node.js'
if (-not (Find-Tool 'node') -and $Install) { [void](Install-WithWinget 'OpenJS.NodeJS.LTS') }
if (Find-Tool 'node') {
  $nodeVersion = (& node --version)
  $major = [int]($nodeVersion -replace '^v(\d+).*', '$1')
  if ($major -ge 22) { Pass "Node $nodeVersion" } else { Fail "Node $nodeVersion is too old. Version 22 or later is needed." }
} else {
  Fail 'Node.js not found. Install it from nodejs.org, or rerun with -Install.'
}

# --- npm packages -------------------------------------------------------------------------------
Section 'npm packages'
if (Find-Tool 'npm.cmd') {
  & npm.cmd ci --no-audit --no-fund --loglevel=error
  if ($LASTEXITCODE -eq 0) { Pass 'Packages installed' } else { Fail 'npm ci failed. See the messages above.' }
} else {
  Fail 'npm not found. It comes with Node.js.'
}

# --- .env ---------------------------------------------------------------------------------------
Section 'Settings (.env)'
if (-not (Test-Path (Join-Path $Root '.env'))) {
  Copy-Item (Join-Path $Root '.env.example') (Join-Path $Root '.env')
  Pass 'Created .env from .env.example'
} else {
  Pass '.env already exists, left as it is'
}
if (Read-EnvValue 'ANTHROPIC_API_KEY') {
  Pass 'API key is set (the AI commands will work)'
} else {
  Warn 'No API key in .env. Only the ai, auto and review commands need one.'
}

# --- Blender ------------------------------------------------------------------------------------
Section 'Blender'
$blender = $null
if (Find-Tool 'node') { $blender = & node --env-file-if-exists=.env -e "import('./tools/lib/project.js').then((p) => console.log(p.blenderPath()), () => {}).catch(() => {})" }
if ($blender) {
  $blenderLine = & $blender --version 2>$null | Select-String -Pattern '^Blender (\d+\.\d+)' | Select-Object -First 1
  if (-not $blenderLine) {
    Warn "Found $blender but could not read its version."
  } elseif ([version]$blenderLine.Matches[0].Groups[1].Value -ge [version]'4.2') {
    Pass "$($blenderLine.Line.Trim()) at $blender"
  } else {
    Fail "$($blenderLine.Line.Trim()) is too old. Version 4.2 or later is needed."
  }
} else {
  Fail 'Blender not found. Install it from blender.org, or set BLENDER_PATH in .env.'
}

# --- Neverwinter Nights -------------------------------------------------------------------------
Section 'Neverwinter Nights'
$hak = Read-EnvValue 'NWN_HAK_DIR'
if (-not $hak) { $hak = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Neverwinter Nights\hak' }
if (Test-Path $hak) { Pass "Hak folder: $hak" } else { Warn "Hak folder not found: $hak. Set NWN_HAK_DIR in .env before using export." }

# --- Checks -------------------------------------------------------------------------------------
if ($script:Failed -eq 0) {
  if ($Build) {
    Section 'Building every tileset'
    & node tools/tileforge.js build --all --jobs 2
    if ($LASTEXITCODE -ne 0) { Fail 'Build failed.' }
    & node tools/tileforge.js verify --all
    if ($LASTEXITCODE -ne 0) { Fail 'Verify failed.' }
    & node tools/regress.js
    if ($LASTEXITCODE -eq 0) { Pass 'zsd01 still matches the hak proven in Aurora' } else { Fail 'Regression check failed.' }
  }

  Section 'Tests'
  & node --test --test-reporter=dot 'tools/test/*.test.js'
  if ($LASTEXITCODE -eq 0) { Pass 'All tests pass' } else { Fail 'Tests failed. Run: node --test tools/test/*.test.js' }
}

# --- Summary ------------------------------------------------------------------------------------
Section 'Summary'
if ($script:Failed -gt 0) {
  Write-Host "  $($script:Failed) problem(s) to fix, $($script:Warned) warning(s). Fix the [FAIL] lines and run this again." -ForegroundColor Red
} else {
  Write-Host "  Ready, with $($script:Warned) warning(s)." -ForegroundColor Green
  Write-Host '  Next: ask your agent for a tileset, or run: node tools/tileforge.js list'
}
exit $script:Failed
