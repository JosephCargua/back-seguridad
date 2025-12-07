from django.http import JsonResponse
from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from social_django.utils import psa
from django.shortcuts import redirect
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
import pyotp
from audit.models import LoginAttempt


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def generate_jwt_token(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh)
    }


@psa('social:complete')
def microsoft_login(request):
    return redirect('social:begin', backend='microsoft')


@psa('social:complete')
def microsoft_callback(request):
    user = request.user  
    if user.is_authenticated:
        refresh = RefreshToken.for_user(user)
        return JsonResponse({
            'access': str(refresh.access_token),
            'refresh': str(refresh)
        })
    return JsonResponse({'error': 'Authentication failed'}, status=401)


class ProtectedView(APIView):
    permission_classes = [IsAuthenticated] 

    def get(self, request):
        return Response({'message': 'Hello, authenticated user!'})


class TwoFactorRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')

        if not email or not password:
            LoginAttempt.objects.create(
                email=email or '',
                success=False,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            return Response(
                {'error': 'Email y password son requeridos'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = authenticate(request, username=email, password=password)
        
        if user is None:
            try:
                user_obj = User.objects.get(email=email)
                LoginAttempt.objects.create(
                    email=email,
                    success=False,
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            except User.DoesNotExist:
                pass
            
            return Response(
                {'error': 'Credenciales inválidas'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            LoginAttempt.objects.create(
                email=email,
                success=False,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            return Response(
                {'error': 'Usuario inactivo'},
                status=status.HTTP_403_FORBIDDEN
            )

        LoginAttempt.objects.create(
            email=email,
            success=True,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )

        tokens = generate_jwt_token(user)
        return Response(tokens)


class TwoFactorLogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except Exception as e:
            pass

        return Response({'message': 'Logout exitoso'})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        first_name = request.data.get('first_name', '')
        last_name = request.data.get('last_name', '')

        if not email or not password:
            return Response(
                {'error': 'Email y password son requeridos'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(email=email).exists() or User.objects.filter(username=email).exists():
            return Response(
                {'error': 'El usuario ya existe'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_active=True
        )

        tokens = generate_jwt_token(user)
        return Response(tokens, status=status.HTTP_201_CREATED)


class AdminUsersView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Permitir a cualquier usuario autenticado ver la lista de usuarios activos para destinatarios
        # Si es staff, mostrar información completa. Si no, solo información básica.
        if request.user.is_staff:
            users = User.objects.all().order_by('-date_joined')
            users_data = []
            for user in users:
                users_data.append({
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'username': user.username,
                    'is_active': user.is_active,
                    'is_staff': user.is_staff,
                    'created_at': user.date_joined.isoformat() if user.date_joined else None,
                })
        else:
            # Usuarios no administradores solo ven usuarios activos para poder enviarles documentos
            users = User.objects.filter(is_active=True).exclude(id=request.user.id).order_by('username')
            users_data = []
            for user in users:
                users_data.append({
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'username': user.username,
                    'is_active': user.is_active,
                })
        
        return Response({'users': users_data})


class AdminUpdateUserView(APIView):
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        if not request.user.is_staff:
            return Response(
                {'error': 'No tienes permiso para realizar esta acción'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user_id = request.data.get('id')
        if not user_id:
            return Response(
                {'error': 'id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        if 'is_active' in request.data:
            user.is_active = request.data['is_active']
        if 'role' in request.data:
            role = request.data['role']
            if role == 'admin':
                user.is_staff = True
                user.is_superuser = True
            else:
                user.is_staff = False
                user.is_superuser = False

        user.save()
        
        return Response({
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_active': user.is_active,
            'is_staff': user.is_staff,
        })
