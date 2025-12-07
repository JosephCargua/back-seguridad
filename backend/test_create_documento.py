"""
Script de prueba para crear un documento directamente desde el backend
Ejecuta: python manage.py shell < test_create_documento.py
O simplemente: python test_create_documento.py (desde el directorio backend)
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from documentos.models import Documento
from django.contrib.auth.models import User

print("=" * 50)
print("TEST CREAR DOCUMENTO")
print("=" * 50)

user = User.objects.first()
if not user:
    print("ERROR: No hay usuarios en la base de datos")
    print("Crea un usuario primero con: python manage.py createsuperuser")
    exit(1)

print(f"Usuario: {user.username}")

try:
    documento = Documento.objects.create(
        titulo="Documento de Prueba",
        contenido="Este es un documento de prueba",
        tipo="OFICIO",
        categoria="NORMAL",
        autor=user,
        es_borrador=True,
        estado="BORRADOR"
    )
    print(f"Documento creado exitosamente!")
    print(f"ID: {documento.id}")
    print(f"Título: {documento.titulo}")
    print(f"Estado: {documento.estado}")
    print(f"Es borrador: {documento.es_borrador}")
    print("=" * 50)
except Exception as e:
    print(f"ERROR al crear documento: {str(e)}")
    import traceback
    traceback.print_exc()

