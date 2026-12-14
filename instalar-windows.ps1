# Instalador de Biombo para Windows.
# Uso: clic derecho > "Ejecutar con PowerShell" (o: powershell -ExecutionPolicy Bypass -File instalar-windows.ps1)
# Necesita el archivo biombo-*.whl en la misma carpeta que este script.

$ErrorActionPreference = "Stop"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$entorno = Join-Path $env:USERPROFILE "biombo-env"

Write-Host "1/4 Python" -ForegroundColor Cyan
$py = Get-Command py -ErrorAction SilentlyContinue
$version = $null
if ($py) {
    foreach ($v in "3.13", "3.12", "3.11") {
        py "-$v" -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $version = $v; break }
    }
}
if (-not $version) {
    Write-Host "  No hay Python. Instalando Python 3.12 (winget)..."
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + $env:Path
}

Write-Host "2/4 Entorno de Biombo en $entorno" -ForegroundColor Cyan
if (-not $version) { $version = "3.12" }  # recien instalado por winget
if (-not (Test-Path $entorno)) { py "-$version" -m venv $entorno }
$rueda = Get-ChildItem -Path $aqui -Filter "biombo-*.whl" | Select-Object -First 1
if (-not $rueda) { throw "No encuentro biombo-*.whl junto a este script." }
& "$entorno\Scripts\python.exe" -m pip install --quiet --upgrade $rueda.FullName

Write-Host "3/4 Carpeta a proteger" -ForegroundColor Cyan
Add-Type -AssemblyName System.Windows.Forms
$dlg = New-Object System.Windows.Forms.FolderBrowserDialog
$dlg.Description = "Elige la carpeta donde trabajas con Claude Code (la de tus Excel de clientes)"
if ($dlg.ShowDialog() -ne "OK") { throw "No elegiste carpeta." }
$carpeta = $dlg.SelectedPath

Write-Host "4/4 Dando de alta a $carpeta" -ForegroundColor Cyan
$env:PYTHONUTF8 = "1"
& "$entorno\Scripts\biombo.exe" alta $carpeta

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Host "`nFalta Claude Code. Instalalo con:" -ForegroundColor Yellow
    Write-Host "  irm https://claude.ai/install.ps1 | iex"
}
Write-Host "`nListo. Para trabajar: $entorno\Scripts\biombo.exe abrir `"$carpeta`"" -ForegroundColor Green
Read-Host "Enter para cerrar"
