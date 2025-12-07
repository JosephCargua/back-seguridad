from django.http import JsonResponse
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from ..des.utils import texto_a_bits, bits_a_texto
from ..des.encrypt import des_encrypt
import os
import hashlib
import secrets
import base64
import io
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from PyPDF2 import PdfReader, PdfWriter

class PdfEncryptView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if 'pdf' not in request.FILES:
            return JsonResponse({"error": "No se proporcionó archivo PDF"}, status=400)
        
        file = request.FILES['pdf']
        clave = request.data.get('clave', '12345678')
        
        if len(clave) != 8:
            return JsonResponse({"error": "La clave debe tener exactamente 8 caracteres"}, status=400)
        
        try:
            fs = FileSystemStorage()
            file_path = fs.save(file.name, file)

            input_pdf = os.path.join(fs.location, file_path)
            with open(input_pdf, 'rb') as f:
                pdf_data = f.read()

            pdf_bits = texto_a_bits(pdf_data.decode('latin1', errors='ignore'))
            clave_bits = texto_a_bits(clave)
            encrypted_bits = des_encrypt(pdf_bits, clave_bits)
            encrypted_pdf = bits_a_texto(encrypted_bits).encode('latin1')

            encrypted_file_path = os.path.join(fs.location, f"encrypted_{file.name}")
            with open(encrypted_file_path, 'wb') as f:
                f.write(encrypted_pdf)

            return JsonResponse({
                "message": "Archivo cifrado correctamente",
                "file_path": encrypted_file_path,
                "clave_usada": clave
            })
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)


def generate_file_hash(file_content):
    return hashlib.sha256(file_content).hexdigest()


def generate_signature(file_hash, user_id):
    signature_data = f"{file_hash}_{user_id}_{settings.SECRET_KEY}"
    signature = hashlib.sha256(signature_data.encode()).hexdigest()
    return signature


def verify_file_signature(file_content, stored_hash, stored_signature, user_id):
    current_hash = generate_file_hash(file_content)
    
    if current_hash != stored_hash:
        return False, "El hash del archivo no coincide"
    
    expected_signature = generate_signature(stored_hash, user_id)
    
    if expected_signature != stored_signature:
        return False, "La firma no es válida"
    
    return True, "La firma es válida"


class ProtectDownloadPdfView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No se proporcionó archivo'},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_file = request.FILES['file']
        
        if not uploaded_file.name.lower().endswith('.pdf'):
            return Response(
                {'error': 'El archivo debe ser un PDF'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            file_content = uploaded_file.read()
            uploaded_file.seek(0)
            
            file_hash = generate_file_hash(file_content)
            signature = generate_signature(file_hash, request.user.id)
            
            pdf_password = secrets.token_urlsafe(12)
            
            pdf_reader = PdfReader(io.BytesIO(file_content))
            pdf_writer = PdfWriter()
            
            for page_num in range(len(pdf_reader.pages)):
                pdf_writer.add_page(pdf_reader.pages[page_num])
            
            pdf_writer.encrypt(
                user_password=pdf_password,
                owner_password=pdf_password,
                use_128bit=True
            )
            
            protected_pdf_buffer = io.BytesIO()
            pdf_writer.write(protected_pdf_buffer)
            protected_pdf_buffer.seek(0)
            protected_pdf_content = protected_pdf_buffer.read()
            
            protected_pdf_base64 = base64.b64encode(protected_pdf_content).decode('utf-8')
            
            file_name = uploaded_file.name
            
            return Response({
                'protected_pdf': protected_pdf_base64,
                'pdf_password': pdf_password,
                'file_name': file_name,
                'file_hash': file_hash,
                'signature': signature
            })
            
        except Exception as e:
            return Response(
                {'error': f'Error al proteger el PDF: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
