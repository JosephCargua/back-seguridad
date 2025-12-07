"""
Script para ejecutar las migraciones necesarias
Ejecuta este script para crear las tablas faltantes
"""
import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.core.management import execute_from_command_line

def ejecutar_migraciones():
    print("="*60)
    print("  EJECUTANDO MIGRACIONES")
    print("="*60)
    
    print("\n1. Creando migraciones para audit...")
    try:
        execute_from_command_line(['manage.py', 'makemigrations', 'audit'])
        print("   OK - Migraciones de audit creadas")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    print("\n2. Creando migraciones para files...")
    try:
        execute_from_command_line(['manage.py', 'makemigrations', 'files'])
        print("   OK - Migraciones de files creadas")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    print("\n3. Aplicando todas las migraciones...")
    try:
        execute_from_command_line(['manage.py', 'migrate'])
        print("   OK - Migraciones aplicadas")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    print("\n" + "="*60)
    print("  MIGRACIONES COMPLETADAS")
    print("="*60)

if __name__ == '__main__':
    ejecutar_migraciones()

