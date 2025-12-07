"""
Script para generar certificados SSL autofirmados para desarrollo
"""
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CERTS_DIR = BASE_DIR / 'certs'

def generate_certificates():
    """Genera certificados SSL autofirmados para desarrollo"""
    
    CERTS_DIR.mkdir(exist_ok=True)
    
    cert_file = CERTS_DIR / 'localhost.pem'
    key_file = CERTS_DIR / 'localhost-key.pem'
    
    if cert_file.exists() and key_file.exists():
        print("Los certificados SSL ya existen.")
        response = input("¿Deseas regenerarlos? (s/n): ")
        if response.lower() != 's':
            print("Cancelado.")
            return
    
    print("Generando certificados SSL autofirmados...")
    print(f"Directorio: {CERTS_DIR}")
    
    try:
        subprocess.run([
            'openssl', 'req', '-x509', '-newkey', 'rsa:4096',
            '-keyout', str(key_file),
            '-out', str(cert_file),
            '-days', '365',
            '-nodes',
            '-subj', '/C=US/ST=State/L=City/O=Organization/CN=localhost'
        ], check=True)
        
        print(f"\nCertificados generados exitosamente:")
        print(f"  Certificado: {cert_file}")
        print(f"  Clave privada: {key_file}")
        print("\nNota: Estos certificados son autofirmados y solo para desarrollo.")
        print("Para producción, usa certificados de una CA confiable (Let's Encrypt, etc.)")
        
    except subprocess.CalledProcessError as e:
        print(f"Error al generar certificados: {e}")
        print("\nAsegúrate de tener OpenSSL instalado.")
        print("En Windows, puedes instalarlo desde: https://slproweb.com/products/Win32OpenSSL.html")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: OpenSSL no está instalado o no está en el PATH.")
        print("Instala OpenSSL para generar certificados.")
        sys.exit(1)

if __name__ == '__main__':
    generate_certificates()

