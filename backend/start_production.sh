#!/bin/bash

# Script para iniciar el servidor en producción con SSL
# Uso: ./start_production.sh

set -e

echo "Iniciando servidor en modo producción con SSL..."

# Cargar variables de entorno
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Verificar que las variables necesarias estén configuradas
if [ -z "$SECRET_KEY" ]; then
    echo "Error: SECRET_KEY no está configurado"
    exit 1
fi

# Recopilar archivos estáticos
echo "Recopilando archivos estáticos..."
python manage.py collectstatic --noinput

# Verificar certificados SSL
if [ -n "$SSL_CERT_FILE" ] && [ -n "$SSL_KEY_FILE" ]; then
    if [ ! -f "$SSL_CERT_FILE" ] || [ ! -f "$SSL_KEY_FILE" ]; then
        echo "Error: Los archivos de certificado SSL no se encontraron"
        exit 1
    fi
    echo "Usando certificados SSL: $SSL_CERT_FILE"
fi

# Iniciar Gunicorn
echo "Iniciando Gunicorn..."
gunicorn backend.wsgi:application --config gunicorn_config.py

