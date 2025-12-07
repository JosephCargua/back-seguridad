"""
Script de pruebas automatizadas para el backend
Ejecuta: python test_backend.py
"""

import requests
import json
import sys

BASE_URL = "http://localhost:8000"
token = None

def print_response(response, title):
    """Imprime la respuesta de forma formateada"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response:\n{json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except:
        print(f"Response: {response.text}")
    print()

def test_endpoint(method, url, title, headers=None, data=None, files=None):
    """Función genérica para probar endpoints"""
    try:
        if method.upper() == 'GET':
            response = requests.get(url, headers=headers)
        elif method.upper() == 'POST':
            if files:
                response = requests.post(url, headers=headers, files=files, data=data)
            else:
                response = requests.post(url, headers=headers, json=data)
        elif method.upper() == 'PUT':
            response = requests.put(url, headers=headers, json=data)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            print(f"Método {method} no soportado")
            return None
        
        print_response(response, title)
        return response
    except requests.exceptions.ConnectionError:
        print(f"\nERROR: No se pudo conectar a {BASE_URL}")
        print("   Asegúrate de que el servidor Django esté corriendo.")
        return None
    except Exception as e:
        print(f"\nERROR en {title}: {str(e)}")
        return None

def obtener_token_manual():
    """Solicita el token manualmente al usuario"""
    global token
    print("\n" + "="*60)
    print("  CONFIGURACIÓN DE TOKEN")
    print("="*60)
    print("\nPara obtener un token JWT:")
    print("1. Haz login en: http://localhost:8000/auth/login/")
    print("2. O crea un token desde el admin de Django")
    print("3. O usa el siguiente comando en Django shell:")
    print("   from rest_framework_simplejwt.tokens import RefreshToken")
    print("   from django.contrib.auth.models import User")
    print("   user = User.objects.first()")
    print("   refresh = RefreshToken.for_user(user)")
    print("   print(refresh.access_token)")
    print("\nPega tu token aquí (o presiona Enter para saltar):")
    token_input = input("Token: ").strip()
    if token_input:
        token = token_input
        print("Token configurado correctamente\n")
    else:
        print("ADVERTENCIA: Continuando sin token (algunas pruebas fallarán)\n")

def main():
    global token
    
    print("\n" + "="*60)
    print("  SCRIPT DE PRUEBAS - BACKEND PROYECTO")
    print("="*60)
    
    # Verificar que el servidor esté corriendo
    try:
        response = requests.get(f"{BASE_URL}/admin/", timeout=2)
        print("Servidor Django está corriendo\n")
    except:
        print("ERROR: El servidor Django no está corriendo")
        print("   Ejecuta: python manage.py runserver")
        sys.exit(1)
    
    # Obtener token
    obtener_token_manual()
    
    if not token:
        print("ADVERTENCIA: Sin token, solo se probarán endpoints públicos\n")
    
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    
    print("\n" + "="*60)
    print("  INICIANDO PRUEBAS")
    print("="*60)
    
    # 1. Prueba de autenticación (si hay token)
    if token:
        test_endpoint(
            'GET',
            f"{BASE_URL}/auth/protected/",
            "PRUEBA: Endpoint Protegido",
            headers=headers
        )
    
    # 2. Crear usuario (requiere admin)
    if token:
        user_data = {
            "username": "test_user_" + str(hash(str))[-6:],
            "email": f"test_{hash(str)}[-6:]@ejemplo.com",
            "password": "testpass123",
            "first_name": "Test",
            "last_name": "User"
        }
        user_response = test_endpoint(
            'POST',
            f"{BASE_URL}/api/usuarios/usuarios/",
            "PRUEBA: Crear Usuario",
            headers=headers,
            data=user_data
        )
        user_id = None
        if user_response and user_response.status_code in [201, 200]:
            try:
                user_id = user_response.json().get('id')
            except:
                pass
    
    # 3. Listar destinatarios
    if token:
        test_endpoint(
            'GET',
            f"{BASE_URL}/api/usuarios/usuarios/destinatarios/",
            "PRUEBA: Listar Destinatarios",
            headers=headers
        )
    
    # 4. Crear documento
    if token:
        doc_data = {
            "titulo": "Documento de Prueba Automatizada",
            "contenido": "Este es un documento creado por el script de pruebas",
            "tipo": "OFICIO",
            "categoria": "NORMAL"
        }
        doc_response = test_endpoint(
            'POST',
            f"{BASE_URL}/api/documentos/documentos/",
            "PRUEBA: Crear Documento",
            headers=headers,
            data=doc_data
        )
        doc_id = None
        if doc_response and doc_response.status_code in [201, 200]:
            try:
                doc_id = doc_response.json().get('id')
            except:
                pass
        
        # 5. Generar QR
        if doc_id:
            test_endpoint(
                'POST',
                f"{BASE_URL}/api/documentos/documentos/{doc_id}/generar_qr/",
                "PRUEBA: Generar QR",
                headers=headers
            )
        
        # 6. Guardar borrador
        if doc_id:
            borrador_data = {
                "titulo": "Documento Actualizado",
                "contenido": "Contenido actualizado del borrador"
            }
            test_endpoint(
                'POST',
                f"{BASE_URL}/api/documentos/documentos/{doc_id}/guardar_borrador/",
                "PRUEBA: Guardar Borrador",
                headers=headers,
                data=borrador_data
            )
        
        # 7. Listar borradores
        test_endpoint(
            'GET',
            f"{BASE_URL}/api/documentos/documentos/borradores/",
            "PRUEBA: Listar Borradores",
            headers=headers
        )
        
        # 8. Listar enviados
        test_endpoint(
            'GET',
            f"{BASE_URL}/api/documentos/documentos/enviados/",
            "PRUEBA: Listar Documentos Enviados",
            headers=headers
        )
        
        # 9. Listar recibidos
        test_endpoint(
            'GET',
            f"{BASE_URL}/api/documentos/documentos/recibidos/",
            "PRUEBA: Listar Documentos Recibidos",
            headers=headers
        )
        
        # 10. Listar no enviados
        test_endpoint(
            'GET',
            f"{BASE_URL}/api/documentos/documentos/no_enviados/",
            "PRUEBA: Listar Documentos No Enviados",
            headers=headers
        )
        
        # 11. Obtener documento específico
        if doc_id:
            test_endpoint(
                'GET',
                f"{BASE_URL}/api/documentos/documentos/{doc_id}/",
                "PRUEBA: Obtener Documento",
                headers=headers
            )
    
    # 12. Prueba de cifrado PDF (si hay token y archivo)
    if token:
        print("\n" + "="*60)
        print("  NOTA: Prueba de Cifrado PDF")
        print("="*60)
        print("Para probar el cifrado de PDF, usa:")
        print(f"  curl -X POST {BASE_URL}/pdf/encrypt-pdf/ \\")
        print("    -H \"Authorization: Bearer <token>\" \\")
        print("    -F \"pdf=@archivo.pdf\" \\")
        print("    -F \"clave=miClave8\"")
        print()
    
    print("\n" + "="*60)
    print("  PRUEBAS COMPLETADAS")
    print("="*60)
    print("\nRevisa los resultados arriba para verificar el funcionamiento")
    print("Consulta GUIA_PRUEBAS.md para más detalles sobre cada endpoint\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nPruebas interrumpidas por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nERROR INESPERADO: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
