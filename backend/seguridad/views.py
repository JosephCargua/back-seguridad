# apps/pdf/views.py

from django.http import JsonResponse
from rest_framework.parsers import FileUploadParser
from rest_framework.views import APIView
from des.utils import texto_a_bits, bits_a_texto
from des.encrypt import des_encrypt
import os
from django.core.files.storage import FileSystemStorage

class PdfEncryptView(APIView):
    parser_classes = [FileUploadParser]

    def post(self, request):
        file = request.FILES['pdf']
        fs = FileSystemStorage()
        file_path = fs.save(file.name, file)

        input_pdf = os.path.join(fs.location, file_path)
        with open(input_pdf, 'rb') as f:
            pdf_data = f.read()

        pdf_bits = texto_a_bits(pdf_data.decode('latin1'))
        des_key = b"12345678"
        encrypted_bits = des_encrypt(pdf_bits, des_key)
        encrypted_pdf = bits_a_texto(encrypted_bits).encode('latin1')

        encrypted_file_path = os.path.join(fs.location, f"encrypted_{file.name}")
        with open(encrypted_file_path, 'wb') as f:
            f.write(encrypted_pdf)

        return JsonResponse({"message": "Archivo cifrado", "file_path": encrypted_file_path})
