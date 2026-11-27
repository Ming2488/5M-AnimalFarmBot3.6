$ErrorActionPreference = 'Stop'
$repoZip = 'https://github.com/Ming2488/5M-AnimalFarmBot3.6/archive/refs/heads/main.zip'
$base = Join-Path $env:LOCALAPPDATA 'AnimalFarmBot3.6'
$download = Join-Path $base 'repo.zip'
$extract = Join-Path $base 'extract'

Write-Host '==============================' -ForegroundColor Cyan
Write-Host ' FIVE M ANIMAL FARM BOT 3.6' -ForegroundColor Cyan
Write-Host '==============================' -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path $base | Out-Null
if (Test-Path $extract) { Remove-Item $extract -Recurse -Force }
New-Item -ItemType Directory -Force -Path $extract | Out-Null

Write-Host 'Downloading bot from GitHub...'
Invoke-WebRequest -Uri $repoZip -OutFile $download
Expand-Archive -Path $download -DestinationPath $extract -Force

$main = Get-ChildItem -Path $extract -Recurse -File -Filter 'animal_farm.py' | Select-Object -First 1
if (-not $main) { throw 'animal_farm.py was not found in the downloaded repository.' }
$sourceDir = $main.Directory.FullName

# Copy the complete repository folder contents, including images and digits, to the local bot folder.
$installDir = Join-Path $base 'bot'
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Copy-Item -Path (Join-Path $sourceDir '*') -Destination $installDir -Recurse -Force

$mainInstalled = Join-Path $installDir 'animal_farm.py'
$requirements = Join-Path $installDir 'requirements.txt'
if (Test-Path $requirements) {
    Write-Host 'Installing required Python packages...'
    py -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) { throw 'Package installation failed.' }
}

Write-Host 'Starting bot...'
Set-Location $installDir
py $mainInstalled
if ($LASTEXITCODE -ne 0) { Write-Host 'Bot exited with an error.' -ForegroundColor Yellow }
