# Script PowerShell para iniciar el servidor en producción con SSL
# Uso: .\start_production.ps1

Write-Host "Iniciando servidor en modo producción con SSL..." -ForegroundColor Green

# Cargar variables de entorno desde archivo .env si existe
if (Test-Path .env) {
    Get-Content .env | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }
}

# Verificar SECRET_KEY
if (-not $env:SECRET_KEY) {
    Write-Host "Error: SECRET_KEY no está configurado" -ForegroundColor Red
    exit 1
}

# Recopilar archivos estáticos
Write-Host "Recopilando archivos estáticos..." -ForegroundColor Yellow
python manage.py collectstatic --noinput

# Verificar certificados SSL
if ($env:SSL_CERT_FILE -and $env:SSL_KEY_FILE) {
    if (-not (Test-Path $env:SSL_CERT_FILE) -or -not (Test-Path $env:SSL_KEY_FILE)) {
        Write-Host "Error: Los archivos de certificado SSL no se encontraron" -ForegroundColor Red
        exit 1
    }
    Write-Host "Usando certificados SSL: $($env:SSL_CERT_FILE)" -ForegroundColor Green
}

# Iniciar Gunicorn
Write-Host "Iniciando Gunicorn..." -ForegroundColor Green
gunicorn backend.wsgi:application --config gunicorn_config.py

