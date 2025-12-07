"""
Script para ejecutar el servidor Django con SSL/HTTPS
Requiere django-extensions: pip install django-extensions
"""
import os
import sys
import django
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.core.management import execute_from_command_line

if __name__ == '__main__':
    cert_file = os.environ.get('SSL_CERT_FILE', BASE_DIR / 'certs' / 'localhost.pem')
    key_file = os.environ.get('SSL_KEY_FILE', BASE_DIR / 'certs' / 'localhost-key.pem')
    port = os.environ.get('SSL_PORT', '8443')
    
    if not Path(cert_file).exists() or not Path(key_file).exists():
        print("Error: Los certificados SSL no se encontraron.")
        print(f"Certificado: {cert_file}")
        print(f"Clave: {key_file}")
        print("\nGenera los certificados usando el script generate_ssl_cert.py")
        sys.exit(1)
    
    execute_from_command_line([
        'manage.py',
        'runserver_plus',
        f'--cert-file={cert_file}',
        f'--key-file={key_file}',
        f'0.0.0.0:{port}'
    ])

