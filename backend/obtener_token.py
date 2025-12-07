"""
Script para obtener un token JWT fácilmente
Ejecuta: python obtener_token.py
"""

import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken

def obtener_token():
    print("\n" + "="*60)
    print("  GENERADOR DE TOKEN JWT")
    print("="*60)
    
    # Listar usuarios disponibles
    usuarios = User.objects.all()
    if not usuarios.exists():
        print("\nERROR: No hay usuarios en la base de datos.")
        print("   Crea un usuario primero con:")
        print("   python manage.py createsuperuser")
        return
    
    print("\nUsuarios disponibles:")
    for i, user in enumerate(usuarios, 1):
        print(f"  {i}. {user.username} ({user.email})")
    
    print("\nSelecciona un usuario (número) o presiona Enter para usar el primero:")
    seleccion = input("> ").strip()
    
    if seleccion.isdigit():
        try:
            usuario = usuarios[int(seleccion) - 1]
        except IndexError:
            print("ERROR: Selección inválida, usando el primer usuario")
            usuario = usuarios.first()
    else:
        usuario = usuarios.first()
    
    # Generar token
    refresh = RefreshToken.for_user(usuario)
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)
    
    print(f"\nToken generado para: {usuario.username}")
    print("\n" + "="*60)
    print("  TOKEN DE ACCESO (Access Token)")
    print("="*60)
    print(access_token)
    print("\n" + "="*60)
    print("  TOKEN DE REFRESH (Refresh Token)")
    print("="*60)
    print(refresh_token)
    print("\n" + "="*60)
    print("  USO EN REQUESTS")
    print("="*60)
    print(f"Header: Authorization: Bearer {access_token[:50]}...")
    print("\nEjemplo con curl:")
    print(f'curl -H "Authorization: Bearer {access_token}" \\')
    print('     http://localhost:8000/api/documentos/documentos/')
    print("\nEjemplo con Python:")
    print(f'headers = {{"Authorization": "Bearer {access_token}"}}')
    print("\nIMPORTANTE: Guarda este token de forma segura")
    print("   Los tokens expiran después de un tiempo determinado\n")

if __name__ == "__main__":
    obtener_token()
