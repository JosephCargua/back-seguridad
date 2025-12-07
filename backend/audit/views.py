from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User

from .models import FileActionLog, UserSession, LoginAttempt, DownloadHistory
from files.models import File, FilePermission


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class FileActionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        file_id = request.query_params.get('file_id')
        
        if not file_id:
            return Response(
                {'error': 'file_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        file_obj = get_object_or_404(File, id=file_id)
        
        if file_obj.user != request.user:
            permission = FilePermission.objects.filter(
                file=file_obj,
                granted_user=request.user
            ).first()
            if not permission:
                return Response(
                    {'error': 'No tienes permiso para ver este archivo'},
                    status=status.HTTP_403_FORBIDDEN
                )

        actions = FileActionLog.objects.filter(file=file_obj).order_by('-created_at')
        
        actions_data = []
        for action in actions:
            actions_data.append({
                'id': action.id,
                'file_id': action.file.id,
                'user_id': action.user.id,
                'email': action.user.email,
                'action_type': action.action_type,
                'ip_address': str(action.ip_address) if action.ip_address else None,
                'user_agent': action.user_agent,
                'created_at': action.created_at.isoformat()
            })

        return Response({
            'file_id': file_id,
            'actions': actions_data
        })


class UserPermissionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(User, id=user_id)
        
        if not request.user.is_staff and request.user.id != int(user_id):
            return Response(
                {'error': 'No tienes permiso para ver esta información'},
                status=status.HTTP_403_FORBIDDEN
            )

        permissions = FilePermission.objects.filter(granted_user=target_user)
        
        permissions_data = []
        for perm in permissions:
            permissions_data.append({
                'id': perm.id,
                'file_id': perm.file.id,
                'granted_user_id': perm.granted_user.id,
                'email': perm.granted_user.email,
                'permission_type': perm.permission_type,
                'granted_at': perm.granted_at.isoformat()
            })

        return Response({
            'logs': [],
            'data': permissions_data
        })


class UserSessionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(User, id=user_id)
        
        if not request.user.is_staff and request.user.id != int(user_id):
            return Response(
                {'error': 'No tienes permiso para ver esta información'},
                status=status.HTTP_403_FORBIDDEN
            )

        sessions = UserSession.objects.filter(user=target_user).order_by('-last_activity_at')
        
        sessions_data = []
        for session in sessions:
            sessions_data.append({
                'id': session.session_key,
                'user_id': session.user.id,
                'email': session.user.email,
                'ip_address': str(session.ip_address) if session.ip_address else None,
                'user_agent': session.user_agent,
                'created_at': session.created_at.isoformat(),
                'last_activity_at': session.last_activity_at.isoformat()
            })

        return Response({
            'logs': [],
            'data': sessions_data
        })


class UserFilesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(User, id=user_id)
        
        if not request.user.is_staff and request.user.id != int(user_id):
            return Response(
                {'error': 'No tienes permiso para ver esta información'},
                status=status.HTTP_403_FORBIDDEN
            )

        files = File.objects.filter(user=target_user).order_by('-created_at')
        
        files_data = []
        for file_obj in files:
            files_data.append({
                'id': file_obj.id,
                'user_id': file_obj.user.id,
                'email': file_obj.user.email,
                'file_name': file_obj.file_name,
                'created_at': file_obj.created_at.isoformat()
            })

        return Response({
            'logs': [],
            'data': files_data
        })


class LoginAttemptsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        email = request.query_params.get('email')
        
        if not email:
            return Response(
                {'error': 'email es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not request.user.is_staff and request.user.email != email:
            return Response(
                {'error': 'No tienes permiso para ver esta información'},
                status=status.HTTP_403_FORBIDDEN
            )

        attempts = LoginAttempt.objects.filter(email=email).order_by('-attempt_time')
        
        attempts_data = []
        for attempt in attempts:
            attempts_data.append({
                'id': attempt.id,
                'email': attempt.email,
                'success': attempt.success,
                'attempt_time': attempt.attempt_time.isoformat()
            })

        return Response({
            'logs': [],
            'data': attempts_data
        })


class UserDownloadsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(User, id=user_id)
        
        if not request.user.is_staff and request.user.id != int(user_id):
            return Response(
                {'error': 'No tienes permiso para ver esta información'},
                status=status.HTTP_403_FORBIDDEN
            )

        downloads = DownloadHistory.objects.filter(user=target_user).order_by('-download_time')
        
        downloads_data = []
        for download in downloads:
            downloads_data.append({
                'id': download.id,
                'user_id': download.user.id,
                'email': download.user.email,
                'file_id': download.file.id,
                'download_time': download.download_time.isoformat(),
                'ip_address': str(download.ip_address) if download.ip_address else None,
                'user_agent': download.user_agent
            })

        return Response({
            'logs': [],
            'data': downloads_data
        })

