from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from django.db.models import Q
import hashlib
import os
from django.conf import settings

from .models import File, FilePermission
from .serializers import FileSerializer, FileListSerializer, FilePermissionSerializer
from audit.models import FileActionLog, DownloadHistory


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def log_file_action(file, user, action_type, request):
    FileActionLog.objects.create(
        file=file,
        user=user,
        action_type=action_type,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')
    )


class FileViewSet(viewsets.ModelViewSet):
    queryset = File.objects.all()
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == 'list':
            return FileListSerializer
        return FileSerializer

    def get_queryset(self):
        user = self.request.user
        return File.objects.filter(
            Q(user=user) | Q(permissions__granted_user=user)
        ).distinct()

    def create(self, request, *args, **kwargs):
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No se proporcionó archivo'},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_file = request.FILES['file']
        
        uploaded_file.seek(0)
        file_content = uploaded_file.read()
        uploaded_file.seek(0)
        
        file_hash = request.data.get('file_hash', '')
        signature = request.data.get('signature', '')
        pdf_password = request.data.get('pdf_password', '')
        
        if not file_hash:
            file_hash = hashlib.sha256(file_content).hexdigest()
        
        if not signature:
            from seguridad.pdf.views import generate_signature
            signature = generate_signature(file_hash, request.user.id)

        file_obj = File.objects.create(
            file_name=uploaded_file.name,
            file_path=uploaded_file,
            file_hash=file_hash,
            signature=signature,
            pdf_password=pdf_password,
            user=request.user
        )

        log_file_action(file_obj, request.user, 'upload', request)

        serializer = self.get_serializer(file_obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        file_obj = self.get_object()
        user = request.user

        if file_obj.user != user:
            permission = FilePermission.objects.filter(
                file=file_obj,
                granted_user=user,
                permission_type__in=['download', 'both']
            ).first()
            if not permission:
                return Response(
                    {'error': 'No tienes permiso para descargar este archivo'},
                    status=status.HTTP_403_FORBIDDEN
                )

        log_file_action(file_obj, user, 'download', request)

        download_history, created = DownloadHistory.objects.get_or_create(
            file=file_obj,
            user=user,
            defaults={
                'ip_address': get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', '')
            }
        )
        if not created:
            download_history.download_count += 1
            download_history.download_time = timezone.now()
            download_history.ip_address = get_client_ip(request)
            download_history.user_agent = request.META.get('HTTP_USER_AGENT', '')
            download_history.save()

        try:
            file_path = file_obj.file_path.path
            response = FileResponse(
                open(file_path, 'rb'),
                content_type='application/octet-stream'
            )
            response['Content-Disposition'] = f'attachment; filename="{file_obj.file_name}"'
            return response
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, *args, **kwargs):
        file_obj = self.get_object()
        
        if file_obj.user != request.user:
            return Response(
                {'error': 'Solo el propietario puede eliminar el archivo'},
                status=status.HTTP_403_FORBIDDEN
            )

        log_file_action(file_obj, request.user, 'delete', request)
        
        if file_obj.file_path:
            try:
                os.remove(file_obj.file_path.path)
            except:
                pass

        file_obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        
        page = int(request.query_params.get('page', 1))
        per_page = int(request.query_params.get('per_page', 10))
        
        start = (page - 1) * per_page
        end = start + per_page
        
        files = queryset[start:end]
        serializer = self.get_serializer(files, many=True, context={'request': request})
        
        return Response({
            'total': queryset.count(),
            'page': page,
            'per_page': per_page,
            'files': serializer.data
        })

    @action(detail=True, methods=['get'])
    def view(self, request, pk=None):
        file_obj = self.get_object()
        user = request.user

        if file_obj.user != user:
            permission = FilePermission.objects.filter(
                file=file_obj,
                granted_user=user,
                permission_type__in=['view', 'both']
            ).first()
            if not permission:
                return Response(
                    {'error': 'No tienes permiso para ver este archivo'},
                    status=status.HTTP_403_FORBIDDEN
                )

        log_file_action(file_obj, user, 'view', request)

        try:
            file_path = file_obj.file_path.path
            response = FileResponse(
                open(file_path, 'rb'),
                content_type='application/pdf'
            )
            response['Content-Disposition'] = f'inline; filename="{file_obj.file_name}"'
            return response
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def share(self, request, pk=None):
        file_obj = self.get_object()
        
        if file_obj.user != request.user:
            return Response(
                {'error': 'Solo el propietario puede compartir el archivo'},
                status=status.HTTP_403_FORBIDDEN
            )

        target_user_id = request.data.get('target_user_id')
        permission_type = request.data.get('permission_type', 'view')

        if not target_user_id:
            return Response(
                {'error': 'target_user_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from django.contrib.auth.models import User
        target_user = get_object_or_404(User, id=target_user_id)

        permission, created = FilePermission.objects.get_or_create(
            file=file_obj,
            granted_user=target_user,
            defaults={
                'permission_type': permission_type,
                'granted_by': request.user
            }
        )

        if not created:
            permission.permission_type = permission_type
            permission.granted_by = request.user
            permission.save()

        log_file_action(file_obj, request.user, 'share', request)

        return Response({
            'message': 'Archivo compartido correctamente',
            'permission': FilePermissionSerializer(permission).data
        })

    @action(detail=True, methods=['get'], url_path='permissions')
    def permissions(self, request, pk=None):
        file_obj = self.get_object()
        
        if file_obj.user != request.user:
            return Response(
                {'error': 'Solo el propietario puede ver los permisos'},
                status=status.HTTP_403_FORBIDDEN
            )

        permissions = FilePermission.objects.filter(file=file_obj)
        serializer = FilePermissionSerializer(permissions, many=True)
        
        return Response({
            'file_id': file_obj.id,
            'users': serializer.data
        })

    @action(detail=True, methods=['get'], url_path='permissions/users')
    def permissions_users(self, request, pk=None):
        file_obj = self.get_object()
        
        if file_obj.user != request.user:
            return Response(
                {'error': 'Solo el propietario puede ver los permisos'},
                status=status.HTTP_403_FORBIDDEN
            )

        permissions = FilePermission.objects.filter(file=file_obj)
        serializer = FilePermissionSerializer(permissions, many=True)
        
        return Response({
            'file_id': file_obj.id,
            'users': serializer.data
        })

    @action(detail=True, methods=['put'])
    def update_permissions(self, request, pk=None):
        file_obj = self.get_object()
        
        if file_obj.user != request.user:
            return Response(
                {'error': 'Solo el propietario puede actualizar permisos'},
                status=status.HTTP_403_FORBIDDEN
            )

        target_user_id = request.data.get('target_user_id')
        permission_type = request.data.get('permission_type', 'view')

        if not target_user_id:
            return Response(
                {'error': 'target_user_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from django.contrib.auth.models import User
        target_user = get_object_or_404(User, id=target_user_id)

        permission = get_object_or_404(
            FilePermission,
            file=file_obj,
            granted_user=target_user
        )

        permission.permission_type = permission_type
        permission.save()

        log_file_action(file_obj, request.user, 'permission_change', request)

        return Response({
            'message': 'Permisos actualizados correctamente',
            'permission': FilePermissionSerializer(permission).data
        })

    @action(detail=True, methods=['get'])
    def download_history(self, request, pk=None):
        file_obj = self.get_object()
        
        if file_obj.user != request.user:
            return Response(
                {'error': 'Solo el propietario puede ver el historial'},
                status=status.HTTP_403_FORBIDDEN
            )

        history = DownloadHistory.objects.filter(file=file_obj).order_by('-download_time')
        
        history_data = []
        for h in history:
            history_data.append({
                'user_id': h.user.id,
                'email': h.user.email,
                'download_count': h.download_count,
                'last_download': h.download_time.isoformat()
            })

        return Response({
            'file_id': file_obj.id,
            'history': history_data
        })

    @action(detail=False, methods=['post'])
    def verify_signature(self, request):
        if 'file' not in request.FILES:
            return Response(
                {'valid': False, 'error': 'No se proporcionó archivo'},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_file = request.FILES['file']
        
        uploaded_file.seek(0)
        file_content = uploaded_file.read()
        
        file_id = request.data.get('file_id')
        file_hash_provided = request.data.get('file_hash')
        signature_provided = request.data.get('signature')
        file_name = uploaded_file.name
        
        file_obj = None
        
        if file_id:
            file_obj = File.objects.filter(id=file_id).first()
            if not file_obj:
                return Response({
                    'valid': False,
                    'error': 'Archivo no encontrado'
                }, status=status.HTTP_404_NOT_FOUND)
            
            if file_obj.user != request.user:
                return Response({
                    'valid': False,
                    'error': 'No tienes permiso para verificar este archivo'
                }, status=status.HTTP_403_FORBIDDEN)
            
            file_hash_provided = file_obj.file_hash
            signature_provided = file_obj.signature
        
        if not file_hash_provided:
            file_obj = File.objects.filter(
                file_name=file_name,
                user=request.user
            ).first()
            
            if file_obj:
                file_hash_provided = file_obj.file_hash
                signature_provided = file_obj.signature
        
        if not file_hash_provided:
            return Response({
                'valid': False,
                'error': 'No se encontró hash del archivo para verificar'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        current_hash = hashlib.sha256(file_content).hexdigest()
        
        if current_hash != file_hash_provided:
            return Response({
                'valid': False,
                'error': 'El hash del archivo no coincide. El archivo ha sido modificado.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if signature_provided:
            from seguridad.pdf.views import verify_file_signature
            
            user_id = file_obj.user.id if file_obj else request.user.id
            
            try:
                is_valid, message = verify_file_signature(
                    file_content,
                    file_hash_provided,
                    signature_provided,
                    user_id
                )
                
                if is_valid:
                    return Response({
                        'valid': True,
                        'message': message
                    })
                else:
                    return Response({
                        'valid': False,
                        'error': message
                    }, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                return Response({
                    'valid': False,
                    'error': f'Error al verificar la firma: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response({
                'valid': True,
                'message': 'El hash del archivo coincide, pero no hay firma para verificar'
            })

