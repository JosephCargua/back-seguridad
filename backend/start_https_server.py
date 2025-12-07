"""
Script para iniciar el servidor Django con HTTPS
Usa certificados SSL configurados o genera unos nuevos
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CERTS_DIR = BASE_DIR / 'certs'

def check_certificates():
    """Verifica si los certificados SSL existen"""
    cert_file = os.environ.get('SSL_CERT_FILE', CERTS_DIR / 'localhost.pem')
    key_file = os.environ.get('SSL_KEY_FILE', CERTS_DIR / 'localhost-key.pem')
    
    cert_file = Path(cert_file)
    key_file = Path(key_file)
    
    if not cert_file.exists() or not key_file.exists():
        print("Certificados SSL no encontrados.")
        print("Generando certificados...")
        
        sys.path.insert(0, str(BASE_DIR))
        from generate_ssl_cert import generate_certificates
        generate_certificates()
        
        cert_file = CERTS_DIR / 'localhost.pem'
        key_file = CERTS_DIR / 'localhost-key.pem'
    
    return cert_file, key_file

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    os.environ.setdefault('USE_SSL', 'True')
    
    cert_file, key_file = check_certificates()
    
    port = os.environ.get('SSL_PORT', '8443')
    
    try:
        import django
        from django.core.management import execute_from_command_line
        
        django.setup()
        
        from django.core.management import call_command
        
        call_command(
            'runserver_plus',
            f'--cert-file={cert_file}',
            f'--key-file={key_file}',
            f'0.0.0.0:{port}'
        )
    except ImportError:
        print("Error: django-extensions no está instalado.")
        print("Instálalo con: pip install django-extensions werkzeug")
        sys.exit(1)
    except Exception as e:
        print(f"Error al iniciar el servidor: {e}")
        sys.exit(1)

