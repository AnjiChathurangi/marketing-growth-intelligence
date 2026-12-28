# Local n8n, without Docker or global Node.js changes.
# Run from PowerShell: .\workflows\n8n\start_n8n.ps1
$ErrorActionPreference = "Stop"
$localTools = Join-Path $env:LOCALAPPDATA "IMCloudTools"
$nodeVersion = $null
if (Get-Command node.exe -ErrorAction SilentlyContinue) {
    $nodeVersion = [version] ((& node.exe --version).Trim().TrimStart("v"))
}
$supported = ($null -ne $nodeVersion -and $nodeVersion -ge [version]"20.19.0" -and $nodeVersion.Major -le 24)

if (-not $supported) {
    Write-Host "Using a portable supported Node.js 24 release."
    New-Item -ItemType Directory -Path $localTools -Force | Out-Null
    $release = Invoke-RestMethod -Uri "https://nodejs.org/dist/index.json" |
        Where-Object { $_.version -like "v24.*" -and $_.files -contains "win-x64-zip" } |
        Select-Object -First 1
    if (-not $release) { throw "No supported Windows x64 Node.js 24 release was found." }
    $archiveName = "node-$($release.version)-win-x64.zip"
    $baseUrl = "https://nodejs.org/dist/$($release.version)"
    $archive = Join-Path $localTools $archiveName
    $nodeFolder = Join-Path $localTools "node-$($release.version)-win-x64"
    if (-not (Test-Path (Join-Path $nodeFolder "node.exe"))) {
        Invoke-WebRequest -Uri "$baseUrl/$archiveName" -OutFile $archive
        $checksums = (Invoke-WebRequest -Uri "$baseUrl/SHASUMS256.txt").Content
        $checksumLine = ($checksums -split "\r?\n") |
            Where-Object { $_ -match ("\s+" + [regex]::Escape($archiveName) + "$") } |
            Select-Object -First 1
        if (-not $checksumLine) { throw "Node.js release checksum could not be found." }
        $expected = ($checksumLine -split "\s+")[0]
        $actual = (Get-FileHash -Algorithm SHA256 -Path $archive).Hash
        if ($expected -ine $actual) { throw "Node.js archive checksum failed." }
        Expand-Archive -Path $archive -DestinationPath $localTools -Force
    }
    # Only this PowerShell process and its children use the portable Node.
    $env:Path = "$nodeFolder;$env:Path"
}

Write-Host "Node.js version:"
& node.exe --version
$env:N8N_LISTEN_ADDRESS = "127.0.0.1"
$env:N8N_HOST = "localhost"
$env:N8N_PORT = "5678"
$env:GENERIC_TIMEZONE = "Asia/Colombo"
$env:N8N_USER_FOLDER = Join-Path $localTools "n8n-local"
$env:N8N_DIAGNOSTICS_ENABLED = "false"
New-Item -ItemType Directory -Path $env:N8N_USER_FOLDER -Force | Out-Null
Write-Host "Starting n8n locally at http://localhost:5678"
Write-Host "The first run downloads n8n from npm. Keep this terminal open."
& npx.cmd --yes n8n
if ($LASTEXITCODE -ne 0) { throw "n8n exited with code $LASTEXITCODE." }
