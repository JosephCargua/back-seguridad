from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import Documento, PermisoDocumento
from .serializers import DocumentoSerializer, DocumentoListSerializer, PermisoDocumentoSerializer
from seguridad.des.utils import texto_a_bits, bits_a_texto, bytes_a_bits, bits_a_bytes
from seguridad.des.encrypt import des_encrypt
from seguridad.pdf.qr_generator import generar_qr
import os
from django.conf import settings
from django.http import FileResponse, HttpResponse
from PyPDF2 import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
import io
from datetime import datetime


class CrearDocumento(viewsets.ModelViewSet):
    queryset = Documento.objects.all()
    serializer_class = DocumentoSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == 'list':
            return DocumentoListSerializer
        return DocumentoSerializer

    def create(self, request, *args, **kwargs):
        print("=" * 80)
        print("CREAR DOCUMENTO - INICIO")
        print("=" * 80)
        print(f"Usuario: {request.user}")
        print(f"Usuario autenticado: {request.user.is_authenticated}")
        print(f"Datos recibidos: {request.data}")
        print(f"Content-Type: {request.content_type}")
        print(f"Método: {request.method}")
        
        try:
            serializer = self.get_serializer(data=request.data)
            print(f"Serializer creado")
            
            if not serializer.is_valid():
                print(f"ERRORES DE VALIDACIÓN: {serializer.errors}")
                print("=" * 80)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            print("Serializer válido, creando documento...")
            
            datos_crear = serializer.validated_data.copy()
            
            # Para documentos CIFRADO, el contenido viene cifrado con AES del frontend (codificado en latin1)
            # Lo guardamos tal como viene (cifrado) para seguridad
            titulo_original = datos_crear.get('titulo', '')
            contenido_original = datos_crear.get('contenido', '')
            
            # Guardar el documento con el contenido tal como viene (cifrado si es CIFRADO, normal si no)
            documento = serializer.save(**datos_crear, autor=request.user, es_borrador=True, estado="BORRADOR")
            
            print(f"Documento guardado, generando PDF...")
            
            try:
                # Si es CIFRADO, necesitamos descifrar temporalmente solo para generar el PDF
                if documento.categoria == "CIFRADO":
                    clave_aes = request.data.get('clave_aes') or "grupo4jdsa"
                    titulo_para_pdf = titulo_original
                    contenido_para_pdf = contenido_original
                    
                    try:
                        # Descifrar temporalmente solo para generar el PDF
                        # El contenido viene como base64 desde el frontend
                        import base64
                        
                        if titulo_original:
                            try:
                                # Intentar decodificar como base64
                                try:
                                    titulo_bytes = base64.b64decode(titulo_original)
                                    titulo_para_pdf = decrypt_aes(titulo_bytes, clave_aes).decode('utf-8', errors='ignore')
                                except (base64.binascii.Error, ValueError, TypeError):
                                    # Si no es base64, intentar como latin1 (compatibilidad)
                                    titulo_bytes = titulo_original.encode('latin1')
                                    titulo_para_pdf = decrypt_aes(titulo_bytes, clave_aes).decode('utf-8', errors='ignore')
                            except Exception as e:
                                print(f"Error al descifrar título para PDF: {e}")
                                import traceback
                                traceback.print_exc()
                                titulo_para_pdf = titulo_original
                        
                        if contenido_original:
                            try:
                                # Intentar decodificar como base64
                                try:
                                    contenido_bytes = base64.b64decode(contenido_original)
                                    contenido_para_pdf = decrypt_aes(contenido_bytes, clave_aes).decode('utf-8', errors='ignore')
                                except (base64.binascii.Error, ValueError, TypeError):
                                    # Si no es base64, intentar como latin1 (compatibilidad)
                                    contenido_bytes = contenido_original.encode('latin1')
                                    contenido_para_pdf = decrypt_aes(contenido_bytes, clave_aes).decode('utf-8', errors='ignore')
                            except Exception as e:
                                print(f"Error al descifrar contenido para PDF: {e}")
                                import traceback
                                traceback.print_exc()
                                contenido_para_pdf = contenido_original
                        
                        print("Contenido descifrado temporalmente para generar PDF")
                    except Exception as e:
                        print(f"Advertencia: No se pudo descifrar con AES: {e}")
                        import traceback
                        traceback.print_exc()
                        # Si falla, usar el original
                        titulo_para_pdf = titulo_original
                        contenido_para_pdf = contenido_original
                    
                    # Crear un documento temporal con contenido descifrado SOLO para generar el PDF
                    # NO modificar el documento real para mantener el contenido cifrado en la BD
                    class DocumentoTemporal:
                        def __init__(self, doc, titulo, contenido):
                            self.titulo = titulo
                            self.contenido = contenido
                            self.tipo = doc.tipo
                            self.autor = doc.autor
                            self.fecha_creacion = doc.fecha_creacion
                            self.fecha_modificacion = doc.fecha_modificacion
                    
                    documento_temp = DocumentoTemporal(documento, titulo_para_pdf, contenido_para_pdf)
                    pdf_bytes = self.generar_pdf_desde_documento(documento_temp)
                else:
                    pdf_bytes = self.generar_pdf_desde_documento(documento)
                
                pdf_file_path = os.path.join(settings.MEDIA_ROOT, 'pdfs', f'documento_{documento.id}.pdf')
                os.makedirs(os.path.dirname(pdf_file_path), exist_ok=True)
                
                with open(pdf_file_path, 'wb') as f:
                    f.write(pdf_bytes)
                
                documento.archivo_pdf.name = f'pdfs/documento_{documento.id}.pdf'
                
                if documento.categoria == "CIFRADO":
                    clave = request.data.get('clave')
                    if clave and len(clave) == 8:
                        documento.clave_cifrado = clave
                        pdf_bits = bytes_a_bits(pdf_bytes)
                        clave_bits = texto_a_bits(clave)
                        
                        encrypted_bits_list = []
                        for i in range(0, len(pdf_bits), 64):
                            bloque = pdf_bits[i:i+64]
                            if len(bloque) < 64:
                                bloque = bloque + [0] * (64 - len(bloque))
                            encrypted_bloque = des_encrypt(bloque, clave_bits)
                            encrypted_bits_list.extend(encrypted_bloque)
                        
                        encrypted_pdf = bits_a_bytes(encrypted_bits_list)
                        
                        encrypted_file_path = os.path.join(settings.MEDIA_ROOT, 'pdfs', f'encrypted_documento_{documento.id}.pdf')
                        with open(encrypted_file_path, 'wb') as f:
                            f.write(encrypted_pdf)
                        
                        documento.archivo_pdf.name = f'pdfs/encrypted_documento_{documento.id}.pdf'
                    else:
                        print(f"Advertencia: Clave DES no válida o no proporcionada para documento CIFRADO")
                
                documento.save()
                print(f"PDF generado correctamente para documento {documento.id}")
            except Exception as e:
                import traceback
                print(f"Error al generar PDF del documento: {str(e)}")
                print(traceback.format_exc())
            
            serializer = self.get_serializer(documento)
            print(f"Documento creado exitosamente. ID: {documento.id}")
            print(f"Datos del documento: {serializer.data}")
            
            headers = self.get_success_headers(serializer.data)
            print("=" * 80)
            print("CREAR DOCUMENTO - ÉXITO - RETORNANDO RESPUESTA")
            print("=" * 80)
            
            response_data = serializer.data
            print(f"Response data: {response_data}")
            
            return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)
            
        except Exception as e:
            import traceback
            print("=" * 80)
            print("CREAR DOCUMENTO - ERROR")
            print("=" * 80)
            print(f"Error: {str(e)}")
            print(f"Tipo de error: {type(e).__name__}")
            traceback.print_exc()
            print("=" * 80)
            return Response({'error': str(e), 'detail': traceback.format_exc()}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def generar_pdf_desde_documento(self, documento):
        """Genera un PDF desde el título y contenido del documento"""
        buffer = io.BytesIO()
        
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)
        
        styles = getSampleStyleSheet()
        story = []
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor='#000000',
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        tipo_style = ParagraphStyle(
            'CustomTipo',
            parent=styles['Normal'],
            fontSize=12,
            textColor='#666666',
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica-Oblique'
        )
        
        content_style = ParagraphStyle(
            'CustomContent',
            parent=styles['BodyText'],
            fontSize=11,
            textColor='#000000',
            spaceAfter=12,
            alignment=TA_JUSTIFY,
            fontName='Helvetica'
        )
        
        meta_style = ParagraphStyle(
            'CustomMeta',
            parent=styles['Normal'],
            fontSize=9,
            textColor='#666666',
            spaceAfter=12,
            fontName='Helvetica'
        )
        
        tipo_texto = "OFICIO" if documento.tipo == "OFICIO" else "MEMORANDO"
        story.append(Paragraph(tipo_texto, tipo_style))
        story.append(Spacer(1, 0.2*inch))
        
        story.append(Paragraph(documento.titulo, title_style))
        story.append(Spacer(1, 0.3*inch))
        
        story.append(Paragraph(f"<b>Autor:</b> {documento.autor.username}", meta_style))
        story.append(Paragraph(f"<b>Fecha:</b> {documento.fecha_creacion.strftime('%d/%m/%Y %H:%M')}", meta_style))
        story.append(Spacer(1, 0.2*inch))
        
        contenido_parrafos = documento.contenido.split('\n\n')
        for parrafo in contenido_parrafos:
            if parrafo.strip():
                story.append(Paragraph(parrafo.replace('\n', '<br/>'), content_style))
                story.append(Spacer(1, 0.1*inch))
        
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()
    
    def perform_create(self, serializer):
        serializer.save(autor=self.request.user, es_borrador=True, estado="BORRADOR")

    @action(detail=True, methods=['post'])
    def guardar_borrador(self, request, pk=None):
        documento = self.get_object()
        if documento.autor != request.user:
            return Response({'error': 'No tienes permiso para editar este documento'}, 
                          status=status.HTTP_403_FORBIDDEN)
        
        serializer = self.get_serializer(documento, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(es_borrador=True, estado="BORRADOR")
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def enviar(self, request, pk=None):
        documento = self.get_object()
        if documento.autor != request.user:
            return Response({'error': 'No tienes permiso para enviar este documento'}, 
                          status=status.HTTP_403_FORBIDDEN)
        
        destinatarios_ids = request.data.get('destinatarios', [])
        if not destinatarios_ids:
            return Response({'error': 'Debe especificar al menos un destinatario'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        from django.contrib.auth.models import User
        destinatarios = User.objects.filter(id__in=destinatarios_ids)
        documento.destinatarios.set(destinatarios)
        
        documento.estado = "ENVIADO"
        documento.es_borrador = False
        documento.fecha_envio = timezone.now()
        documento.save()
        
        for destinatario in destinatarios:
            PermisoDocumento.objects.get_or_create(
                documento=documento,
                usuario=destinatario,
                defaults={'permiso': 'LECTURA'}
            )
        
        return Response({'message': 'Documento enviado correctamente', 'documento': DocumentoSerializer(documento).data})

    @action(detail=True, methods=['post'])
    def asignar_permisos(self, request, pk=None):
        documento = self.get_object()
        if documento.autor != request.user:
            return Response({'error': 'Solo el autor puede asignar permisos'}, 
                          status=status.HTTP_403_FORBIDDEN)
        
        usuario_id = request.data.get('usuario_id')
        permiso = request.data.get('permiso', 'LECTURA')
        
        if permiso not in ['LECTURA', 'ESCRITURA', 'LECTURA_ESCRITURA']:
            return Response({'error': 'Permiso inválido'}, status=status.HTTP_400_BAD_REQUEST)
        
        from django.contrib.auth.models import User
        usuario = get_object_or_404(User, id=usuario_id)
        
        permiso_obj, created = PermisoDocumento.objects.get_or_create(
            documento=documento,
            usuario=usuario,
            defaults={'permiso': permiso}
        )
        
        if not created:
            permiso_obj.permiso = permiso
            permiso_obj.save()
        
        return Response({'message': 'Permiso asignado correctamente', 
                        'permiso': PermisoDocumentoSerializer(permiso_obj).data})

    @action(detail=True, methods=['post'])
    def cifrar_pdf(self, request, pk=None):
        documento = self.get_object()
        clave = request.data.get('clave', '12345678')
        
        if not documento.archivo_pdf:
            return Response({'error': 'El documento no tiene PDF adjunto'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        if len(clave) != 8:
            return Response({'error': 'La clave debe tener 8 caracteres'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            pdf_path = documento.archivo_pdf.path
            with open(pdf_path, 'rb') as f:
                pdf_data = f.read()
            
            pdf_bits = texto_a_bits(pdf_data.decode('latin1', errors='ignore'))
            clave_bits = texto_a_bits(clave)
            encrypted_bits = des_encrypt(pdf_bits, clave_bits)
            encrypted_pdf = bits_a_texto(encrypted_bits).encode('latin1')
            
            documento.clave_cifrado = clave
            documento.categoria = "CIFRADO"
            documento.save()
            
            encrypted_file_path = os.path.join(settings.MEDIA_ROOT, 'pdfs', f'encrypted_{documento.id}_{os.path.basename(pdf_path)}')
            os.makedirs(os.path.dirname(encrypted_file_path), exist_ok=True)
            
            with open(encrypted_file_path, 'wb') as f:
                f.write(encrypted_pdf)
            
            return Response({'message': 'PDF cifrado correctamente', 'file_path': encrypted_file_path})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def generar_qr(self, request, pk=None):
        documento = self.get_object()
        
        qr_text = f"Documento: {documento.titulo}\nAutor: {documento.autor.username}\nFecha: {documento.fecha_creacion}"
        qr_path = os.path.join(settings.MEDIA_ROOT, 'qr', f'documento_{documento.id}_qr.png')
        os.makedirs(os.path.dirname(qr_path), exist_ok=True)
        
        generar_qr(qr_text, qr_path)
        documento.firmado_qr.name = f'qr/documento_{documento.id}_qr.png'
        documento.save()
        
        return Response({'message': 'QR generado correctamente', 'qr_path': documento.firmado_qr.url})

    @action(detail=True, methods=['get'])
    def ver_pdf(self, request, pk=None):
        documento = self.get_object()
        
        if documento.autor != request.user and request.user not in documento.destinatarios.all():
            permiso = PermisoDocumento.objects.filter(documento=documento, usuario=request.user).first()
            if not permiso or permiso.permiso not in ['LECTURA', 'LECTURA_ESCRITURA']:
                return Response({'error': 'No tienes permiso para ver este documento'}, 
                              status=status.HTTP_403_FORBIDDEN)
        
        if not documento.archivo_pdf:
            return Response({'error': 'El documento no tiene PDF'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            pdf_path = documento.archivo_pdf.path
            
            if documento.categoria == "CIFRADO":
                # Intentar obtener la clave del query parameter o usar la guardada
                clave_des = request.query_params.get('clave')
                
                if not clave_des:
                    # Si no se proporciona clave, usar la guardada
                    clave_des = documento.clave_cifrado
                
                if not clave_des or len(clave_des) != 8:
                    return Response({'error': 'Se requiere una clave DES de 8 caracteres para documentos cifrados'}, 
                                  status=status.HTTP_400_BAD_REQUEST)
                
                with open(pdf_path, 'rb') as f:
                    encrypted_data = f.read()
                
                from seguridad.des.decrypt import des_decrypt
                encrypted_bits = bytes_a_bits(encrypted_data)
                clave_bits = texto_a_bits(clave_des)
                
                decrypted_bits_list = []
                for i in range(0, len(encrypted_bits), 64):
                    bloque = encrypted_bits[i:i+64]
                    if len(bloque) < 64:
                        bloque = bloque + [0] * (64 - len(bloque))
                    decrypted_bloque = des_decrypt(bloque, clave_bits)
                    decrypted_bits_list.extend(decrypted_bloque)
                
                pdf_data = bits_a_bytes(decrypted_bits_list)
            else:
                with open(pdf_path, 'rb') as f:
                    pdf_data = f.read()
            
            response = HttpResponse(pdf_data, content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="{documento.titulo}.pdf"'
            return response
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'])
    def descargar(self, request, pk=None):
        documento = self.get_object()
        
        if documento.autor != request.user and request.user not in documento.destinatarios.all():
            permiso = PermisoDocumento.objects.filter(documento=documento, usuario=request.user).first()
            if not permiso or permiso.permiso not in ['LECTURA', 'LECTURA_ESCRITURA']:
                return Response({'error': 'No tienes permiso para descargar este documento'}, 
                              status=status.HTTP_403_FORBIDDEN)
        
        if not documento.archivo_pdf:
            return Response({'error': 'El documento no tiene PDF'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            pdf_path = documento.archivo_pdf.path
            
            if documento.categoria == "CIFRADO":
                with open(pdf_path, 'rb') as f:
                    pdf_data = f.read()
                response = HttpResponse(pdf_data, content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="{documento.titulo}_cifrado.pdf"'
            else:
                with open(pdf_path, 'rb') as f:
                    pdf_data = f.read()
                response = HttpResponse(pdf_data, content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="{documento.titulo}.pdf"'
            
            return response
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def adjuntar_pdf(self, request, pk=None):
        documento = self.get_object()
        
        if documento.autor != request.user:
            permiso = PermisoDocumento.objects.filter(documento=documento, usuario=request.user).first()
            if not permiso or permiso.permiso not in ['ESCRITURA', 'LECTURA_ESCRITURA']:
                return Response({'error': 'No tienes permiso para adjuntar archivos'}, 
                              status=status.HTTP_403_FORBIDDEN)
        
        pdf_file = request.FILES.get('pdf')
        if not pdf_file:
            return Response({'error': 'No se proporcionó archivo PDF'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        clave = request.data.get('clave', '12345678')
        
        try:
            if documento.categoria == "CIFRADO":
                if len(clave) != 8:
                    return Response({'error': 'La clave debe tener 8 caracteres para documentos cifrados'}, 
                                  status=status.HTTP_400_BAD_REQUEST)
                
                documento.archivo_pdf = pdf_file
                documento.save()
                
                pdf_path = documento.archivo_pdf.path
                with open(pdf_path, 'rb') as f:
                    pdf_data = f.read()
                
                documento.clave_cifrado = clave
                
                try:
                    pdf_bits = bytes_a_bits(pdf_data)
                    clave_bits = texto_a_bits(clave)
                    
                    encrypted_bits_list = []
                    for i in range(0, len(pdf_bits), 64):
                        bloque = pdf_bits[i:i+64]
                        if len(bloque) < 64:
                            bloque = bloque + [0] * (64 - len(bloque))
                        encrypted_bloque = des_encrypt(bloque, clave_bits)
                        encrypted_bits_list.extend(encrypted_bloque)
                    
                    encrypted_pdf = bits_a_bytes(encrypted_bits_list)
                except Exception as e:
                    import traceback
                    print(f"Error en cifrado DES: {str(e)}")
                    print(traceback.format_exc())
                    return Response({'error': f'Error al cifrar con DES: {str(e)}'}, 
                                  status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
                encrypted_file_path = os.path.join(settings.MEDIA_ROOT, 'pdfs', f'encrypted_{documento.id}_{os.path.basename(pdf_path)}')
                os.makedirs(os.path.dirname(encrypted_file_path), exist_ok=True)
                
                with open(encrypted_file_path, 'wb') as f:
                    f.write(encrypted_pdf)
                
                documento.archivo_pdf.name = f'pdfs/encrypted_{documento.id}_{os.path.basename(pdf_path)}'
                documento.save()
                
                return Response({'message': 'PDF cifrado con AES (frontend) y DES (backend), adjuntado correctamente', 'documento': DocumentoSerializer(documento).data})
            else:
                documento.archivo_pdf = pdf_file
                documento.save()
                
                return Response({'message': 'PDF adjuntado correctamente', 'documento': DocumentoSerializer(documento).data})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def enviados(self, request):
        documentos = Documento.objects.filter(autor=request.user, estado="ENVIADO")
        serializer = self.get_serializer(documentos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def recibidos(self, request):
        documentos = Documento.objects.filter(destinatarios=request.user, estado="ENVIADO")
        serializer = self.get_serializer(documentos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def borradores(self, request):
        documentos = Documento.objects.filter(autor=request.user, es_borrador=True)
        serializer = self.get_serializer(documentos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def no_enviados(self, request):
        documentos = Documento.objects.filter(autor=request.user, estado="NO_ENVIADO")
        serializer = self.get_serializer(documentos, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def sincronizar(self, request, pk=None):
        documento = self.get_object()
        if documento.autor != request.user:
            return Response({'error': 'No tienes permiso para sincronizar este documento'}, 
                          status=status.HTTP_403_FORBIDDEN)
        
        documento.estado = "ELABORACION"
        documento.es_borrador = True
        documento.save()
        
        return Response({'message': 'Documento sincronizado correctamente', 
                        'documento': DocumentoSerializer(documento).data})

    @action(detail=True, methods=['get'])
    def ver_pdf(self, request, pk=None):
        documento = self.get_object()
        
        if documento.autor != request.user and request.user not in documento.destinatarios.all():
            permiso = PermisoDocumento.objects.filter(documento=documento, usuario=request.user).first()
            if not permiso or permiso.permiso not in ['LECTURA', 'LECTURA_ESCRITURA']:
                return Response({'error': 'No tienes permiso para ver este documento'}, 
                              status=status.HTTP_403_FORBIDDEN)
        
        if not documento.archivo_pdf:
            return Response({'error': 'El documento no tiene PDF'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            pdf_path = documento.archivo_pdf.path
            
            if documento.categoria == "CIFRADO":
                # Intentar obtener la clave del query parameter o usar la guardada
                clave_des = request.query_params.get('clave')
                
                if not clave_des:
                    # Si no se proporciona clave, usar la guardada
                    clave_des = documento.clave_cifrado
                
                if not clave_des or len(clave_des) != 8:
                    return Response({'error': 'Se requiere una clave DES de 8 caracteres para documentos cifrados'}, 
                                  status=status.HTTP_400_BAD_REQUEST)
                
                with open(pdf_path, 'rb') as f:
                    encrypted_data = f.read()
                
                from seguridad.des.decrypt import des_decrypt
                encrypted_bits = bytes_a_bits(encrypted_data)
                clave_bits = texto_a_bits(clave_des)
                
                decrypted_bits_list = []
                for i in range(0, len(encrypted_bits), 64):
                    bloque = encrypted_bits[i:i+64]
                    if len(bloque) < 64:
                        bloque = bloque + [0] * (64 - len(bloque))
                    decrypted_bloque = des_decrypt(bloque, clave_bits)
                    decrypted_bits_list.extend(decrypted_bloque)
                
                pdf_data = bits_a_bytes(decrypted_bits_list)
            else:
                with open(pdf_path, 'rb') as f:
                    pdf_data = f.read()
            
            response = HttpResponse(pdf_data, content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="{documento.titulo}.pdf"'
            return response
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


VerDocumento = CrearDocumento
ListarDocumentos = CrearDocumento
